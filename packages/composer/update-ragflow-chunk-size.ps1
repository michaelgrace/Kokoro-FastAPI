# Update RAGFlow Chunk Size for BTI Training KB
# Increases chunk size from 512 → 1536 tokens to keep week titles intact

$API_URL = "http://localhost:58000"
$RAGFLOW_URL = "http://localhost:9380"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Update RAGFlow Chunk Size" -ForegroundColor Cyan
Write-Host "========================================`n" -ForegroundColor Cyan

# Step 1: Get BTI Training KB info
Write-Host "Step 1: Getting BTI Training KB info..." -ForegroundColor Yellow
$kbResponse = Invoke-RestMethod -Uri "$API_URL/knowledge-bases/?page=1&page_size=100" -Method Get
$btiKB = $kbResponse.items | Where-Object { $_.display_name -eq "BTI Training" }

if (-not $btiKB) {
    Write-Host "❌ ERROR: BTI Training KB not found!" -ForegroundColor Red
    exit 1
}

Write-Host "✅ Found BTI Training KB" -ForegroundColor Green
Write-Host "   KB ID: $($btiKB.id)" -ForegroundColor Gray
Write-Host "   RAGFlow Dataset ID: $($btiKB.ragflow_dataset_id)`n" -ForegroundColor Gray

# Step 2: Get current RAGFlow dataset settings
Write-Host "Step 2: Getting current RAGFlow dataset settings..." -ForegroundColor Yellow

# Get RAGFlow API key from environment or config
$RAGFLOW_API_KEY = $env:RAGFLOW_API_KEY
if (-not $RAGFLOW_API_KEY) {
    Write-Host "⚠️  WARNING: RAGFLOW_API_KEY not set in environment" -ForegroundColor Yellow
    Write-Host "   Attempting to read from .env file..." -ForegroundColor Gray
    
    if (Test-Path ".env") {
        $envContent = Get-Content ".env"
        $keyLine = $envContent | Where-Object { $_ -match "^RAGFLOW_API_KEY=" }
        if ($keyLine) {
            $RAGFLOW_API_KEY = $keyLine -replace "^RAGFLOW_API_KEY=", ""
            $RAGFLOW_API_KEY = $RAGFLOW_API_KEY.Trim('"').Trim("'")
            Write-Host "   ✅ Found API key in .env" -ForegroundColor Green
        }
    }
}

if (-not $RAGFLOW_API_KEY) {
    Write-Host "❌ ERROR: Cannot find RAGFLOW_API_KEY" -ForegroundColor Red
    Write-Host "   Please set environment variable or add to .env file" -ForegroundColor Red
    exit 1
}

$headers = @{
    "Authorization" = "Bearer $RAGFLOW_API_KEY"
    "Content-Type" = "application/json"
}

try {
    $datasetInfo = Invoke-RestMethod -Uri "$RAGFLOW_URL/api/v1/datasets/$($btiKB.ragflow_dataset_id)" `
        -Method Get -Headers $headers
    
    if ($datasetInfo.code -eq 0) {
        Write-Host "✅ Current Dataset Settings:" -ForegroundColor Green
        Write-Host "   Name: $($datasetInfo.data.name)" -ForegroundColor Gray
        Write-Host "   Chunk Method: $($datasetInfo.data.chunk_method)" -ForegroundColor Gray
        
        # Display parser_config if it exists
        if ($datasetInfo.data.parser_config) {
            $parserConfig = $datasetInfo.data.parser_config | ConvertTo-Json -Depth 5
            Write-Host "   Parser Config: $parserConfig" -ForegroundColor Gray
        } else {
            Write-Host "   Parser Config: (default)" -ForegroundColor Gray
        }
    } else {
        Write-Host "❌ ERROR: $($datasetInfo.message)" -ForegroundColor Red
        exit 1
    }
} catch {
    Write-Host "❌ ERROR: Failed to get dataset info: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}

Write-Host ""

# Step 3: Update chunk size
Write-Host "Step 3: Updating chunk size to 1536 tokens..." -ForegroundColor Yellow

$updatePayload = @{
    chunk_method = "naive"
    parser_config = @{
        chunk_token_num = 1536  # Increased from 512
        layout_recognize = $true
        delimiter = "\n!?。；！？"
        task_page_size = 12
    }
} | ConvertTo-Json -Depth 10

try {
    $updateResponse = Invoke-RestMethod -Uri "$RAGFLOW_URL/api/v1/datasets/$($btiKB.ragflow_dataset_id)" `
        -Method Put -Headers $headers -Body $updatePayload
    
    if ($updateResponse.code -eq 0) {
        Write-Host "✅ Successfully updated chunk size to 1536 tokens" -ForegroundColor Green
    } else {
        Write-Host "❌ ERROR: $($updateResponse.message)" -ForegroundColor Red
        exit 1
    }
} catch {
    Write-Host "❌ ERROR: Failed to update dataset: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}

Write-Host ""

# Step 4: List documents in dataset
Write-Host "Step 4: Getting documents to re-parse..." -ForegroundColor Yellow

try {
    $docsResponse = Invoke-RestMethod -Uri "$RAGFLOW_URL/api/v1/datasets/$($btiKB.ragflow_dataset_id)/documents?page=1&page_size=100" `
        -Method Get -Headers $headers
    
    if ($docsResponse.code -eq 0) {
        $docs = $docsResponse.data.docs
        Write-Host "✅ Found $($docs.Count) documents" -ForegroundColor Green
        
        foreach ($doc in $docs) {
            Write-Host "   - $($doc.name) (ID: $($doc.id))" -ForegroundColor Gray
        }
    } else {
        Write-Host "❌ ERROR: $($docsResponse.message)" -ForegroundColor Red
        exit 1
    }
} catch {
    Write-Host "❌ ERROR: Failed to list documents: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}

Write-Host ""

# Step 5: Re-parse documents with new chunk size
Write-Host "Step 5: Re-parsing documents with new chunk size..." -ForegroundColor Yellow

foreach ($doc in $docs) {
    Write-Host "   Re-parsing: $($doc.name)..." -ForegroundColor Gray
    
    try {
        $reparsePayload = @{
            document_ids = @($doc.id)
        } | ConvertTo-Json
        
        $reparseResponse = Invoke-RestMethod -Uri "$RAGFLOW_URL/api/v1/datasets/$($btiKB.ragflow_dataset_id)/documents/reparse" `
            -Method Post -Headers $headers -Body $reparsePayload
        
        if ($reparseResponse.code -eq 0) {
            Write-Host "   ✅ Queued for re-parsing" -ForegroundColor Green
        } else {
            Write-Host "   ⚠️  WARNING: $($reparseResponse.message)" -ForegroundColor Yellow
        }
    } catch {
        Write-Host "   ⚠️  WARNING: Failed to re-parse: $($_.Exception.Message)" -ForegroundColor Yellow
    }
    
    Start-Sleep -Milliseconds 500
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Update Complete!" -ForegroundColor Cyan
Write-Host "========================================`n" -ForegroundColor Cyan

Write-Host "Next Steps:" -ForegroundColor Yellow
Write-Host "1. Wait 2-5 minutes for RAGFlow to finish re-parsing" -ForegroundColor White
Write-Host "2. Run test script again: .\test-refiner-kb-context.ps1" -ForegroundColor White
Write-Host "3. Week 7 should now mention 'forgiveness' instead of generic concepts" -ForegroundColor White
Write-Host ""
Write-Host "Monitor parsing progress:" -ForegroundColor Yellow
Write-Host "   Open RAGFlow UI: http://localhost:8080" -ForegroundColor Gray
Write-Host "   Go to: Datasets → BTI Training → Documents" -ForegroundColor Gray
Write-Host "   Check status: Should say 'Parsed' when complete" -ForegroundColor Gray
