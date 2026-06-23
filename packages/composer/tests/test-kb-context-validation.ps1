# KB Context Pre-Query Validation Test
# Purpose: Prove KB context makes refiner SPECIFIC vs GENERIC

$API_URL = "http://localhost:58000"

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "KB CONTEXT VALIDATION TEST" -ForegroundColor Cyan
Write-Host "========================================`n" -ForegroundColor Cyan

# Get BTI Training KB ID
$kbResponse = Invoke-RestMethod -Uri "$API_URL/knowledge-bases/?page=1&page_size=100" -Method Get
$btiKB = $kbResponse.items | Where-Object { $_.display_name -eq "BTI Training" }

if (-not $btiKB) {
    Write-Host "ERROR: BTI Training KB not found!" -ForegroundColor Red
    exit 1
}

$KB_ID = $btiKB.id
Write-Host "✅ Using KB: $($btiKB.display_name) (ID: $KB_ID)`n" -ForegroundColor Green

# Test weeks
$testWeeks = @(2, 5, 7, 9, 11, 12)

foreach ($week in $testWeeks) {
    Write-Host "`n========================================" -ForegroundColor Cyan
    Write-Host "Testing Week $week" -ForegroundColor Cyan
    Write-Host "========================================`n" -ForegroundColor Cyan
    
    # Step 1: Get ground truth from KB Chat
    Write-Host "Step 1: Querying KB Chat for Week $week..." -ForegroundColor Yellow
    $kbChatPayload = @{
        kb_id = $KB_ID
        question = "What is Week $week about in the curriculum?"
    } | ConvertTo-Json
    
    try {
        $kbChatResponse = Invoke-RestMethod -Uri "$API_URL/api/kb/chat" -Method Post `
            -Body $kbChatPayload -ContentType "application/json"
        
        Write-Host "📚 KB Chat says Week $week is about:" -ForegroundColor Cyan
        Write-Host $kbChatResponse.answer -ForegroundColor White
    } catch {
        Write-Host "❌ KB Chat failed: $($_.Exception.Message)" -ForegroundColor Red
        continue
    }
    
    # Step 2: Test refiner WITH KB context
    Write-Host "`nStep 2: Testing Refiner WITH KB context..." -ForegroundColor Yellow
    $withKBRequest = @{
        base_prompt = "Create script about Week $week"
        mode = "generate"
        kb_id = $KB_ID
        settings = @{
            duration = 3
            audience_level = "Clear & Simple Language"
            format = "Script"
            tone = ""
            frameworks = @("Before-After")
        }
    } | ConvertTo-Json -Depth 10
    
    try {
        $withKBResponse = Invoke-RestMethod -Uri "$API_URL/api/prompts/refine" -Method Post `
            -ContentType "application/json" -Body $withKBRequest
        
        Write-Host "📝 Refined Prompt (WITH KB):" -ForegroundColor Green
        Write-Host $withKBResponse.refined_prompt -ForegroundColor White
        
        # Check if it's specific (no generic barriers/obstacles)
        if ($withKBResponse.refined_prompt -match "\b(barriers?|obstacles?|limitations?|challenges?|self-sabotag)\b") {
            Write-Host "`n⚠️  Contains generic concepts - KB context may not be working" -ForegroundColor Yellow
        } else {
            Write-Host "`n✅ Specific content - KB context working" -ForegroundColor Green
        }
        
    } catch {
        Write-Host "❌ Refiner failed: $($_.Exception.Message)" -ForegroundColor Red
        continue
    }
    
    Write-Host "`n========================================" -ForegroundColor Gray
    Start-Sleep -Seconds 2
}

Write-Host "`n`n========================================" -ForegroundColor Cyan
Write-Host "VALIDATION COMPLETE" -ForegroundColor Cyan
Write-Host "========================================`n" -ForegroundColor Cyan

Write-Host "✅ If refined prompts are SPECIFIC (match KB Chat topics), KB context works" -ForegroundColor Green
Write-Host "❌ If refined prompts are GENERIC (barriers/obstacles), KB context failed`n" -ForegroundColor Yellow
