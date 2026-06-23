# RAGFlow Parser Settings Guide

**Purpose**: Document optimal RAGFlow dataset configuration for quality-focused content processing.

**Last Updated**: November 25, 2025  
**Context**: After debugging Week 7/9 retrieval issues caused by 512-token chunks splitting titles

---

## Critical Settings (ALWAYS SET)

### 1. Chunk Size: 1536 tokens
**API**: `chunk_token_num: 1536`  
**UI**: "Recommended chunk size" slider  
**Range**: 1-2048 tokens  
**Default**: 512 tokens ❌ TOO SMALL

**Why 1536?**
- Default 512 tokens (~350-400 words) splits structured content like:
  - "Week 7: Setting Yourself Free Through the Practice of Forgiveness"
  - Title in Chunk A, "forgiveness" in Chunk B
- 1536 tokens (~1000-1200 words) keeps full sections intact
- Query "What is Week 7 about?" finds chunks with BOTH title AND content

**Evidence**: Week 8 worked (shorter title), Week 7/9 failed (longer titles)

---

## PDF Parser Options

### Option 1: DeepDoc (RECOMMENDED)
**API**: `layout_recognize: "DeepDoc"`  
**UI**: PDF parser dropdown → "DeepDoc"

**Best for**:
- ✅ PDFs with clear structure (headers, sections, chapters)
- ✅ Books, courses, manuals, documentation
- ✅ Documents where hierarchy matters (Week 1 → Week 2 → Lesson 3)
- ✅ Multi-column layouts

**How it works**:
- Uses deep learning to recognize document structure
- Preserves headings, subheadings, lists
- Better context preservation (knows Week 7 is a title)

**Example**: BTI Training course PDF (9 weeks, 18 lessons, structured content)

---

### Option 2: Naive (Simple extraction)
**API**: `layout_recognize: "naive"` or omit field  
**UI**: PDF parser dropdown → "Naive"

**Best for**:
- ✅ Plain text PDFs (no complex layout)
- ✅ Single-column text documents
- ✅ When DeepDoc over-complicates extraction

**How it works**:
- Simple text extraction without structure analysis
- Faster processing
- Less accurate for structured documents

**Example**: Simple meeting notes, plain transcripts

---

### Option 3: Other Parsers

**Picture**: For image-heavy PDFs (OCR required)  
**Table**: For spreadsheet-like documents  
**One**: Treats entire document as single chunk (not recommended for large docs)

---

## Other Important Settings

### Delimiter
**API**: `delimiter: "\n"`  
**UI**: "Delimiter for text"  
**Purpose**: Where to split chunks (newline = natural paragraph boundaries)

### HTML-to-Excel Conversion
**API**: `html4excel: false`  
**UI**: "Excel to HTML" toggle  
**Purpose**: Keep Excel files as-is (don't convert to HTML)

### PDF Batch Size
**API**: `task_page_size: 12`  
**UI**: Not visible in UI  
**Purpose**: Process 12 PDF pages at a time (balanced performance)

### Auto-Keywords
**API**: `auto_keywords: 4`  
**UI**: "Auto-keyword" slider  
**Purpose**: Extract 4 keywords per chunk for better hybrid search

### Auto-Questions
**API**: `auto_questions: 2`  
**UI**: "Auto-question" slider  
**Purpose**: Generate 2 questions per chunk for better query matching

---

## Advanced Features (Usually Disabled)

### RAPTOR
**API**: `raptor: { use_raptor: false }`  
**Purpose**: Hierarchical summarization (builds tree of summaries)  
**When to enable**: Very large KBs (thousands of docs) where multi-level abstraction helps

### GraphRAG
**API**: `graphrag: { use_graphrag: false }`  
**Purpose**: Knowledge graph construction (entities + relationships)  
**When to enable**: When querying relationships (e.g., "Who is connected to X?")

---

## Complete Example (Production Settings)

```json
{
  "chunk_method": "naive",
  "parser_config": {
    "chunk_token_num": 1536,
    "layout_recognize": "DeepDoc",
    "delimiter": "\n",
    "html4excel": false,
    "task_page_size": 12,
    "auto_keywords": 4,
    "auto_questions": 2,
    "raptor": { "use_raptor": false },
    "graphrag": { "use_graphrag": false }
  }
}
```

---

## Updating Existing Datasets

**API Endpoint**: `PUT /api/v1/datasets/{dataset_id}`

**PowerShell Example**:
```powershell
$payload = @{
    chunk_method = "naive"
    parser_config = @{
        chunk_token_num = 1536
        layout_recognize = "DeepDoc"
        delimiter = "\n"
        html4excel = $false
        task_page_size = 12
        auto_keywords = 4
        auto_questions = 2
    }
} | ConvertTo-Json

Invoke-RestMethod `
    -Uri "http://localhost:9380/api/v1/datasets/$datasetId" `
    -Method Put `
    -Headers @{ "Authorization" = "Bearer $apiKey" } `
    -Body $payload
```

**IMPORTANT**: After updating settings, **trigger document re-parse**:

```powershell
# Get document IDs
$docs = Invoke-RestMethod `
    -Uri "http://localhost:9380/api/v1/datasets/$datasetId/documents" `
    -Method Get `
    -Headers @{ "Authorization" = "Bearer $apiKey" }

# Trigger re-parse
$parsePayload = @{ document_ids = $docs.data.docs.id } | ConvertTo-Json
Invoke-RestMethod `
    -Uri "http://localhost:9380/api/v1/datasets/$datasetId/chunks" `
    -Method Post `
    -Headers @{ "Authorization" = "Bearer $apiKey" } `
    -Body $parsePayload
```

---

## Testing Chunk Quality

After creating/updating KB, verify chunks are correct:

```powershell
# Test retrieval
.\test-refiner-kb-context.ps1

# Expected:
# - Week 7 mentions "forgiveness" ✅
# - Week 8 mentions "intuition" ✅
# - Week 9 mentions "support system" ✅
```

---

## References

- RAGFlow API Docs: `https://ragflow.io/docs/dev/http_api_reference`
- Dataset Management: Section "DATASET MANAGEMENT"
- Update Dataset: `PUT /api/v1/datasets/{dataset_id}`
- Parser Config Options: See "parser_config" field documentation

---

## Historical Context

**Problem (Nov 25, 2025)**:
- Created BTI Training KB with default 512-token chunks
- Week 7 retrieval returned "Increasing Your Sense of Deserving" (Week 3)
- Actual Week 7 content: "Setting Yourself Free Through the Practice of Forgiveness"
- Root cause: 512 tokens split "Week 7: ...Forgiveness" across 2 chunks

**Solution**:
- Increased chunk size to 1536 tokens
- Week titles now stay intact with their content
- Retrieval accuracy improved dramatically

**Lesson**: Always use 1536+ tokens for structured documents with section headers.
