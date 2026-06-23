/**
 * API Configuration and Utilities
 * Centralized API client for composer-sandbox
 */

// RAGFlow API (composer package) - port 9380
export const RAGFLOW_API_URL =
  process.env.RAGFLOW_API_URL ||
  process.env.NEXT_PUBLIC_RAGFLOW_API_URL ||
  'http://ragflow:9380';
export const RAGFLOW_API_KEY =
  process.env.RAGFLOW_API_KEY ||
  process.env.NEXT_PUBLIC_RAGFLOW_API_KEY;

// Backend API (downloader package) - port 58000
export const API_BASE_URL =
  process.env.API_PROXY_TARGET ||
  process.env.NEXT_PUBLIC_API_URL ||
  'http://api-composer:8000';

// Producer API (producer package) - port 3201
export const PRODUCER_API_URL = process.env.NEXT_PUBLIC_PRODUCER_API_URL || 'http://localhost:3201';

// Curator API (curator package) - port 3101
export const CURATOR_API_URL = process.env.NEXT_PUBLIC_CURATOR_API_URL || 'http://localhost:3101';

/**
 * SWR fetcher function
 * Automatically routes to correct API based on URL path
 * - /api/v1/* routes to RAGFlow API (port 9380) with auth
 * - Everything else routes to Backend API (port 58000)
 * 
 * CLIENT-SIDE: Uses Next.js API proxy (/api/[...path])
 * SERVER-SIDE: Calls backend directly via Docker DNS
 */
const formatApiErrorMessage = (errorData: any, fallback: string) => {
  const detail = errorData?.detail ?? errorData?.message ?? errorData?.error;
  if (!detail) return fallback;

  if (typeof detail === 'string') return detail;

  if (Array.isArray(detail)) {
    const parts = detail
      .map((item) => {
        if (!item) return '';
        if (typeof item === 'string') return item;
        if (typeof item?.msg === 'string') return item.msg;
        try {
          return JSON.stringify(item);
        } catch {
          return String(item);
        }
      })
      .filter(Boolean);
    return parts.length ? parts.join('; ') : fallback;
  }

  if (typeof detail === 'object') {
    try {
      return JSON.stringify(detail);
    } catch {
      return fallback;
    }
  }

  return String(detail);
};

export const fetcher = async (url: string) => {
  // Check if running client-side (browser) or server-side (Next.js)
  const isClient = typeof window !== 'undefined';
  
  if (isClient) {
    // CLIENT-SIDE: Route through Next.js API proxy
    // Example: /knowledge-bases → /api/knowledge-bases → proxy → backend
    const response = await fetch(`/api${url}`, {
      headers: {
        'Content-Type': 'application/json',
      },
    });
    
    if (!response.ok) {
      const errorData = await response
        .json()
        .catch(() => ({ message: response.statusText }));
      const message = formatApiErrorMessage(errorData, response.statusText || 'API request failed');
      const error = new Error(message);
      // @ts-expect-error - Adding status property to Error
      error.status = response.status;
      throw error;
    }
    
    return response.json();
  } else {
    // SERVER-SIDE: Call backend directly using Docker DNS
    const isRagFlowAPI = url.startsWith('/api/v1/');
    const baseUrl = isRagFlowAPI ? RAGFLOW_API_URL : API_BASE_URL;
    
    const headers: HeadersInit = {
      'Content-Type': 'application/json',
    };
    
    // Add RAGFlow API authentication if available
    if (isRagFlowAPI && RAGFLOW_API_KEY && RAGFLOW_API_KEY !== 'your-api-key-here') {
      headers['Authorization'] = `Bearer ${RAGFLOW_API_KEY}`;
    }
    
    const response = await fetch(`${baseUrl}${url}`, { headers });
    
    if (!response.ok) {
      const errorData = await response
        .json()
        .catch(() => ({ message: response.statusText }));
      const message = formatApiErrorMessage(errorData, response.statusText || 'API request failed');
      const error = new Error(message);
      // @ts-expect-error - Adding status property to Error
      error.status = response.status;
      throw error;
    }
    
    return response.json();
  }
};

/**
 * POST helper with JSON body
 */
export const postJSON = async (url: string, data: any) => {
  const isClient = typeof window !== 'undefined';
  const targetUrl = isClient ? `/api${url}` : `${API_BASE_URL}${url}`;
  const response = await fetch(targetUrl, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(data),
  });
  
  if (!response.ok) {
    const error = new Error('API POST request failed');
    // @ts-expect-error - Adding status property to Error
    error.status = response.status;
    throw error;
  }
  
  return response.json();
};

/**
 * POST helper with FormData (for file uploads)
 */
export const postFormData = async (url: string, formData: FormData) => {
  const isClient = typeof window !== 'undefined';
  const targetUrl = isClient ? `/api${url}` : `${API_BASE_URL}${url}`;
  const response = await fetch(targetUrl, {
    method: 'POST',
    body: formData,
  });
  
  if (!response.ok) {
    const error = new Error('API FormData POST request failed');
    // @ts-expect-error - Adding status property to Error
    error.status = response.status;
    throw error;
  }
  
  return response.json();
};

/**
 * DELETE helper
 */
export const deleteRequest = async (url: string) => {
  const isClient = typeof window !== 'undefined';
  const targetUrl = isClient ? `/api${url}` : `${API_BASE_URL}${url}`;
  const response = await fetch(targetUrl, {
    method: 'DELETE',
  });
  
  if (!response.ok) {
    const error = new Error('API DELETE request failed');
    // @ts-expect-error - Adding status property to Error
    error.status = response.status;
    throw error;
  }
  
  return response.json();
};
