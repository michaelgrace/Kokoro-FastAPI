import { NextResponse } from 'next/server'

import { env } from '@/config/env'

export const dynamic = 'force-dynamic'

const trimTrailingSlash = (value: string) => value.replace(/\/$/, '')

export async function GET(
  request: Request,
  { params }: { params: Promise<{ runId: string }> }
) {
  try {
    const { runId } = await params
    const url = new URL(request.url)
    const query = url.searchParams.toString()
    const upstreamUrl = `${trimTrailingSlash(env.SERVICES_API_URL)}/v1/runs/${runId}${query ? `?${query}` : ''}`
    const upstreamResponse = await fetch(upstreamUrl, { method: 'GET' })

    const responseBody = await upstreamResponse.json().catch(async () => ({
      detail: await upstreamResponse.text(),
    }))

    return NextResponse.json(responseBody, { status: upstreamResponse.status })
  } catch (error) {
    return NextResponse.json(
      {
        error: error instanceof Error ? error.message : 'Failed to fetch run status',
      },
      { status: 500 }
    )
  }
}