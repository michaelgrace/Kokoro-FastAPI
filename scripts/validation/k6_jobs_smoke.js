import { check, sleep } from 'k6';
import http from 'k6/http';

export const options = {
  vus: 2,
  iterations: 6,
  thresholds: {
    http_req_failed: ['rate<0.05'],
    http_req_duration: ['p(95)<800'],
  },
};

const BASE_URL = __ENV.BASE_URL || 'http://host.docker.internal:18011';
const expectedStatuses = http.expectedStatuses(200, 404);

export default function () {
  const payload = JSON.stringify({
    url: 'https://www.youtube.com/watch?v=dQw4w9WgXcQ',
    job_type: 'video',
  });

  const createRes = http.post(`${BASE_URL}/jobs/`, payload, {
    headers: { 'Content-Type': 'application/json' },
    responseCallback: expectedStatuses,
  });

  check(createRes, {
    'create status 200': (r) => r.status === 200,
    'create has id': (r) => {
      try {
        return !!r.json('id');
      } catch (e) {
        return false;
      }
    },
  });

  let jobId = null;
  try {
    jobId = createRes.json('id');
  } catch (e) {
    jobId = null;
  }

  if (jobId) {
    const statusRes = http.get(`${BASE_URL}/jobs/${jobId}`, {
      responseCallback: expectedStatuses,
    });
    check(statusRes, {
      'status code 200': (r) => r.status === 200,
      'status queued': (r) => {
        try {
          return r.json('status') === 'queued';
        } catch (e) {
          return false;
        }
      },
    });
  }

  const missingRes = http.get(`${BASE_URL}/jobs/job_missing`, {
    responseCallback: expectedStatuses,
  });
  check(missingRes, {
    'missing code 404': (r) => r.status === 404,
  });

  sleep(0.2);
}
