"""RAGFlow integration utilities for uploading transcripts to knowledge base."""

import logging
import time
from typing import Optional, Dict, Any
import requests
from datetime import datetime
from io import BytesIO

from ..config import settings

logger = logging.getLogger(__name__)


class RAGFlowClient:
    """Client for interacting with RAGFlow API using official SDK pattern."""
    
    def __init__(self, max_retries: int = 3, timeout: int = 10):
        self.base_url = settings.ragflow_api_url
        self.api_key = settings.ragflow_api_key
        self.enabled = settings.ragflow_enabled
        self.api_url = f"{self.base_url}/api/v1"
        self.max_retries = max_retries
        self.timeout = timeout
    
    def _get_headers(self) -> Dict[str, str]:
        """Get API headers with authorization."""
        return {
            "Authorization": f"Bearer {self.api_key}"
        }
    
    def _retry_request(self, method: str, url: str, **kwargs) -> requests.Response:
        """Execute request with exponential backoff retry logic."""
        if 'timeout' not in kwargs:
            kwargs['timeout'] = self.timeout
        
        last_error = None
        for attempt in range(self.max_retries):
            try:
                response = requests.request(method, url, **kwargs)
                return response
            except (requests.exceptions.ConnectionError, 
                    requests.exceptions.Timeout,
                    requests.exceptions.RequestException) as e:
                last_error = e
                if attempt < self.max_retries - 1:
                    wait_time = 2 ** attempt  # 1s, 2s, 4s
                    logger.warning(
                        f"RAGFlow request failed (attempt {attempt + 1}/{self.max_retries}): {e}. "
                        f"Retrying in {wait_time}s..."
                    )
                    time.sleep(wait_time)
                else:
                    logger.error(f"RAGFlow request failed after {self.max_retries} attempts: {e}")
        
        raise last_error
    
    def create_dataset(self, name: str, description: str = "", **kwargs) -> Optional[Dict]:
        """
        Create a new dataset (Knowledge Base) in RAGFlow using official SDK pattern.
        
        Args:
            name: Dataset name (e.g., "YouTube-3Blue1Brown")
            description: Dataset description
            **kwargs: Additional parameters (embedding_model, chunk_method, parser_config, etc.)
        
        Returns:
            Dataset info with 'id' field, or None if failed
        """
        if not self.enabled:
            logger.debug("RAGFlow is disabled, skipping dataset creation")
            return None
        
        try:
            payload = {
                "name": name,
                "description": description,
                "permission": kwargs.get("permission", "me"),
                "chunk_method": kwargs.get("chunk_method", "naive"),
            }
            
            # Optional fields
            if "embedding_model" in kwargs:
                payload["embedding_model"] = kwargs["embedding_model"]
            if "avatar" in kwargs:
                payload["avatar"] = kwargs["avatar"]
            if "parser_config" in kwargs:
                payload["parser_config"] = kwargs["parser_config"]
            
            response = self._retry_request(
                "POST",
                f"{self.api_url}/datasets",
                headers=self._get_headers(),
                json=payload
            )
            
            if response.status_code == 200:
                result = response.json()
                if result.get("code") == 0:
                    dataset_id = result["data"]["id"]
                    logger.info(f"✅ Created RAGFlow dataset: {name} (ID: {dataset_id})")
                    return result["data"]
                else:
                    logger.error(f"Failed to create dataset {name}: {result.get('message')}")
                    return None
            else:
                logger.error(f"Failed to create dataset {name}: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error creating dataset {name}: {e}")
            return None
    
    def update_dataset(self, dataset_id: str, **kwargs) -> Optional[Dict]:
        """
        Update an existing dataset (Knowledge Base) in RAGFlow.
        
        Args:
            dataset_id: The RAGFlow dataset ID to update
            **kwargs: Fields to update (name, description, parser_config, etc.)
        
        Returns:
            Updated dataset info, or None if failed
            
        Example - Enable RAPTOR on existing KB:
            ragflow.update_dataset(
                dataset_id="abc123",
                parser_config={"raptor": {"use_raptor": True}}
            )
        """
        if not self.enabled:
            logger.debug("RAGFlow is disabled, skipping dataset update")
            return None
        
        try:
            payload = {}
            
            # Only include provided fields
            for field in ["name", "description", "permission", "chunk_method", 
                         "embedding_model", "avatar", "parser_config"]:
                if field in kwargs:
                    payload[field] = kwargs[field]
            
            if not payload:
                logger.warning("No fields provided to update_dataset")
                return None
            
            response = self._retry_request(
                "PUT",
                f"{self.api_url}/datasets/{dataset_id}",
                headers=self._get_headers(),
                json=payload
            )
            
            if response.status_code == 200:
                result = response.json()
                if result.get("code") == 0:
                    logger.info(f"✅ Updated RAGFlow dataset: {dataset_id}")
                    return result.get("data")
                else:
                    logger.error(f"Failed to update dataset {dataset_id}: {result.get('message')}")
                    return None
            else:
                logger.error(f"Failed to update dataset {dataset_id}: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error updating dataset {dataset_id}: {e}")
            return None
    
    def create_chat(
        self,
        name: str,
        dataset_ids: list[str],
        llm_model: str = "gpt-4o-mini@OpenAI",
        description: str = "A helpful Assistant",
        **kwargs
    ) -> Optional[Dict]:
        """
        Create a new Chat Assistant linked to datasets in RAGFlow.
        
        Args:
            name: Chat name (e.g., "My KB Chat")
            dataset_ids: List of dataset IDs to link to this chat
            llm_model: LLM model name (default: gpt-4o-mini@OpenAI - verified working in RAGFlow)
            description: Chat description
            **kwargs: Additional parameters (similarity_threshold, top_n, etc.)
        
        Returns:
            Chat info with 'id' field, or None if failed
            
        Default Settings Rationale:
            - rerank_model: Cohere rerank-english-v3.0 for quality re-ranking
            - keywords_similarity_weight: 0.3 (30% keyword, 70% semantic - favors vector search)
            - similarity_threshold: 0.2 (permissive to get more context)
            - top_n: 8 (balanced retrieval, ~1200 words of context)
            - refine_multiturn: True (better multi-turn conversations)
            
        IMPORTANT: Configuration defined in docs/KB-CHAT-PROVISIONING-CONFIG.md
        Do NOT change default values without updating that document.
        """
        if not self.enabled:
            logger.debug("RAGFlow is disabled, skipping chat creation")
            return None
        
        try:
            payload = {
                "name": name,
                "dataset_ids": dataset_ids,
                "description": description,
                "llm": {
                    "model_name": llm_model,
                    **kwargs.get("llm_config", {})
                },
                "prompt": {
                    "similarity_threshold": kwargs.get("similarity_threshold", 0.2),
                    "top_n": kwargs.get("top_n", 8),
                    "show_quote": kwargs.get("show_quote", True),
                    "refine_multiturn": kwargs.get("refine_multiturn", True),
                    "rerank_model": kwargs.get("rerank_model", "rerank-english-v3.0"),  # Cohere rerank (no @Cohere suffix)
                    "empty_response": kwargs.get("empty_response", "Sorry! No relevant content was found in the knowledge base!"),
                    "opener": kwargs.get("opener", "What can I do for you?"),
                    # 0.3 = 30% keyword weight, meaning 70% semantic weight (what we want)
                    "keywords_similarity_weight": kwargs.get("keywords_similarity_weight", 0.3),
                    "tts": False,
                    "variables": [{"key": "knowledge", "optional": False}],
                    "prompt": kwargs.get("system_prompt", 
                        "You are an intelligent assistant. Please summarize the content of the knowledge base to answer "
                        "the question. Please list the data in the knowledge base and answer in detail. When all knowledge "
                        "base content is irrelevant to the question, your answer must include the sentence \"The answer you "
                        "are looking for is not found in the knowledge base!\" Answers need to consider chat history.\n"
                        "      Here is the knowledge base:\n      {knowledge}\n      The above is the knowledge base."
                    )
                }
            }
            
            # NOTE: Tavily web search is DISABLED by default
            # Tavily supplements KB results with internet search, which pollutes KB-only queries
            # Only enable if explicitly requested via kwargs
            if kwargs.get("enable_tavily") and settings.tavily_api_key:
                payload["prompt"]["tavily_api_key"] = settings.tavily_api_key
            
            response = self._retry_request(
                "POST",
                f"{self.api_url}/chats",
                headers={**self._get_headers(), "Content-Type": "application/json"},
                json=payload
            )
            
            if response.status_code == 200:
                result = response.json()
                if result.get("code") == 0:
                    chat_id = result["data"]["id"]
                    logger.info(f"✅ Created RAGFlow chat: {name} (ID: {chat_id})")
                    return result["data"]
                else:
                    logger.error(f"Failed to create chat {name}: {result.get('message')}")
                    return None
            else:
                logger.error(f"Failed to create chat {name}: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error creating chat {name}: {e}")
            return None
    
    def delete_chat(self, chat_ids: list[str]) -> bool:
        """
        Delete one or more chats from RAGFlow.
        
        Args:
            chat_ids: List of chat IDs to delete
        
        Returns:
            True if successful, False otherwise
        """
        if not self.enabled:
            return False
        
        try:
            response = self._retry_request(
                "DELETE",
                f"{self.api_url}/chats",
                headers={**self._get_headers(), "Content-Type": "application/json"},
                json={"ids": chat_ids}
            )
            
            if response.status_code == 200:
                result = response.json()
                if result.get("code") == 0:
                    logger.info(f"✅ Deleted {len(chat_ids)} RAGFlow chat(s)")
                    return True
            return False
        except Exception as e:
            logger.error(f"Error deleting chats: {e}")
            return False
    
    def chat_completion(
        self,
        chat_id: str,
        question: str,
        session_id: Optional[str] = None,
        stream: bool = False
    ) -> Optional[Dict]:
        """
        Send a question to a RAGFlow chat and get a response.
        
        Args:
            chat_id: ID of the chat to query
            question: The question to ask
            session_id: Optional session ID for conversation continuity
            stream: Whether to stream the response (default False)
        
        Returns:
            Dict with 'answer', 'reference' (chunks, doc_aggs), or None if failed
        """
        if not self.enabled:
            logger.warning("RAGFlow is disabled, cannot query chat")
            return None
        
        try:
            payload = {
                "question": question,
                "stream": stream
            }
            if session_id:
                payload["session_id"] = session_id
            
            response = self._retry_request(
                "POST",
                f"{self.api_url}/chats/{chat_id}/completions",
                headers={**self._get_headers(), "Content-Type": "application/json"},
                json=payload,
                timeout=60  # Longer timeout for LLM generation
            )
            
            if response.status_code == 200:
                result = response.json()
                if result.get("code") == 0:
                    data = result.get("data", {})
                    logger.info(f"✅ Chat completion successful for chat {chat_id}")
                    return data
                else:
                    logger.error(f"RAGFlow chat error: {result.get('message')}")
                    return None
            else:
                logger.error(f"RAGFlow chat failed: {response.status_code} - {response.text[:200]}")
                return None
                
        except Exception as e:
            logger.error(f"Error in chat completion: {e}")
            return None

    def get_dataset(self, name: str) -> Optional[Dict]:
        """Get dataset by name."""
        if not self.enabled:
            return None
        
        try:
            response = self._retry_request(
                "GET",
                f"{self.api_url}/datasets",
                headers=self._get_headers(),
                params={"name": name, "page": 1, "page_size": 10}
            )
            
            if response.status_code == 200:
                result = response.json()
                if result.get("code") == 0:
                    datasets = result.get("data", [])
                    for ds in datasets:
                        if ds.get("name") == name:
                            return ds
            return None
        except Exception as e:
            logger.error(f"Error getting dataset {name}: {e}")
            return None
    
    def delete_document(self, dataset_id: str, document_id: str) -> bool:
        """
        Delete a document from a RAGFlow dataset.
        
        Args:
            dataset_id: ID of the dataset containing the document
            document_id: ID of the document to delete
        
        Returns:
            True if successful, False otherwise
        """
        if not self.enabled:
            logger.debug(f"RAGFlow disabled, skipping delete of document {document_id}")
            return False
        
        if not self.base_url or not self.api_key:
            logger.warning("RAGFlow API URL or API key not configured")
            return False
        
        try:
            # RAGFlow API: DELETE /api/v1/datasets/{dataset_id}/documents
            # Body: {"ids": ["doc_id1", "doc_id2"]}
            response = self._retry_request(
                "DELETE",
                f"{self.api_url}/datasets/{dataset_id}/documents",
                headers={**self._get_headers(), "Content-Type": "application/json"},
                json={"ids": [document_id]},
                timeout=15
            )
            
            if response.status_code == 200:
                result = response.json()
                if result.get("code") == 0:
                    logger.info(f"✅ Deleted document {document_id} from RAGFlow dataset {dataset_id}")
                    return True
                else:
                    logger.error(f"RAGFlow delete error: {result.get('message')}")
                    return False
            else:
                logger.error(f"RAGFlow delete failed: {response.status_code} - {response.text[:200]}")
                return False
                
        except Exception as e:
            logger.error(f"Error deleting document {document_id} from RAGFlow: {e}")
            return False
    
    def trigger_parsing(self, dataset_id: str, document_ids: list[str]) -> bool:
        """
        Trigger parsing for documents in a RAGFlow dataset.
        
        This is REQUIRED after uploading documents - RAGFlow does NOT auto-parse.
        Parsing converts raw documents into searchable chunks with embeddings.
        
        Args:
            dataset_id: ID of the dataset containing the documents
            document_ids: List of document IDs to parse
        
        Returns:
            True if parsing was triggered successfully, False otherwise
        """
        if not self.enabled:
            logger.debug("RAGFlow disabled, skipping parsing trigger")
            return False
        
        if not document_ids:
            logger.warning("No document IDs provided for parsing")
            return False
        
        try:
            # CRITICAL: Use /chunks endpoint to trigger parsing, NOT /documents/{id}/run
            parse_url = f"{self.api_url}/datasets/{dataset_id}/chunks"
            parse_payload = {"document_ids": document_ids}
            
            response = self._retry_request(
                "POST",
                parse_url,
                headers={**self._get_headers(), "Content-Type": "application/json"},
                json=parse_payload,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                if result.get("code") == 0:
                    logger.info(f"✅ Parsing triggered for {len(document_ids)} document(s) in dataset {dataset_id}")
                    return True
                else:
                    logger.error(f"RAGFlow parsing error: {result.get('message')}")
                    return False
            else:
                logger.error(f"RAGFlow parsing failed: {response.status_code} - {response.text[:200]}")
                return False
                
        except Exception as e:
            logger.error(f"Error triggering parsing for documents in dataset {dataset_id}: {e}")
            return False
    
    def upload_document(
        self,
        dataset_id: str,
        document_name: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Upload a document to RAGFlow dataset using official SDK file upload pattern.
        
        Args:
            dataset_id: ID of the dataset to upload to
            document_name: Document filename (e.g., "video_id.txt")
            content: Document content (transcript text)
            metadata: Additional metadata (not directly supported in file upload, stored in content)
        
        Returns:
            True if successful, False otherwise
        """
        if not self.enabled:
            logger.debug(f"RAGFlow disabled, skipping upload of {document_name}")
            return False
        
        if not self.base_url or not self.api_key:
            logger.warning("RAGFlow API URL or API key not configured")
            return False
        
        try:
            # Prepare file-like object from text content
            # RAGFlow expects multipart/form-data file upload
            file_obj = BytesIO(content.encode('utf-8'))
            
            # Add metadata as header in the content if provided
            if metadata:
                header_lines = ["--- Document Metadata ---"]
                for key, value in metadata.items():
                    header_lines.append(f"{key}: {value}")
                header_lines.append("--- End Metadata ---\n\n")
                header = "\n".join(header_lines)
                
                # Recreate file with header
                full_content = header + content
                file_obj = BytesIO(full_content.encode('utf-8'))
            
            files = {
                'file': (document_name, file_obj, 'text/plain')
            }
            
            response = self._retry_request(
                "POST",
                f"{self.api_url}/datasets/{dataset_id}/documents",
                headers={"Authorization": f"Bearer {self.api_key}"},  # Don't include Content-Type for multipart
                files=files,
                timeout=30
            )
            
            if response.status_code in [200, 201]:
                result = response.json()
                if result.get("code") == 0:
                    logger.info(f"✅ Uploaded document {document_name} to RAGFlow dataset {dataset_id}")
                    return True
                else:
                    logger.error(f"RAGFlow API error: {result.get('message')}")
                    return False
            else:
                logger.error(
                    f"Failed to upload document {document_name}: "
                    f"{response.status_code} - {response.text[:200]}"
                )
                return False
                
        except requests.exceptions.Timeout:
            logger.error(f"Timeout uploading document {document_name} to RAGFlow")
            return False
        except Exception as e:
            logger.error(f"Error uploading document {document_name} to RAGFlow: {e}")
            return False
    
    def upload_document_and_get_id(
        self,
        dataset_id: str,
        document_name: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None,
        auto_parse: bool = True
    ) -> Optional[str]:
        """
        Upload a document to RAGFlow dataset and return the document ID.
        
        Args:
            dataset_id: ID of the dataset to upload to
            document_name: Document filename (e.g., "script_abc123.txt")
            content: Document content (text)
            metadata: Additional metadata to include in document header
            auto_parse: If True, trigger parsing immediately after upload (default: True)
        
        Returns:
            Document ID if successful, None otherwise
        """
        if not self.enabled:
            logger.debug(f"RAGFlow disabled, skipping upload of {document_name}")
            return None
        
        if not self.base_url or not self.api_key:
            logger.warning("RAGFlow API URL or API key not configured")
            return None
        
        try:
            # Prepare file-like object from text content
            file_obj = BytesIO(content.encode('utf-8'))
            
            # Add metadata as header in the content if provided
            if metadata:
                header_lines = ["--- Document Metadata ---"]
                for key, value in metadata.items():
                    header_lines.append(f"{key}: {value}")
                header_lines.append("--- End Metadata ---\n\n")
                header = "\n".join(header_lines)
                full_content = header + content
                file_obj = BytesIO(full_content.encode('utf-8'))
            
            files = {
                'file': (document_name, file_obj, 'text/plain')
            }
            
            response = self._retry_request(
                "POST",
                f"{self.api_url}/datasets/{dataset_id}/documents",
                headers={"Authorization": f"Bearer {self.api_key}"},
                files=files,
                timeout=30
            )
            
            if response.status_code in [200, 201]:
                result = response.json()
                logger.debug(f"RAGFlow upload response: {result}")
                if result.get("code") == 0:
                    # RAGFlow returns array of documents, get first one
                    data = result.get("data", [])
                    if data and len(data) > 0:
                        doc_id = data[0].get("id")
                        logger.info(f"✅ Uploaded document {document_name} to RAGFlow (ID: {doc_id})")
                        
                        # Trigger parsing if requested (default behavior)
                        if auto_parse and doc_id:
                            self.trigger_parsing(dataset_id, [doc_id])
                        
                        return doc_id
                    else:
                        logger.error(f"RAGFlow upload succeeded but no document ID returned")
                        return None
                else:
                    logger.error(f"RAGFlow API error: {result.get('message')}")
                    return None
            else:
                logger.error(
                    f"Failed to upload document {document_name}: "
                    f"{response.status_code} - {response.text[:200]}"
                )
                return None
                
        except requests.exceptions.Timeout:
            logger.error(f"Timeout uploading document {document_name} to RAGFlow")
            return None
        except Exception as e:
            logger.error(f"Error uploading document {document_name} to RAGFlow: {e}")
            return None

    def wait_for_document_parsed(
        self, 
        dataset_id: str, 
        document_id: str, 
        timeout_seconds: int = 30,
        poll_interval: float = 1.0
    ) -> bool:
        """
        Wait for a document to finish parsing.
        
        Args:
            dataset_id: Dataset ID containing the document
            document_id: Document ID to check
            timeout_seconds: Maximum time to wait (default 30s)
            poll_interval: Time between status checks (default 1s)
        
        Returns:
            True if document is parsed successfully, False if timeout or error
        """
        if not self.enabled:
            return False
        
        import time
        start_time = time.time()
        
        while time.time() - start_time < timeout_seconds:
            try:
                response = requests.get(
                    f"{self.api_url}/datasets/{dataset_id}/documents",
                    headers=self._get_headers(),
                    params={"id": document_id},
                    timeout=10
                )
                
                if response.status_code == 200:
                    result = response.json()
                    if result.get("code") == 0:
                        docs = result.get("data", {}).get("docs", [])
                        for doc in docs:
                            if doc.get("id") == document_id:
                                run_status = doc.get("run")
                                # RAGFlow statuses: UNSTART, RUNNING, CANCEL, DONE, FAIL
                                if run_status == "DONE":
                                    logger.info(f"✅ Document {document_id} parsing complete")
                                    return True
                                elif run_status == "FAIL":
                                    logger.error(f"❌ Document {document_id} parsing failed")
                                    return False
                                else:
                                    logger.debug(f"Document {document_id} status: {run_status}")
                
                time.sleep(poll_interval)
                
            except Exception as e:
                logger.warning(f"Error checking document status: {e}")
                time.sleep(poll_interval)
        
        logger.warning(f"Timeout waiting for document {document_id} to parse")
        return False

    def get_dataset_info(self, dataset_id: str) -> Optional[Dict]:
        """Get information about a dataset by ID."""
        if not self.enabled:
            return None
        
        try:
            response = requests.get(
                f"{self.api_url}/datasets/{dataset_id}",
                headers=self._get_headers(),
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                if result.get("code") == 0:
                    return result.get("data")
            return None
                
        except Exception as e:
            logger.error(f"Error getting dataset info: {e}")
            return None

    def get_dataset_info_detailed(self, dataset_id: str) -> tuple[Optional[Dict], Optional[Dict[str, Any]]]:
        """Get dataset info and return structured error details on failure.

        Returns:
            (data, error)
            - data: dataset dict when successful
            - error: dict with keys like {code, message, http_status} when failed
        """
        if not self.enabled:
            return None, {"code": "disabled", "message": "RAGFlow is disabled"}

        try:
            response = self._retry_request(
                "GET",
                f"{self.api_url}/datasets/{dataset_id}",
                headers=self._get_headers(),
            )

            if response.status_code != 200:
                return None, {
                    "http_status": response.status_code,
                    "message": (response.text or "")[:500],
                }

            result = response.json()
            if result.get("code") == 0:
                return result.get("data"), None

            return None, {
                "code": result.get("code"),
                "message": result.get("message", "Unknown error"),
            }

        except Exception as e:
            logger.error(f"Error getting dataset info: {e}")
            return None, {"code": "exception", "message": str(e)}

    def list_datasets(self, page: int = 1, page_size: int = 100) -> tuple[Optional[list[Dict[str, Any]]], Optional[Dict[str, Any]]]:
        """List datasets and return structured error details on failure."""
        if not self.enabled:
            return None, {"code": "disabled", "message": "RAGFlow is disabled"}

        try:
            response = self._retry_request(
                "GET",
                f"{self.api_url}/datasets",
                headers=self._get_headers(),
                params={"page": page, "page_size": page_size},
            )

            if response.status_code != 200:
                return None, {
                    "http_status": response.status_code,
                    "message": (response.text or "")[:500],
                }

            result = response.json()
            if result.get("code") == 0:
                data = result.get("data")
                if isinstance(data, dict):
                    # Some RAGFlow endpoints use {"data": {"datasets": [...]}}
                    return data.get("items") or data.get("datasets") or data.get("data") or [], None
                if isinstance(data, list):
                    return data, None
                return [], None

            return None, {
                "code": result.get("code"),
                "message": result.get("message", "Unknown error"),
            }

        except Exception as e:
            logger.error(f"Error listing datasets: {e}")
            return None, {"code": "exception", "message": str(e)}

    def delete_dataset_detailed(self, dataset_id: str) -> tuple[bool, Optional[Dict[str, Any]]]:
        """Delete a dataset and return structured error details on failure."""
        if not self.enabled:
            return False, {"code": "disabled", "message": "RAGFlow is disabled"}

        try:
            response = self._retry_request(
                "DELETE",
                f"{self.api_url}/datasets",
                headers={**self._get_headers(), "Content-Type": "application/json"},
                json={"ids": [dataset_id]},
                timeout=30,
            )

            if response.status_code != 200:
                return False, {
                    "http_status": response.status_code,
                    "message": (response.text or "")[:500],
                }

            result = response.json()
            if result.get("code") == 0:
                return True, None

            return False, {
                "code": result.get("code"),
                "message": result.get("message", "Unknown error"),
            }

        except Exception as e:
            logger.error(f"Error deleting dataset {dataset_id}: {e}")
            return False, {"code": "exception", "message": str(e)}

    def delete_chat_detailed(self, chat_id: str) -> tuple[bool, Optional[Dict[str, Any]]]:
        """Delete a chat and return structured error details on failure."""
        if not self.enabled:
            return False, {"code": "disabled", "message": "RAGFlow is disabled"}

        try:
            response = self._retry_request(
                "DELETE",
                f"{self.api_url}/chats",
                headers={**self._get_headers(), "Content-Type": "application/json"},
                json={"ids": [chat_id]},
                timeout=30,
            )

            if response.status_code != 200:
                return False, {
                    "http_status": response.status_code,
                    "message": (response.text or "")[:500],
                }

            result = response.json()
            if result.get("code") == 0:
                return True, None

            return False, {
                "code": result.get("code"),
                "message": result.get("message", "Unknown error"),
            }

        except Exception as e:
            logger.error(f"Error deleting chat {chat_id}: {e}")
            return False, {"code": "exception", "message": str(e)}

    def find_dataset_by_name(
        self,
        name: str,
        *,
        page_size: int = 100,
        max_pages: int = 10,
    ) -> tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:
        """Find a dataset by exact name across pages."""
        if not self.enabled:
            return None, {"code": "disabled", "message": "RAGFlow is disabled"}

        name_normalized = (name or "").strip()
        if not name_normalized:
            return None, {"code": "invalid", "message": "Dataset name is empty"}

        best_match: Optional[Dict[str, Any]] = None
        for page in range(1, max_pages + 1):
            datasets, err = self.list_datasets(page=page, page_size=page_size)
            if err:
                return None, err
            if not datasets:
                break

            for ds in datasets:
                if (ds.get("name") or "").strip() == name_normalized:
                    if not best_match:
                        best_match = ds
                        continue

                    # Prefer most recently updated/created if fields exist
                    candidate_score = ds.get("update_time") or ds.get("updated_at") or ds.get("create_time") or ds.get("created_at")
                    best_score = best_match.get("update_time") or best_match.get("updated_at") or best_match.get("create_time") or best_match.get("created_at")
                    if candidate_score and best_score and candidate_score > best_score:
                        best_match = ds

            if best_match:
                return best_match, None

        return None, {"code": "not_found", "message": f"Dataset not found by name: {name_normalized}"}
    
    def retrieve_chunks(
        self, 
        dataset_ids: list[str], 
        question: str, 
        top_k: int = 10,
        document_ids: Optional[list[str]] = None,
        similarity_threshold: float = 0.2,
        vector_similarity_weight: float = 0.5,
        enable_keywords: bool = True
    ) -> Optional[Dict]:
        """
        Retrieve relevant chunks from RAGFlow datasets using HYBRID search.
        
        HYBRID SEARCH combines:
        - Semantic/vector similarity (embedding-based, understands meaning)
        - Keyword/term matching (exact text matches like "Week 9")
        
        Args:
            dataset_ids: List of dataset IDs to query
            question: Search query/question
            top_k: Number of chunks to return (default 10)
            document_ids: Optional list of specific document IDs to search within
            similarity_threshold: Minimum similarity score (0.0-1.0, default 0.2)
            vector_similarity_weight: Weight for semantic search vs keyword (0.0-1.0, default 0.3)
                - Lower value = more weight on keyword matching
                - Higher value = more weight on semantic similarity
                - 0.5 = balanced hybrid (50% semantic, 50% keyword) - DEFAULT
            enable_keywords: Enable keyword/term matching (default True for hybrid search)
        
        Returns:
            Dict with structure: {
                "chunks": [
                    {
                        "content": str,  # Full text content
                        "document_id": str,
                        "document_keyword": str,  # Original filename
                        "similarity": float,  # Overall similarity score (hybrid)
                        "vector_similarity": float,  # Semantic score
                        "term_similarity": float  # Keyword score
                    },
                    ...
                ],
                "doc_aggs": [...],  # Document aggregations
                "total": int  # Total number of chunks found
            }
            Returns None if RAGFlow is disabled or request fails.
        """
        if not self.enabled:
            logger.warning("RAGFlow is disabled, cannot retrieve chunks")
            return None
        
        try:
            # INTELLIGENT FALLBACK: Long queries (>500 chars) can exceed OpenSearch maxClauseCount (1024)
            # when using hybrid search with keywords=True. Use semantic-only for long queries.
            query_too_long = len(question) > 500
            use_hybrid = enable_keywords and not query_too_long
            
            if query_too_long:
                logger.info(
                    f"⚠️ Query length ({len(question)} chars) exceeds 500, "
                    f"using semantic-only search to avoid OpenSearch clause limit"
                )
            
            payload = {
                "dataset_ids": dataset_ids,
                "question": question,
                "top_k": top_k,
                "similarity_threshold": similarity_threshold,
                "vector_similarity_weight": vector_similarity_weight if use_hybrid else 1.0,  # 1.0 = pure semantic
                "keywords": use_hybrid  # Explicitly disable keywords for long queries
            }
            
            # Also truncate very long questions to avoid issues
            if len(question) > 500:
                # Use first 500 chars for search, the full question is just for context
                payload["question"] = question[:500]
                logger.info(f"📝 Truncated query from {len(question)} to 500 chars for search")
            
            if document_ids:
                payload["document_ids"] = document_ids
            
            response = requests.post(
                f"{self.api_url}/retrieval",
                headers=self._get_headers(),
                json=payload,
                timeout=30  # Longer timeout for retrieval
            )
            
            if response.status_code == 200:
                result = response.json()
                if result.get("code") == 0:
                    data = result.get("data", {})
                    logger.info(
                        f"✅ Retrieved {data.get('total', 0)} chunks from RAGFlow "
                        f"for query: '{question[:50]}...'"
                    )
                    return data
                else:
                    logger.error(
                        f"RAGFlow retrieval error (code {result.get('code')}): "
                        f"{result.get('message', 'Unknown error')}"
                    )
                    return None
            else:
                logger.error(
                    f"RAGFlow retrieval failed: {response.status_code} - "
                    f"{response.text[:200]}"
                )
                return None
                
        except requests.exceptions.Timeout:
            logger.error(f"Timeout retrieving chunks from RAGFlow for query: {question[:50]}")
            return None
        except Exception as e:
            logger.error(f"Error retrieving chunks from RAGFlow: {e}")
            return None

    def retrieve_chunks_detailed(
        self,
        dataset_ids: list[str],
        question: str,
        top_k: int = 10,
        document_ids: Optional[list[str]] = None,
        similarity_threshold: float = 0.2,
        vector_similarity_weight: float = 0.5,
        enable_keywords: bool = True,
    ) -> tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:
        """Like retrieve_chunks(), but returns structured error details."""
        if not self.enabled:
            return None, {"code": "disabled", "message": "RAGFlow is disabled"}

        try:
            query_too_long = len(question) > 500
            use_hybrid = enable_keywords and not query_too_long

            payload: Dict[str, Any] = {
                "dataset_ids": dataset_ids,
                "question": question[:500] if len(question) > 500 else question,
                "top_k": top_k,
                "similarity_threshold": similarity_threshold,
                "vector_similarity_weight": vector_similarity_weight if use_hybrid else 1.0,
                "keywords": use_hybrid,
            }
            if document_ids:
                payload["document_ids"] = document_ids

            response = self._retry_request(
                "POST",
                f"{self.api_url}/retrieval",
                headers=self._get_headers(),
                json=payload,
                timeout=30,
            )

            if response.status_code != 200:
                return None, {
                    "http_status": response.status_code,
                    "message": (response.text or "")[:500],
                }

            result = response.json()
            if result.get("code") == 0:
                return result.get("data", {}), None

            return None, {
                "code": result.get("code"),
                "message": result.get("message", "Unknown error"),
            }

        except requests.exceptions.Timeout:
            return None, {"code": "timeout", "message": "Timeout retrieving chunks from RAGFlow"}
        except Exception as e:
            return None, {"code": "exception", "message": str(e)}


# Singleton instance
_ragflow_client: Optional[RAGFlowClient] = None


def get_ragflow_client() -> RAGFlowClient:
    """Get or create RAGFlow client singleton."""
    global _ragflow_client
    if _ragflow_client is None:
        _ragflow_client = RAGFlowClient()
    return _ragflow_client


def upload_video_to_ragflow(
    dataset_id: str,
    video_id: str,
    title: str,
    content: str,
    metadata: dict = None
) -> bool:
    """
    Upload video transcript directly to a RAGFlow dataset (simple version).
    
    Args:
        dataset_id: RAGFlow dataset ID (from knowledge_bases.ragflow_dataset_id)
        video_id: YouTube video ID (used as filename)
        title: Video title
        content: Transcript text
        metadata: Optional metadata dict
    
    Returns:
        True if successful, False otherwise
    """
    client = get_ragflow_client()
    
    if not client.enabled:
        logger.debug("RAGFlow integration disabled")
        return False
    
    try:
        # Create temporary text file with transcript
        import tempfile
        import os
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
            f.write(f"Title: {title}\n\n")
            if metadata:
                f.write("Metadata:\n")
                for key, value in metadata.items():
                    f.write(f"  {key}: {value}\n")
                f.write("\n")
            f.write(f"Transcript:\n{content}")
            temp_path = f.name
        
        try:
            # Upload document using requests directly (like our successful curl test)
            import requests
            
            # Read file content first to avoid file handle issues
            with open(temp_path, 'rb') as f:
                file_content = f.read()
            
            headers = client._get_headers()
            url = f"{client.api_url}/datasets/{dataset_id}/documents"
            
            # Debug logging
            logger.info(f"RAGFlow upload URL: {url}")
            logger.info(f"RAGFlow headers: {headers}")
            logger.info(f"File size: {len(file_content)} bytes")
            
            files = {'file': (f'{video_id}.txt', file_content, 'text/plain')}
            response = requests.post(url, headers=headers, files=files, timeout=30)
            
            logger.info(f"RAGFlow response status: {response.status_code}")
            logger.info(f"RAGFlow response body: {response.text[:500]}")
            
            if response.status_code == 200:
                result = response.json()
                logger.info(f"RAGFlow result code: {result.get('code')}, message: {result.get('message')}")
                if result.get('code') == 0:
                    # Get document ID from response
                    doc_data = result.get('data', [])
                    if doc_data and len(doc_data) > 0:
                        doc_id = doc_data[0].get('id')
                        if doc_id:
                            # Trigger parsing immediately after upload using CORRECT endpoint
                            logger.info(f"🔄 Triggering parsing for document {doc_id}...")
                            # CRITICAL: Use /chunks endpoint, NOT /documents/{id}/run
                            parse_url = f"{client.api_url}/datasets/{dataset_id}/chunks"
                            parse_payload = {"document_ids": [doc_id]}
                            parse_response = requests.post(
                                parse_url, 
                                headers={**headers, 'Content-Type': 'application/json'}, 
                                json=parse_payload,
                                timeout=10
                            )
                            
                            if parse_response.status_code == 200:
                                parse_result = parse_response.json()
                                if parse_result.get('code') == 0:
                                    logger.info(f"✅ Parsing triggered for {video_id} (doc_id: {doc_id})")
                                else:
                                    logger.warning(f"⚠️ Parse API returned error: {parse_result}")
                            else:
                                logger.warning(f"⚠️ Could not trigger parsing for {video_id}: {parse_response.status_code}")
                    
                    logger.info(f"✅ Uploaded {video_id} to RAGFlow dataset {dataset_id}")
                    return True
                else:
                    logger.error(f"RAGFlow upload failed (code {result.get('code')}): {result.get('message')}")
                    return False
            else:
                logger.error(f"RAGFlow upload HTTP error {response.status_code}: {response.text[:500]}")
                return False
                
        finally:
            # Clean up temp file
            if os.path.exists(temp_path):
                os.unlink(temp_path)
            
    except Exception as e:
        logger.error(f"Error uploading {video_id} to RAGFlow: {e}")
        return False


def upload_to_ragflow(
    video_id: str,
    channel_id: str,
    channel_name: Optional[str],
    title: str,
    content: str,
    source_format: str,
    had_punctuation: bool,
    processing_cost_usd: float = 0.0,
    **extra_metadata
) -> bool:
    """
    Upload video transcript to RAGFlow knowledge base using official SDK pattern.
    
    Creates a dataset (Knowledge Base) per channel and uploads transcripts as text files.
    
    Args:
        video_id: YouTube video ID
        channel_id: YouTube channel ID
        channel_name: Channel name (for collection organization)
        title: Video title
        content: Transcript text
        source_format: vtt, json3, or whisper
        had_punctuation: Whether original had good punctuation
        processing_cost_usd: Cost of processing (0 for direct upload)
        **extra_metadata: Additional metadata fields
    
    Returns:
        True if successful, False otherwise
    """
    client = get_ragflow_client()
    
    if not client.enabled:
        logger.debug("RAGFlow integration disabled")
        return False
    
    # Determine dataset name from channel
    dataset_name = f"YouTube-{channel_name or channel_id}"
    
    try:
        # Get or create dataset
        dataset = client.get_dataset(dataset_name)
        
        if not dataset:
            dataset = client.create_dataset(
                name=dataset_name,
                description=f"YouTube transcripts from {channel_name or channel_id}",
                chunk_method="naive",  # Simple chunking for transcripts
                permission="me"
            )
        
        if not dataset:
            logger.error(f"Failed to get or create dataset {dataset_name}")
            return False
        
        dataset_id = dataset.get("id")
        if not dataset_id:
            logger.error(f"Dataset {dataset_name} has no ID")
            return False
        
        # Build metadata to include in document
        metadata = {
            "video_id": video_id,
            "channel_id": channel_id,
            "channel_name": channel_name,
            "title": title,
            "source_format": source_format,
            "quality": "high" if had_punctuation else "low",
            "had_punctuation": had_punctuation,
            "processing_cost_usd": processing_cost_usd,
            "uploaded_at": datetime.utcnow().isoformat(),
            **extra_metadata
        }
        
        # Upload document as text file
        document_name = f"{video_id}.txt"
        success = client.upload_document(
            dataset_id=dataset_id,
            document_name=document_name,
            content=content,
            metadata=metadata
        )
        
        if success:
            logger.info(
                f"✅ Uploaded {video_id} to RAGFlow "
                f"(dataset: {dataset_name}, quality: {'high' if had_punctuation else 'low'}, "
                f"cost: ${processing_cost_usd:.6f})"
            )
        
        return success
        
    except Exception as e:
        logger.error(f"Error in upload_to_ragflow for {video_id}: {e}")
        return False
