# Test Script: Refiner KB Context Pre-Query
# Tests Week 7, 8, 9 refinement with KB context

$API_URL = "http://localhost:58000"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Testing Refiner KB Context Pre-Query" -ForegroundColor Cyan
Write-Host "========================================`n" -ForegroundColor Cyan

# First, get the KB ID for BTI Training KB
Write-Host "Step 1: Getting BTI Training KB ID..." -ForegroundColor Yellow
$kbResponse = Invoke-RestMethod -Uri "$API_URL/knowledge-bases/?page=1&page_size=100" -Method Get
$btiKB = $kbResponse.items | Where-Object { $_.display_name -eq "BTI Training" }

if (-not $btiKB) {
    Write-Host "ERROR: BTI Training KB not found!" -ForegroundColor Red
    exit 1
}

$KB_ID = $btiKB.id
Write-Host "✅ Found BTI Training KB: $($btiKB.display_name)" -ForegroundColor Green
Write-Host "   KB ID: $KB_ID" -ForegroundColor Gray
Write-Host "   RAGFlow Dataset ID: $($btiKB.ragflow_dataset_id)`n" -ForegroundColor Gray

# Test 1: Week 7 - "Setting yourself free through the practice of forgiveness"
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Test 1: Week 7 (Forgiveness)" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

$week7Request = @{
    base_prompt = "Create script about Week 7"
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

Write-Host "`nSending request for Week 7..." -ForegroundColor Yellow
try {
    $week7Response = Invoke-RestMethod -Uri "$API_URL/api/prompts/refine" -Method Post `
        -ContentType "application/json" -Body $week7Request
    
    Write-Host "`n✅ Week 7 Refined Prompt:" -ForegroundColor Green
    Write-Host $week7Response.refined_prompt -ForegroundColor White
    
    # Check if it mentions forgiveness (should) or barriers (should not)
    if ($week7Response.refined_prompt -match "forgiveness|forgive") {
        Write-Host "`n✅ PASS: Contains 'forgiveness' (correct topic)" -ForegroundColor Green
    } else {
        Write-Host "`n❌ FAIL: Does NOT contain 'forgiveness'" -ForegroundColor Red
    }
    
    if ($week7Response.refined_prompt -match "barriers|obstacles|self-sabotage") {
        Write-Host "⚠️  WARNING: Contains generic concepts (barriers/obstacles)" -ForegroundColor Yellow
    } else {
        Write-Host "✅ PASS: No generic concepts" -ForegroundColor Green
    }
} catch {
    Write-Host "`n❌ ERROR: $($_.Exception.Message)" -ForegroundColor Red
}

Start-Sleep -Seconds 2

# Test 2: Week 8 - "Listening to the Still, Small Voice"
Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Test 2: Week 8 (Intuition)" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

$week8Request = @{
    base_prompt = "Create script about Week 8"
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

Write-Host "`nSending request for Week 8..." -ForegroundColor Yellow
try {
    $week8Response = Invoke-RestMethod -Uri "$API_URL/api/prompts/refine" -Method Post `
        -ContentType "application/json" -Body $week8Request
    
    Write-Host "`n✅ Week 8 Refined Prompt:" -ForegroundColor Green
    Write-Host $week8Response.refined_prompt -ForegroundColor White
    
    # Check if it mentions intuition/inner voice (should) or barriers (should not)
    if ($week8Response.refined_prompt -match "intuition|inner voice|inner guidance|still small voice") {
        Write-Host "`n✅ PASS: Contains intuition/inner voice concepts (correct topic)" -ForegroundColor Green
    } else {
        Write-Host "`n❌ FAIL: Does NOT contain intuition/inner voice" -ForegroundColor Red
    }
    
    if ($week8Response.refined_prompt -match "barriers|obstacles|self-sabotage") {
        Write-Host "⚠️  WARNING: Contains generic concepts (barriers/obstacles)" -ForegroundColor Yellow
    } else {
        Write-Host "✅ PASS: No generic concepts" -ForegroundColor Green
    }
} catch {
    Write-Host "`n❌ ERROR: $($_.Exception.Message)" -ForegroundColor Red
}

Start-Sleep -Seconds 2

# Test 3: Week 9 - "Creating a Support System"
Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Test 3: Week 9 (Support System)" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

$week9Request = @{
    base_prompt = "Create script about Week 9"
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

Write-Host "`nSending request for Week 9..." -ForegroundColor Yellow
try {
    $week9Response = Invoke-RestMethod -Uri "$API_URL/api/prompts/refine" -Method Post `
        -ContentType "application/json" -Body $week9Request
    
    Write-Host "`n✅ Week 9 Refined Prompt:" -ForegroundColor Green
    Write-Host $week9Response.refined_prompt -ForegroundColor White
    
    # Check if it mentions support system/mastermind (should) or barriers (should not)
    if ($week9Response.refined_prompt -match "support system|mastermind|belief partners|supportive relationships") {
        Write-Host "`n✅ PASS: Contains support system concepts (correct topic)" -ForegroundColor Green
    } else {
        Write-Host "`n❌ FAIL: Does NOT contain support system concepts" -ForegroundColor Red
    }
    
    if ($week9Response.refined_prompt -match "barriers|obstacles|self-sabotage") {
        Write-Host "⚠️  WARNING: Contains generic concepts (barriers/obstacles)" -ForegroundColor Yellow
    } else {
        Write-Host "✅ PASS: No generic concepts" -ForegroundColor Green
    }
} catch {
    Write-Host "`n❌ ERROR: $($_.Exception.Message)" -ForegroundColor Red
}

# Test 4: Generic request (no week number - should work WITHOUT KB context)
Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Test 4: Generic Request (No Week Number)" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

$genericRequest = @{
    base_prompt = "Create motivational script"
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

Write-Host "`nSending generic request (should NOT trigger KB context pre-query)..." -ForegroundColor Yellow
try {
    $genericResponse = Invoke-RestMethod -Uri "$API_URL/api/prompts/refine" -Method Post `
        -ContentType "application/json" -Body $genericRequest
    
    Write-Host "`n✅ Generic Refined Prompt:" -ForegroundColor Green
    Write-Host $genericResponse.refined_prompt -ForegroundColor White
    Write-Host "`n✅ PASS: Generic refinement works (no week detection needed)" -ForegroundColor Green
} catch {
    Write-Host "`n❌ ERROR: $($_.Exception.Message)" -ForegroundColor Red
}

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Tests Complete!" -ForegroundColor Cyan
Write-Host "========================================`n" -ForegroundColor Cyan

Write-Host "Check backend logs for KB context detection:" -ForegroundColor Yellow
Write-Host "docker logs api-downloader --tail=100 | Select-String 'Detected specific content|Querying KB|Retrieved KB context'" -ForegroundColor Gray
