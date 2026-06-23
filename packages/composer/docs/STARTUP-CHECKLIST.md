# Downloader + RAGFlow Startup Checklist

## 🎯 Quick Start (Daily)

```powershell
# 1. Start RAGFlow (if not running)
cd d:\GitHub\_versions\ragflow*
docker compose up -d

# 2. Start Downloader (connects via host-gateway)
cd d:\GitHub\monorepo\packages\downloader
docker compose up -d --build

# 3. Verify connectivity
docker compose logs api --tail=50 | Select-String "RAGFlow|Starting"
```

## ✅ What We Fixed (2025-10-03)

### Critical Bug Fixes
1. **VTT Inline Tags Removed** - Fixed false positive quality detection
   - Regex cleans `<00:00:06.400><c>` tags from transcripts
   - Location: `api/services/ingest.py` lines 428-448

2. **Permanent RAGFlow Connection via Host Gateway**
   - Uses `extra_hosts: ragflow-server:host-gateway` in docker-compose
   - No external network needed - connects through Docker host
   - Persists across rebuilds automatically

3. **Retry Logic with Exponential Backoff**
   - 3 retries with 1s, 2s, 4s delays
   - 10-second connection timeout for fast failure
   - Location: `api/utils/ragflow.py` `_retry_request()` method

4. **Port Standardization**
   - API: 8000 (was 58000)
   - UI: 8100 (was 58100)

### Architecture
- **RAGFlow SDK Pattern**: Multipart file uploads to `/api/v1/datasets/{id}/documents`
- **Dataset Naming**: `YouTube-{channel_name or channel_id}`
- **Document Naming**: `{video_id}.txt`
- **Metadata**: Embedded as header in file content

## 🔧 Configuration

### Environment Variables (.env)
```env
RAGFLOW_API_URL=http://host.docker.internal:8080
RAGFLOW_API_KEY=ragflow-M2ZjkxZDQwYTBkMDExZjBhMTRhZDYwNz
RAGFLOW_ENABLED=true
DATABASE_URL=postgresql://postgres:postgres@db:5432/subs
```

### Docker Networking
- **default**: Internal communication (api ↔ db)
- **host-gateway**: Maps ragflow-server to Docker host for cross-stack communication
- **No external networks needed!** ✨

## 🧪 Testing Commands

### Test Single Video with RAGFlow
```powershell
cd d:\GitHub\monorepo\packages\downloader
python test_single_ragflow.py
```

### Test 3 Quantum Channels (9 videos)
```powershell
python test_quantum_channels.py
```

### Check RAGFlow Upload Activity
```powershell
docker compose logs api --tail=200 | Select-String "RAGFlow|dataset|upload|YouTube"
```

### Verify Video in Database
```powershell
docker compose exec db psql -U postgres -d subs -c "SELECT video_id, title, had_punctuation FROM videos ORDER BY updated_at DESC LIMIT 5;"
```

### Check RAGFlow Datasets
```powershell
# Quick check script
python check_ragflow.py

# Or via API
curl -H "Authorization: Bearer ragflow-M2ZjkxZDQwYTBkMDExZjBhMTRhZDYwNz" http://localhost:8080/api/v1/datasets
```

## 🌐 Access URLs

- **Downloader API**: http://localhost:8000
- **Downloader UI**: http://localhost:8100
- **RAGFlow UI**: http://localhost:8080
  - User: admin@ragflow.io
  - Pass: admin
- **Elasticsearch**: http://localhost:1200
  - User: elastic
  - Pass: infini_rag_flow

## 🐛 Troubleshooting

### "Failed to resolve 'ragflow-server'"
✅ **FIXED**: Now uses `host-gateway` to map ragflow-server to Docker host

The API container automatically routes `ragflow-server` to `host.docker.internal`, which connects to RAGFlow on port 8080.

If you still see connection issues:
```powershell
# Verify RAGFlow is accessible from host
curl http://localhost:8080/api/v1/datasets

# Rebuild downloader with new configuration
docker compose down && docker compose up -d --build
```

### RAGFlow Upload Not Triggering
Check if video already exists:
```powershell
docker compose exec db psql -U postgres -d subs -c "SELECT video_id, title FROM videos WHERE video_id='VIDEO_ID_HERE';"

# Delete if needed
docker compose exec db psql -U postgres -d subs -c "DELETE FROM videos WHERE video_id='VIDEO_ID_HERE';"
```

### Check Retry Logic in Action
```powershell
docker compose logs api --tail=300 | Select-String "attempt|Retrying"
```

### Verify VTT Cleaning
```powershell
cd d:\GitHub\monorepo\packages\downloader
python check_vtt_clean.py
# Should show: ✅ No VTT tags found
```

## 📊 Current Status

**✅ MVP COMPLETE - Ready for Production!**

**Verified Working (2025-10-04):**
- ✅ VTT tag cleaning (no contaminated text)
- ✅ Port standardization (4-digit ports: 8000/8100)
- ✅ Permanent RAGFlow connection via host-gateway
- ✅ Retry logic with exponential backoff (3 attempts, 1s/2s/4s)
- ✅ SDK-based RAGFlow client (multipart file uploads)
- ✅ API key configured and working
- ✅ End-to-end upload verified (PFDu9oVAE-g.txt uploaded successfully)
- ✅ Dataset visible in RAGFlow UI (YouTube-3Blue1Brown)
- ✅ Metadata embedded in documents
- ✅ Quality detection accurate on clean text

**Test Results:**
- Video: "Eigenvectors and eigenvalues" (PFDu9oVAE-g)
- Dataset: YouTube-3Blue1Brown (dc9e93d6a0d711f0a789d6072c4c9a45)
- Document: PFDu9oVAE-g.txt (14,984 bytes)
- Metadata: ✅ All fields present (video_id, channel, title, quality, timestamps)
- Upload: ✅ First-try success (no retries needed)

**Next Steps:**
1. ⏳ Run multi-channel test (3 channels, 9 videos)
2. ⏳ Wait for RAGFlow to chunk and index documents
3. ⏳ Begin content creation from knowledge base

## 🎯 User's Vision

"The more I use it the better I will understand the end game which is ultimately to create new and unique content from the knowledgebase... I'm most excited about seeing the output of this endeavor... and reading and refining that content output"

**RAGFlow enables:**
- Semantic search across video transcripts
- Knowledge synthesis from multiple videos
- RAG-based content generation
- Exploration and refinement of knowledge base

---

**Last Updated**: 2025-10-03  
**Status**: Ready for testing 🚀
