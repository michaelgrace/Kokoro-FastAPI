#!/usr/bin/env python3
"""Run quick api-yt-dlp tests: enqueue channel + video jobs, poll until complete,
and save outputs into the repo root so they can be inspected.

This script uses only Python stdlib and is intended to run inside a disposable
container. It writes files to /work (host-mounted monorepo root).
"""
import json
import urllib.request
import time
import sys

api = 'http://host.docker.internal:58000'

def post_job(payload):
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(api + '/jobs/', data=data, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.load(resp)

def get_job(jobid):
    with urllib.request.urlopen(api + f'/jobs/{jobid}', timeout=60) as resp:
        return json.load(resp)

def get_videos(page=1, page_size=100):
    with urllib.request.urlopen(api + f'/videos?page={page}&page_size={page_size}', timeout=60) as resp:
        return json.load(resp)

def save(obj, path):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)

def main():
    channel_payload = {
        "url": "https://www.youtube.com/@QuantumLabsChannel",
        "job_type": "channel",
        "max_items": 10,
        "enrichment_enabled": True,
    }
    try:
        ch = post_job(channel_payload)
        save(ch, '/work/channel_job.json')
        ch_id = ch.get('id')
        print('CHANNEL_JOB_ID=' + str(ch_id), file=sys.stderr)
    except Exception as e:
        print('CHANNEL POST ERROR', e, file=sys.stderr)
        sys.exit(1)

    video_payload = {
        "url": "https://www.youtube.com/watch?v=lmzs5onJWls",
        "job_type": "video",
        "enrichment_enabled": True,
    }
    try:
        vid = post_job(video_payload)
        save(vid, '/work/video_job.json')
        vid_id = vid.get('id')
        print('VIDEO_JOB_ID=' + str(vid_id), file=sys.stderr)
    except Exception as e:
        print('VIDEO POST ERROR', e, file=sys.stderr)
        sys.exit(1)

    def wait_job(jobid, fname):
        while True:
            job = get_job(jobid)
            save(job, fname)
            status = job.get('status')
            print(f'JOB {jobid} STATUS: {status}', file=sys.stderr)
            if status in ('success', 'error', 'partial', 'canceled'):
                return job
            time.sleep(5)

    wait_job(ch_id, '/work/channel_job_result.json')
    wait_job(vid_id, '/work/video_job_result.json')

    videos = get_videos(1, 100)
    save(videos, '/work/videos_page1.json')

    items = videos.get('items') or []
    for it in items:
        if it.get('video_id') == 'lmzs5onJWls':
            save(it, '/work/video_lmzs5onJWls.json')
            print('SAVED SAMPLE VIDEO ITEM', file=sys.stderr)
            break
    print('DONE', file=sys.stderr)

if __name__ == '__main__':
    main()
