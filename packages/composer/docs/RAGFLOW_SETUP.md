# RAGFlow API Key Setup

## Step 1: Login to RAGFlow UI

1. Open http://localhost:9380 in your browser
2. Login with default credentials:
   - **Email**: `admin@ragflow.io`
   - **Password**: `admin`
3. **IMPORTANT**: Change the password after first login (recommended)

## Step 2: Generate API Token

1. Click on your user profile/avatar (usually top-right corner)
2. Go to **Settings** or **API Keys** or **Personal Access Tokens**
3. Click **Generate New Token** or **Create API Key**
4. Copy the generated token (save it somewhere safe!)

## Step 3: Update .env File

Add the token to your `.env` file:

```bash
RAGFLOW_API_KEY=ragflow_your_token_here
```

## Step 4: Restart API Container

```powershell
docker compose restart api
```

## Step 5: Test RAGFlow Integration

```powershell
python test_single_ragflow.py
```

Check the logs for successful upload:
```powershell
docker compose logs api --tail=50 | Select-String 'RAGFlow|Uploaded'
```

## Verification

After successful upload, check RAGFlow UI:
- Navigate to **Datasets** or **Knowledge Base**
- Look for collection: `YouTube-{channel_name}`
- Verify document exists with video ID

## Troubleshooting

### No API Key Option in UI?

Some RAGFlow versions may not expose API keys in the UI. Check the RAGFlow documentation or try:

```bash
docker exec ragflow-server cat /path/to/config/api_keys.txt
```

### Can't Login?

Reset password via container:
```bash
docker exec -it ragflow-server python reset_admin_password.py
```
