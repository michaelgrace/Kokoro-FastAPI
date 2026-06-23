/**
 * Next.js API Proxy Route
 *
 * Proxies all /api/* requests to the backend FastAPI server.
 * This solves CORS issues by making requests server-side.
 *
 * Example:
 *   Frontend: fetch('/api/prompts/refine')
 *   -> Next.js: http://localhost:58000/api/prompts/refine
 */

import { createServerClient } from '@supabase/ssr';
import { NextRequest, NextResponse } from 'next/server';

import { isAdminEmail } from '@/lib/auth/admin';

type ProxyAuthMode = 'off' | 'auth' | 'admin';

// Multi-backend routing: route based on path prefix
function getBackendUrl(path: string): string {
  // Producer routes: /api/producer/* -> http://api-producer:8000
  if (path.startsWith('producer/')) {
    return 'http://api-producer:8000';
  }

  // Curator routes: /api/curator/* -> http://api-curator:8000
  if (path.startsWith('curator/')) {
    return 'http://api-curator:8000';
  }

  // Default: all other routes -> http://api-composer:8000
  return 'http://api-composer:8000';
}

const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

function getProxyAuthMode(): ProxyAuthMode {
  const raw = (process.env.API_PROXY_AUTH_MODE || '').trim().toLowerCase();
  if (raw === 'auth') return 'auth';
  if (raw === 'admin') return 'admin';
  return 'off';
}

function isPublicProxyPath(normalizedPath: string): boolean {
  // These routes are served by Next.js itself and are safe to expose.
  // Note: this file only handles the catch-all /api/* proxy route.
  return normalizedPath === 'system/auth-config';
}

export async function GET(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> }
) {
  const params = await context.params;
  return proxyRequest(request, params.path, 'GET');
}

export async function POST(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> }
) {
  const params = await context.params;
  return proxyRequest(request, params.path, 'POST');
}

export async function PUT(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> }
) {
  const params = await context.params;
  return proxyRequest(request, params.path, 'PUT');
}

export async function DELETE(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> }
) {
  const params = await context.params;
  return proxyRequest(request, params.path, 'DELETE');
}

export async function PATCH(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> }
) {
  const params = await context.params;
  return proxyRequest(request, params.path, 'PATCH');
}

export async function proxyRequest(
  request: NextRequest,
  pathSegments: string[],
  method: string
) {
  try {
    // Reconstruct the full path
    const path = pathSegments.join('/');

    // Next.js normalizes away trailing slashes and may redirect `/api/foo/` -> `/api/foo`.
    // FastAPI has both `/knowledge-bases` (GET) and `/knowledge-bases/` (POST+GET).
    // When Next normalizes to `/knowledge-bases`, POST becomes 405. Fix by targeting the
    // trailing-slash create endpoint explicitly.
    const normalizedPath = method === 'POST' && path === 'knowledge-bases'
      ? 'knowledge-bases/'
      : path;

    const adminAllowlistConfigured = Boolean(process.env.ADMIN_EMAILS?.trim());
    const supabaseConfigured = Boolean(
      process.env.NEXT_PUBLIC_SUPABASE_URL && process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY
    );

    const authMode = getProxyAuthMode();
    const publicPath = isPublicProxyPath(normalizedPath);
    const authRequired = authMode !== 'off';
    const adminRequired = authMode === 'admin';

    let authenticatedUserId: string | null = null;
    let authenticatedUserEmail: string | null = null;
    let authenticatedAccessToken: string | null = null;

    // Track cookies that need to be set on the response (for session refresh)
    let cookiesToSet: Array<{ name: string; value: string; options?: any }> = [];

    if ((authRequired || adminRequired) && !publicPath) {
      if (!supabaseConfigured) {
        return NextResponse.json(
          {
            error:
              'Supabase auth is not configured. Set NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_ANON_KEY in ui-interface.env.',
          },
          { status: 503 }
        );
      }

      if (adminRequired && !adminAllowlistConfigured) {
        return NextResponse.json(
          { error: 'Admin allowlist is not configured. Set ADMIN_EMAILS in ui-interface.env.' },
          { status: 503 }
        );
      }

      const supabase = createServerClient(
        process.env.NEXT_PUBLIC_SUPABASE_URL!,
        process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!,
        {
          cookies: {
            getAll() {
              return request.cookies.getAll();
            },
            // Capture cookies that Supabase wants to set (e.g., refreshed tokens)
            setAll(cookies) {
              cookiesToSet = cookies;
            },
          },
        }
      );

      // Get session first (reads from cookies, gives us the access token)
      const {
        data: { session: initialSession },
      } = await supabase.auth.getSession();

      // Validate the user (may trigger token refresh)
      const {
        data: { user },
        error: userError,
      } = await supabase.auth.getUser();

      const userErrorMessage = userError?.message || '';
      const shouldFallbackToSessionUser =
        !user &&
        initialSession?.user &&
        (userErrorMessage.includes('fetch failed') ||
          userErrorMessage.includes('EAI_AGAIN') ||
          userErrorMessage.includes('getaddrinfo'));

      const resolvedUser = user || (shouldFallbackToSessionUser ? initialSession?.user : null);

      if (!resolvedUser) {
        console.error('[Proxy] Auth failed - no user. Error:', userError?.message || 'none');
        console.log('[Proxy] Cookies present:', request.cookies.getAll().map(c => c.name).join(', '));
        // Even on auth failure, set any cookies Supabase provided (may help with session recovery)
        const errorResponse = NextResponse.json({ error: 'Authentication required' }, { status: 401 });
        cookiesToSet.forEach(({ name, value, options }) => {
          errorResponse.cookies.set(name, value, options);
        });
        return errorResponse;
      }

      authenticatedUserId = resolvedUser.id;
      authenticatedUserEmail = resolvedUser.email ?? null;

      // Use the initial session's access token (before any refresh)
      // If getUser() triggered a refresh, the new tokens are in cookiesToSet
      // but we can still use the original token for this request
      authenticatedAccessToken = initialSession?.access_token ?? null;

      if (adminRequired && !isAdminEmail(authenticatedUserEmail)) {
        return NextResponse.json(
          { error: 'Admin privileges required' },
          { status: 403 }
        );
      }
    } else if (!publicPath && supabaseConfigured) {
      // Auth not enforced, but pass through any existing Supabase session token
      // so backends that require JWTs (e.g., Curator/Producer) can still work.
      const supabase = createServerClient(
        process.env.NEXT_PUBLIC_SUPABASE_URL!,
        process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!,
        {
          cookies: {
            getAll() {
              return request.cookies.getAll();
            },
            setAll(cookies) {
              cookiesToSet = cookies;
            },
          },
        }
      );

      const {
        data: { session: passthroughSession },
      } = await supabase.auth.getSession();

      authenticatedAccessToken = passthroughSession?.access_token ?? null;
    }

    // Get backend URL based on path prefix (multi-backend routing)
    const backendUrl = getBackendUrl(normalizedPath);

    // Strip the routing prefix for producer/curator backends
    let backendPath = normalizedPath;
    if (normalizedPath.startsWith('producer/')) {
      backendPath = normalizedPath.slice('producer/'.length);
    } else if (normalizedPath.startsWith('curator/')) {
      backendPath = normalizedPath.slice('curator/'.length);
    } else {
      // Composer has mixed routing: some endpoints live under /api/*
      // (content + kb + system), while others are top-level.
      const needsApiPrefix =
        !backendPath.startsWith('api/') &&
        (backendPath === 'content' ||
          backendPath.startsWith('content/') ||
          backendPath === 'kb' ||
          backendPath.startsWith('kb/') ||
          backendPath === 'system' ||
          backendPath.startsWith('system/') ||
          backendPath === 'prompts' ||
          backendPath.startsWith('prompts/'));

      if (needsApiPrefix) {
        backendPath = `api/${backendPath}`;
      }
    }

    const url = `${backendUrl}/${backendPath}`;

    // Get query parameters
    const searchParams = request.nextUrl.searchParams.toString();
    const fullUrl = searchParams ? `${url}?${searchParams}` : url;

    console.log(`[Proxy] ${method} ${fullUrl} (backend: ${backendUrl})`);

    // Prepare headers (exclude host, connection, etc.)
    const headers: Record<string, string> = {};
    request.headers.forEach((value, key) => {
      const lowerKey = key.toLowerCase();
      if (
        lowerKey !== 'host' &&
        lowerKey !== 'connection' &&
        lowerKey !== 'content-length' &&
        // Some clients set Expect: 100-continue on large uploads.
        // Undici/Next fetch doesn't support forwarding it and will throw.
        lowerKey !== 'expect'
      ) {
        headers[key] = value;
      }
    });

    // When auth is enabled, pass through a stable identity hint for backends.
    // Backends must still verify authorization server-side; this header is additive.
    if (authMode !== 'off' && !publicPath) {
      headers['x-proxy-auth-mode'] = authMode;
      if (authenticatedUserId) headers['x-user-id'] = authenticatedUserId;
      if (authenticatedUserEmail) headers['x-user-email'] = authenticatedUserEmail;

      // If the client did not provide Authorization, forward the Supabase access token.
      // Do NOT overwrite an existing Authorization header.
      const hasAuthorization = Object.keys(headers).some(
        (key) => key.toLowerCase() === 'authorization'
      );
      if (!hasAuthorization && authenticatedAccessToken) {
        headers['authorization'] = `Bearer ${authenticatedAccessToken}`;
      }

      // Debug: log auth state
      console.log(`[Proxy] Auth state: userId=${authenticatedUserId ? 'set' : 'null'}, email=${authenticatedUserEmail || 'null'}, token=${authenticatedAccessToken ? 'set(' + authenticatedAccessToken.length + ' chars)' : 'null'}`);
    }

    // Prepare request body
    // IMPORTANT: For multipart uploads, avoid buffering the entire request in memory.
    // Stream the body through to the backend.
    let body: any = null;
    let isMultipartUpload = false;
    if (method !== 'GET' && method !== 'HEAD') {
      const contentType = request.headers.get('content-type');
      if (contentType?.includes('application/json')) {
        // Avoid JSON.parse on empty bodies (some callers send Content-Type with no payload)
        const raw = await request.text();
        body = raw ? raw : null;
      } else if (contentType?.includes('multipart/form-data')) {
        // Preserve the original multipart boundary by forwarding the raw stream.
        // Also avoids buffering large file uploads in memory.
        body = request.body;
        isMultipartUpload = true;
      } else {
        const raw = await request.text();
        body = raw ? raw : null;
      }
    }

    // Make the proxied request
    const doFetch = async () =>
      fetch(
        fullUrl,
        {
          method,
          headers,
          body: body as any,
          cache: 'no-store',
          // Node.js fetch requires duplex for streaming request bodies.
          ...(isMultipartUpload ? ({ duplex: 'half' } as any) : {}),
        } as any
      );

    let response: Response;
    try {
      response = await doFetch();
    } catch (error: any) {
      const causeCode = error?.cause?.code;
      // Undici can throw transient socket-closed errors under load.
      // A single retry dramatically reduces user-visible polling loops.
      if (causeCode === 'UND_ERR_SOCKET') {
        await sleep(150);
        response = await doFetch();
      } else {
        throw error;
      }
    }

    // 204/205: no body
    if (response.status === 204 || response.status === 205) {
      const emptyResponse = new NextResponse(null, { status: response.status });
      // Set any refreshed session cookies
      cookiesToSet.forEach(({ name, value, options }) => {
        emptyResponse.cookies.set(name, value, options);
      });
      return emptyResponse;
    }

    // Get response data (tolerate empty body even when content-type says json)
    const contentType = response.headers.get('content-type') || '';

    // JSON: parse (but tolerate empty body)
    if (contentType.includes('application/json')) {
      const rawBody = await response.text();
      const data = rawBody.trim() ? JSON.parse(rawBody) : null;
      const jsonResponse = NextResponse.json(data, {
        status: response.status,
        headers: {
          'Content-Type': contentType || 'application/json',
        },
      });
      // Set any refreshed session cookies
      cookiesToSet.forEach(({ name, value, options }) => {
        jsonResponse.cookies.set(name, value, options);
      });
      return jsonResponse;
    }

    // Non-JSON: preserve bytes (PDF/DOCX/etc) and forward key headers.
    const buf = await response.arrayBuffer();
    const headersOut: Record<string, string> = {
      'content-type': contentType || 'application/octet-stream',
    };

    const contentDisposition = response.headers.get('content-disposition');
    if (contentDisposition) headersOut['content-disposition'] = contentDisposition;

    const contentLength = response.headers.get('content-length');
    if (contentLength) headersOut['content-length'] = contentLength;

    const contentRange = response.headers.get('content-range');
    if (contentRange) headersOut['content-range'] = contentRange;

    const acceptRanges = response.headers.get('accept-ranges');
    if (acceptRanges) headersOut['accept-ranges'] = acceptRanges;

    const binaryResponse = new NextResponse(buf, {
      status: response.status,
      headers: headersOut,
    });
    // Set any refreshed session cookies
    cookiesToSet.forEach(({ name, value, options }) => {
      binaryResponse.cookies.set(name, value, options);
    });
    return binaryResponse;

  } catch (error: any) {
    console.error('[Proxy] Error:', error);
    return NextResponse.json(
      { error: error.message || 'Proxy request failed' },
      { status: 500 }
    );
  }
}
