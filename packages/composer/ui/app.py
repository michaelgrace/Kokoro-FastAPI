from flask import Flask, render_template_string, request, url_for, jsonify
import os
import requests

API_BASE = os.environ.get("API_BASE", "http://localhost:58000")
# Serve static files from ui/static directory
STATIC_ABS = os.path.abspath(os.path.join(os.path.dirname(__file__), "static"))
app = Flask(__name__, static_folder=STATIC_ABS, static_url_path="/static")
# Simple startup debug log to ensure static path is correct inside the container
print(f"[ui] Static directory resolved to: {STATIC_ABS} (exists={os.path.isdir(STATIC_ABS)})")

INDEX_TMPL = """
<!doctype html>
<html lang=\"en\">
<head>
  <meta charset=\"utf-8\">
  <title>Subtitle Ingestion UI</title>
  <link rel=\"stylesheet\" href=\"{{ url_for('static', filename='css/modern.css') }}\">
</head>
<body>
<div class="container">
  <header class="header">
    <div>
      <h1>Subtitle Ingestion</h1>
      <p class=\"subtitle\">Monitor subtitle availability, transcription jobs, and ingestion health in real time.</p>
    </div>
    <span class=\"tag\">Live Queue</span>
  </header>

  <div class=\"panels-grid\">
    <div class=\"panel\">
      <h2 class=\"panel-title\">Create Ingest Job</h2>
      <form id=\"job-form\" class=\"form-grid\">
            <div><strong>Status:</strong> <span id="job-status">QUEUED</span></div>
          <label for=\"job-url\">Video or playlist URL</label>
          <input id="job-url" name="url" type="text" placeholder="https://www.youtube.com/watch?v=..." required>
        </div>
        <div class=\"form-group\">
          <label for=\"job-type\">Ingest type</label>
          <select id="job-type" name="job_type">
              <option value="video">Video</option>
              <option value="playlist">Playlist</option>
              <option value="channel">Channel</option>
          </select>
        </div>
        <div class=\"form-group\">
          <label for=\"job-max\">Max items (optional)</label>
          <input id="job-max" name="max_items" type="number" min="1" placeholder="No limit">
        </div>
        <div class=\"form-group\">
          <label><input name="enrichment_enabled" type="checkbox" checked> Enrichment enabled</label>
          <span class=\"muted\">Applies sentence and paragraph cleanup to transcripts.</span>
        </div>
          <button type="submit" class=\"btn\">Create Job</button>
      </form>
    </div>
    <div class=\"panel\">
      <h2 class=\"panel-title\">Job Activity</h2>
      <div id=\"job-tracker\" class=\"job-card hidden\">
        <div><strong>Status:</strong> <span id=\"job-status\">queued</span></div>
        <span id=\"job-meta\" class=\"muted\"></span>
      </div>
      <p id=\"job-empty\" class=\"muted\">Kick off an ingest or transcription job to see live updates.</p>
    </div>
  </div>

  <div class=\"panel\">
    <h2 class=\"panel-title\">Recent Videos</h2>
    <table id=\"videos\" class=\"data-table\">
      <thead>
        <tr><th>Video / Source</th><th>Transcript</th><th>Status</th><th>Actions</th></tr>
      </thead>
      <tbody id=\"videos-body\"></tbody>
    </table>
  </div>

  <div class=\"footer\"><strong>yt-dlp ingestion</strong> · Built for rapid subtitle triage.</div>
</div>
<script>
async function createJob(evt){
  evt.preventDefault();
  const form = document.getElementById('job-form');
  const fd = new FormData(form);
  const payload = {
    url: fd.get('url'),
    job_type: fd.get('job_type'),
    enrichment_enabled: fd.get('enrichment_enabled') === 'on'
  };
  const maxItems = fd.get('max_items');
  if(maxItems) payload.max_items = parseInt(maxItems,10);
  let r = await fetch('/jobs-proxy', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(payload)});
  if(!r.ok){
    alert('Job creation failed');
    return;
  }
  const job = await r.json();
  showJob(job.id);
}

async function showJob(jobId){
  const box = document.getElementById('job-tracker');
  const emptyState = document.getElementById('job-empty');
  box.classList.remove('hidden');
  if(emptyState){ emptyState.classList.add('hidden'); }
  box.dataset.jobId = jobId;
  document.getElementById('job-status').innerText='QUEUED';
  document.getElementById('job-meta').innerText=`Job ${jobId}`;
  pollJob(jobId);
}

async function pollJob(jobId){
  let done=false; let attempts=0; const max=600; // ~10 min at 1s
  const start = Date.now();
  while(!done && attempts<max){
    attempts++;
    try{
      const r = await fetch(`/jobs-proxy/${jobId}`);
      if(r.ok){
        const j = await r.json();
        const elapsed = ((Date.now()-start)/1000).toFixed(1);
        document.getElementById('job-status').innerText = j.status.toUpperCase();
  document.getElementById('job-meta').innerText = `Job ${j.id} | processed ${j.items_processed}/${j.items_discovered||'?'} | skipped ${j.items_skipped} | elapsed ${elapsed}s`;
        if(['success','error'].includes(j.status)){
          done=true;
          // reload videos list once on completion
          loadVideos();
        }
      }
    }catch(e){}
    if(!done) await new Promise(r=>setTimeout(r,1000));
  }
}

document.getElementById('job-form').addEventListener('submit', createJob);
const POLL_INTERVAL = 4000;
let polling = null;
const activeVideoJobs = {}; // video_id -> job_id currently being polled

async function fetchJSON(url){
  const r = await fetch(url);
  if(!r.ok) throw new Error('Request failed '+r.status);
  return r.json();
}

async function loadVideos(){
  const data = await fetchJSON('/videos-proxy');
  const rows = await Promise.all(data.items.map(renderRow));
  document.getElementById('videos-body').innerHTML = rows.join('');
}

async function fetchLatestJob(video){
  // naive approach: we have no direct mapping; could extend API to query latest transcribe job per video.
  // For now, we display unknown unless transcript file exists.
  if(video.srt_path){
    return { status: 'success' };
  }
  return { status: video.manual_sub_available || video.auto_sub_available ? 'success' : 'idle' };
}

function badge(status){
  const cls = {
     queued:'b-queued', running:'b-running', success:'b-success', error:'b-error', idle:'b-queued', canceled:'b-canceled'
  }[status] || 'b-queued';
  const label = (status || 'unknown').toString().toUpperCase();
  return `<span class="badge ${cls}">${label}</span>`;
}

async function renderRow(v){
  const job = await fetchLatestJob(v);
  const yt = `<span class="video-title"><a href="https://www.youtube.com/watch?v=${v.video_id}" target="_blank">${v.title||v.video_id}</a></span>`;
  const transcriptCell = v.srt_path
    ? `<a class="btn btn-small btn-ghost" href="/transcript-proxy?video_id=${v.video_id}" target="_blank">Download</a>`
    : '<span class="muted">Waiting</span>';
  const canGenerate = !v.srt_path;
  const actionBtn = canGenerate
    ? `<button class="btn btn-small" id="btn-${v.video_id}" onclick="generateTranscript('${v.video_id}')">Generate</button>`
    : '<span class="muted">Ready</span>';
  return `<tr data-vid="${v.video_id}"><td>${yt}<span class="elapsed" id="elapsed-${v.video_id}"></span></td><td>${transcriptCell}</td><td id="status-${v.video_id}">${badge(job.status)}</td><td class="actions-cell"><div class="actions">${actionBtn}</div></td></tr>`;
}

async function generateTranscript(videoId){
  const btn = document.getElementById('btn-'+videoId);
  if(btn){ btn.disabled = true; btn.innerText='Queued...'; }
  try {
    const r = await fetch(`/videos-proxy/transcribe?video_id=${videoId}`, {method:'POST'});
    if(!r.ok){
      const txt = await r.text();
      alert('Failed to enqueue transcribe: '+txt);
      if(btn){ btn.disabled=false; btn.innerText='Generate'; }
      return;
    }
    const data = await r.json();
    if(!data.id){
      if(btn){ btn.disabled=false; btn.innerText='Generate'; }
      alert('Transcribe response missing job id');
      return;
    }
    activeVideoJobs[videoId] = data.id;
    updateVideoStatus(videoId, 'queued');
    pollVideoJob(videoId, data.id);
  } catch(e){
    alert('Error: '+e);
    if(btn){ btn.disabled=false; btn.innerText='Generate'; }
  }
}

function pollUntilTranscript(videoId){
  let attempts = 0;
  const maxAttempts = 60; // ~4 min
  const interval = setInterval(async ()=>{
    attempts++;
    try {
      const data = await fetchJSON('/videos-proxy');
      const video = data.items.find(v=>v.video_id===videoId);
      if(video && video.srt_path){
        clearInterval(interval);
        await loadVideos();
      }
    } catch(e){}
    if(attempts>=maxAttempts) clearInterval(interval);
  }, 4000);
}

 async function conditionalPoll(){
   // Only poll when no active video-specific jobs are running to reduce redundant load
   if(Object.keys(activeVideoJobs).length === 0){
     await loadVideos();
   }
 }

 async function init(){
   await loadVideos();
   if(polling) clearInterval(polling);
   polling = setInterval(conditionalPoll, POLL_INTERVAL);
 }
 init();

function updateVideoStatus(videoId, status){
  const cell = document.getElementById('status-'+videoId);
  if(cell){ cell.innerHTML = badge(status); }
}

 async function pollVideoJob(videoId, jobId){
  let finished = false;
  const start = Date.now();
  const interval = setInterval(async ()=>{
    if(finished) { clearInterval(interval); return; }
    try {
      const r = await fetch(`/jobs-proxy/${jobId}`);
      if(r.ok){
        const j = await r.json();
        updateVideoStatus(videoId, j.status);
        const btn = document.getElementById('btn-'+videoId);
        if(j.status === 'running' && btn){
          btn.innerText='Running';
          btn.dataset.jobId = jobId;
          ensureCancelButton(videoId);
        }
        if(j.status === 'success' || j.status === 'error' || j.status === 'canceled'){
          finished = true;
          delete activeVideoJobs[videoId];
          if(btn){ delete btn.dataset.jobId; }
          const actions = document.querySelector(`tr[data-vid='${videoId}'] .actions`);
          if(actions){ const cancelBtn = actions.querySelector('.cancel-btn'); if(cancelBtn) cancelBtn.remove(); }
          if(j.status === 'success'){
            // Force reload videos to show transcript link
            await loadVideos();
          } else if(j.status === 'error') {
            if(btn){ btn.disabled=false; btn.innerText='Retry'; }
            console.warn('Transcribe error for', videoId, j.error_message);
            if(j.error_message){ alert('Transcribe failed: '+j.error_message); }
          } else if(j.status === 'canceled') {
            if(btn){ btn.disabled=false; btn.innerText='Generate'; }
          }
          clearInterval(interval);
        }
        // update elapsed
        const elapsedCell = document.getElementById(`elapsed-${videoId}`);
        if(elapsedCell){
          const secs = ((Date.now()-start)/1000).toFixed(1);
          elapsedCell.textContent = secs < 1 ? '' : `elapsed ${secs}s`;
        }
      }
    } catch(e){ /* ignore transient */ }
  }, 1500);
}

  async function cancelVideoJob(videoId){
    const btn = document.getElementById('btn-'+videoId);
    if(!btn || !btn.dataset.jobId) return;
    const jobId = btn.dataset.jobId;
    btn.disabled = true; btn.innerText = 'Canceling...';
    try {
      const r = await fetch(`/jobs-proxy/${jobId}/cancel`, {method:'POST'});
      if(r.ok){
        updateVideoStatus(videoId, 'canceled');
        const row = document.querySelector(`tr[data-vid='${videoId}']`);
        const actions = row ? row.querySelector('.actions') : null;
        if(actions){ const cancelBtn = actions.querySelector('.cancel-btn'); if(cancelBtn) cancelBtn.remove(); }
        btn.disabled=false; btn.innerText='Generate';
        delete btn.dataset.jobId;
      } else {
        btn.disabled=false; btn.innerText='Running';
      }
    } catch(e){ btn.disabled=false; btn.innerText='Running'; }
  }

  function ensureCancelButton(videoId){
    const row = document.querySelector(`tr[data-vid='${videoId}']`);
    if(!row) return;
    const actions = row.querySelector('.actions');
    if(!actions) return;
    if(actions.querySelector('.cancel-btn')) return;
    const cancelBtn = document.createElement('button');
    cancelBtn.className='btn btn-small btn-danger cancel-btn';
    cancelBtn.textContent='Cancel';
    cancelBtn.onclick = ()=>cancelVideoJob(videoId);
    actions.appendChild(cancelBtn);
  }
</script>
</body></html>
"""

@app.get("/")
def index():
  return render_template_string(INDEX_TMPL)

@app.post("/submit")
def submit():
    url = request.form.get('url')
    job_type = request.form.get('job_type')
    max_items = request.form.get('max_items') or None
    enrichment_enabled = 'enrichment_enabled' in request.form
    payload = {"url": url, "job_type": job_type, "enrichment_enabled": enrichment_enabled}
    if max_items:
        payload["max_items"] = int(max_items)
    r = requests.post(f"{API_BASE}/jobs/", json=payload, timeout=30)
    if r.status_code != 200:
        return f"Error: {r.text}", 400
    return f"Job Created: {r.json()['id']}<br><a href='/'>Back</a>"

@app.get('/videos-proxy')
def videos_proxy():
  r = requests.get(f"{API_BASE}/videos/", timeout=30)
  return r.json(), r.status_code


@app.get('/srt-proxy')
def srt_proxy(video_id: str):
  r = requests.get(f"{API_BASE}/videos/{video_id}/srt", timeout=30)
  return (r.content, r.status_code, {'Content-Type': 'text/plain'})

@app.post('/jobs-proxy')
def jobs_proxy_create():
  data = request.get_json(force=True)
  r = requests.post(f"{API_BASE}/jobs/", json=data, timeout=60)
  return (r.json(), r.status_code)

@app.get('/jobs-proxy/<job_id>')
def jobs_proxy_get(job_id: str):
  r = requests.get(f"{API_BASE}/jobs/{job_id}", timeout=30)
  return (r.json(), r.status_code)

@app.post('/jobs-proxy/<job_id>/cancel')
def jobs_proxy_cancel(job_id: str):
  r = requests.post(f"{API_BASE}/jobs/{job_id}/cancel", timeout=30)
  # Return JSON body if any, else empty object
  try:
    body = r.json() if r.content else {}
  except ValueError:
    body = {}
  return (body, r.status_code)

@app.get('/transcript-proxy')
def transcript_proxy():
  video_id = request.args.get('video_id')
  if not video_id:
    return {"error":"missing video_id"}, 400
  r = requests.get(f"{API_BASE}/videos/{video_id}/transcript", timeout=30)
  return (r.content, r.status_code, {'Content-Type': 'text/plain'})

@app.post('/videos-proxy/transcribe')
def videos_proxy_transcribe():
  video_id = request.args.get('video_id')
  if not video_id:
    return {"error":"missing video_id"}, 400
  r = requests.post(f"{API_BASE}/videos/{video_id}/transcribe", timeout=60)
  return (r.json() if r.content else {}, r.status_code)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=58100, debug=True)

# Debug utilities -----------------------------------------------------------
@app.get('/_static_test')
def static_test():
  css_path = os.path.join(STATIC_ABS, 'css', 'modern.css')
  return jsonify({
    'static_dir': STATIC_ABS,
    'exists': os.path.isdir(STATIC_ABS),
    'css_exists': os.path.isfile(css_path),
    'css_rel': '/static/css/modern.css'
  })
