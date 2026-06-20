import { NextResponse } from 'next/server'

import { env } from '@/config/env'

export const dynamic = 'force-dynamic'

const trimTrailingSlash = (value: string) => value.replace(/\/$/, '')

export async function POST(request: Request) {
  try {
    const payload = await request.json()
    const upstreamResponse = await fetch(`${trimTrailingSlash(env.SERVICES_API_URL)}/v1/intake/story`, {
      method: 'POST',
      headers: {
        'content-type': 'application/json',
      },
      body: JSON.stringify(payload),
    })

    const responseBody = await upstreamResponse.json().catch(async () => ({
      detail: await upstreamResponse.text(),
    }))

    if (!upstreamResponse.ok) {
      return NextResponse.json(responseBody, { status: upstreamResponse.status })
    }

    const runId = responseBody?.run_id
    return NextResponse.json({
      ...responseBody,
      status_url: runId ? `/api/runs/${runId}` : responseBody?.status_url,
    })
  } catch (error) {
    return NextResponse.json(
      {
        error: error instanceof Error ? error.message : 'Failed to trigger story intake',
      },
      { status: 500 }
    )
  }
}