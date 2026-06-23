# Update RAGFlow Dataset Chunk Size to 1536 tokens
# Based on official API documentation: PUT /api/v1/datasets/{dataset_id}

Write-Host "=" -ForegroundColor Cyan
Write-Host "RAGFLOW DATASET CHUNK SIZE UPDATE" -ForegroundColor Cyan
Write-Host "Purpose: Update BTI Training dataset from 512 → 1536 tokens" -ForegroundColor Cyan
Write-Host "=" -ForegroundColor Cyan

# Get BTI Training KB info from database
Write-Host "`n1. Getting BTI Training knowledge base info..." -ForegroundColor Yellow
$kbQuery = docker exec db-downloader psql -U postgres -d subs -t -c "SELECT id, name, ragflow_dataset_id FROM knowledge_bases WHERE name = 'BTI Training';"

if ($LASTEXITCODE -ne 0) {
    Write-Host "✗ Failed to query database" -ForegroundColor Red
    exit 1
}

$kbInfo = $kbQuery.Trim() -split '\|'
$kbId = $kbInfo[0].Trim()
$kbName = $kbInfo[1].Trim()
$ragflowDatasetId = $kbInfo[2].Trim()

Write-Host "  ✓ KB ID: $kbId" -ForegroundColor Green
Write-Host "  ✓ KB Name: $kbName" -ForegroundColor Green
Write-Host "  ✓ RAGFlow Dataset ID: $ragflowDatasetId" -ForegroundColor Green

# Read API key from .env
Write-Host "`n2. Reading RAGFlow API key from .env..." -ForegroundColor Yellow
$envContent = Get-Content -Path "D:\GitHub\monorepo\packages\downloader\.env" -Raw
$apiKeyMatch = [regex]::Match($envContent, 'RAGFLOW_API_KEY=([^\r\n]+)')
if (-not $apiKeyMatch.Success) {
    Write-Host "✗ RAGFLOW_API_KEY not found in .env file" -ForegroundColor Red
    exit 1
}
$apiKey = $apiKeyMatch.Groups[1].Value
Write-Host "  ✓ API key found: $($apiKey.Substring(0, 8))..." -ForegroundColor Green

# OFFICIAL API UPDATE (per documentation)
Write-Host "`n3. Updating dataset chunk size via RAGFlow API..." -ForegroundColor Yellow
Write-Host "  → Endpoint: PUT /api/v1/datasets/$ragflowDatasetId" -ForegroundColor Gray
Write-Host "  → Target chunk size: 1536 tokens (was 512)" -ForegroundColor Gray

$updatePayload = @{
    chunk_method = "naive"
    parser_config = @{
        chunk_token_num = 1536
        delimiter = "\n"
        layout_recognize = "DeepDoc"
        html4excel = $false
        task_page_size = 12
        auto_keywords = 4
        auto_questions = 2
    }
} | ConvertTo-Json -Depth 10

try {
    $response = Invoke-RestMethod `
        -Uri "http://localhost:9380/api/v1/datasets/$ragflowDatasetId" `
        -Method Put `
        -Headers @{
            "Content-Type" = "application/json"
            "Authorization" = "Bearer $apiKey"
        } `
        -Body $updatePayload
    
    Write-Host "  ✓ Dataset updated successfully" -ForegroundColor Green
    Write-Host "  Response: $($response | ConvertTo-Json -Depth 5)" -ForegroundColor Gray
    
} catch {
    Write-Host "  ✗ Update failed: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "  Status Code: $($_.Exception.Response.StatusCode.value__)" -ForegroundColor Red
    Write-Host "  Full error: $_" -ForegroundColor Red
    exit 1
}

# Trigger document re-parse
Write-Host "`n4. Triggering document re-parse..." -ForegroundColor Yellow
Write-Host "  → Endpoint: POST /api/v1/datasets/$ragflowDatasetId/chunks" -ForegroundColor Gray

# Get all document IDs for BTI Training dataset
Write-Host "  → Fetching documents in dataset..." -ForegroundColor Gray
try {
    $docsResponse = Invoke-RestMethod `
        -Uri "http://localhost:9380/api/v1/datasets/$ragflowDatasetId/documents?page=1&page_size=100" `
        -Method Get `
        -Headers @{
            "Authorization" = "Bearer $apiKey"
        }
    
    $documentIds = $docsResponse.data.docs | ForEach-Object { $_.id }
    Write-Host "  ✓ Found $($documentIds.Count) documents" -ForegroundColor Green
    
    if ($documentIds.Count -eq 0) {
        Write-Host "  ! No documents to re-parse" -ForegroundColor Yellow
        exit 0
    }
    
} catch {
    Write-Host "  ✗ Failed to list documents: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}

# Trigger parse for all documents
Write-Host "  → Triggering parse for all documents..." -ForegroundColor Gray
$parsePayload = @{
    document_ids = $documentIds
} | ConvertTo-Json

try {
    $parseResponse = Invoke-RestMethod `
        -Uri "http://localhost:9380/api/v1/datasets/$ragflowDatasetId/chunks" `
        -Method Post `
        -Headers @{
            "Content-Type" = "application/json"
            "Authorization" = "Bearer $apiKey"
        } `
        -Body $parsePayload
    
    Write-Host "  ✓ Document parsing triggered successfully" -ForegroundColor Green
    
} catch {
    Write-Host "  ✗ Parse trigger failed: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "  (This may be OK if documents were already parsed)" -ForegroundColor Yellow
}

Write-Host "`n=" -ForegroundColor Cyan
Write-Host "NEXT STEPS:" -ForegroundColor Cyan
Write-Host "1. Wait 2-5 minutes for RAGFlow to re-parse documents" -ForegroundColor White
Write-Host "2. Check RAGFlow UI (http://localhost:8080) - Status should show 'Parsed'" -ForegroundColor White
Write-Host "3. Run test script: .\test-refiner-kb-context.ps1" -ForegroundColor White
Write-Host "4. Verify Week 7 now mentions 'forgiveness' instead of 'deserving'" -ForegroundColor White
Write-Host "=" -ForegroundColor Cyan
