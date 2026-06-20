import { expect, test } from '@playwright/test';

test.describe('API-adjacent smoke', () => {
  const postWithFallback = async (
    request: import('@playwright/test').APIRequestContext,
    baseURL: string | undefined,
    primaryPath: string,
    fallbackPath: string,
    body: unknown
  ) => {
    const primary = await request.post(`${baseURL}${primaryPath}`, { data: body });
    if (primary.status() !== 404) {
      return primary;
    }

    return request.post(`${baseURL}${fallbackPath}`, { data: body });
  };

  const getWithFallback = async (
    request: import('@playwright/test').APIRequestContext,
    baseURL: string | undefined,
    primaryPath: string,
    fallbackPath: string
  ) => {
    const primary = await request.get(`${baseURL}${primaryPath}`);
    if (primary.status() !== 404) {
      return primary;
    }

    return request.get(`${baseURL}${fallbackPath}`);
  };

  test('health endpoint is available', async ({ request, baseURL }) => {
    const res = await request.get(`${baseURL}/health`);
    expect(res.ok()).toBeTruthy();

    const payload = await res.json();
    expect(payload.status).toBe('ok');
  });

  test('ShipFree intake shell returns run id and status is retrievable', async ({ request, baseURL }) => {
    const transcript = {
      story_id: 'story_e2e_playwright_002',
      project_id: 'project_shipfree_demo',
      language: 'en',
      source: {
        type: 'uploaded_media',
        media_id: 'media_pw_002',
        filename: 'shipfree-intake-smoke.mp4',
      },
      segments: [
        {
          start_ms: 0,
          end_ms: 1800,
          text: 'Playwright intake smoke test segment one.',
        },
        {
          start_ms: 1800,
          end_ms: 3600,
          text: 'Playwright intake smoke test segment two.',
        },
      ],
    };

    const intakeBody = {
      story_id: 'story_e2e_playwright_002',
      project_id: 'project_shipfree_demo',
      manifest_version: '0.1.0',
      compression_enabled: true,
      transcript,
    };

    const intakeRes = await postWithFallback(
      request,
      baseURL,
      '/api/intake/story',
      '/v1/intake/story',
      intakeBody
    );

    expect(intakeRes.ok()).toBeTruthy();
    const intakePayload = await intakeRes.json();
    expect(intakePayload.run_id).toBeTruthy();
    expect(intakePayload.status).toBe('queued');
    expect(intakePayload.status_url).toContain('/v1/runs/');

    const runId = intakePayload.run_id as string;
    const statusRes = await getWithFallback(
      request,
      baseURL,
      `/api/runs/${runId}?simulate_elapsed_seconds=5`,
      `/v1/runs/${runId}?simulate_elapsed_seconds=5`
    );
    expect(statusRes.ok()).toBeTruthy();

    const statusPayload = await statusRes.json();
    expect(statusPayload.run_id).toBe(runId);
    expect(statusPayload.status).toBe('completed');
    expect(statusPayload.compression_enabled).toBeTruthy();
    expect(statusPayload.compression_quality_guard_pass).toBeTruthy();
  });

  test('production endpoint returns ready metadata and checksum is stable', async ({ request, baseURL }) => {
    const body = {
      manifest: {
        manifest_version: '0.1.0',
        story_id: 'story_e2e_playwright_001',
        project_id: 'project_shipfree_demo',
        title: 'Playwright Talking Head Smoke',
        source_media: [
          {
            media_id: 'media_youtube_pw_001',
            media_type: 'youtube',
            uri: 'https://youtube.com/watch?v=example',
          },
        ],
        transcription: {
          default_format: 'ragflow',
          captions_required: true,
        },
        pipeline: {
          orchestrator: 'archon',
          knowledge_backend: 'ragflow',
          compression_stage: 'headroom_optional',
        },
      },
    };

    const resA = await request.post(`${baseURL}/v1/production/talking-head`, {
      data: body,
    });

    const resB = await request.post(`${baseURL}/v1/production/talking-head`, {
      data: body,
    });

    expect(resA.ok()).toBeTruthy();
    expect(resB.ok()).toBeTruthy();

    const payloadA = await resA.json();
    const payloadB = await resB.json();

    expect(payloadA.status).toBe('ready');
    expect(payloadA.format).toBe('mp4');
    expect(payloadA.artifact_id).toBeTruthy();
    expect(payloadA.checksum).toBeTruthy();

    expect(payloadB.status).toBe('ready');
    expect(payloadB.format).toBe('mp4');
    expect(payloadB.artifact_id).toBe(payloadA.artifact_id);
    expect(payloadB.checksum).toBe(payloadA.checksum);
  });
});
