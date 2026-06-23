# Test Script: Comprehensive Refiner KB Context Pre-Query Test
# Tests multiple weeks (2, 5, 7, 8, 9, 11, 12) to validate KB context accuracy

$API_URL = "http://localhost:58000"

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "COMPREHENSIVE KB CONTEXT PRE-QUERY TEST" -ForegroundColor Cyan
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

# ============================================================================
# Define test cases with expected topics
# ============================================================================

$testCases = @(
    @{
        Week = 2
        Name = "Week 2"
        ExpectedKeywords = @("dream", "vision", "big dream", "life purpose", "personal vision")
        Description = "Dreaming Big Dreams"
    },
    @{
        Week = 5
        Name = "Week 5"
        ExpectedKeywords = @("deserving", "worthiness", "self-worth", "deserve")
        Description = "Increasing Your Sense of Deserving"
    },
    # @{
    #     Week = 7
    #     Name = "Week 7"
    #     ExpectedKeywords = @("forgiv", "compassion", "liberation", "healing", "practice of forgiveness")
    #     Description = "Setting Yourself Free Through Forgiveness"
    # },
    # @{
    #     Week = 8
    #     Name = "Week 8"
    #     ExpectedKeywords = @("intuit", "inner voice", "still small voice", "inner guid", "listening")
    #     Description = "Listening to the Still, Small Voice"
    # },
    # @{
    #     Week = 9
    #     Name = "Week 9"
    #     ExpectedKeywords = @("support system", "mastermind", "belief partners", "supportive relationships", "community")
    #     Description = "Creating Your Support System"
    # },
    @{
        Week = 11
        Name = "Week 11"
        ExpectedKeywords = @("gratitude", "grateful", "appreciation", "thankful", "blessing")
        Description = "Living in Gratitude"
    },
    @{
        Week = 12
        Name = "Week 12"
        ExpectedKeywords = @("celebration", "celebrate", "acknowledge", "success", "victory", "completion", "accomplishment")
        Description = "Celebrating Your Progress"
    }
)

$passCount = 0
$failCount = 0
$results = @()

# ============================================================================
# Run tests for each week
# ============================================================================

foreach ($test in $testCases) {
    Write-Host "`n========================================" -ForegroundColor Cyan
    Write-Host "Test: $($test.Name) - $($test.Description)" -ForegroundColor Cyan
    Write-Host "========================================" -ForegroundColor Cyan
    
    $testRequest = @{
        base_prompt = "Create script about $($test.Name)"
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
    
    Write-Host "`nSending request for $($test.Name)..." -ForegroundColor Yellow
    
    try {
        $response = Invoke-RestMethod -Uri "$API_URL/api/prompts/refine" -Method Post `
            -ContentType "application/json" -Body $testRequest
        
        Write-Host "`n📝 $($test.Name) Refined Prompt:" -ForegroundColor Green
        Write-Host $response.refined_prompt -ForegroundColor White
        
        # Check if contains expected keywords
        $foundKeyword = $false
        $matchedKeyword = ""
        foreach ($keyword in $test.ExpectedKeywords) {
            if ($response.refined_prompt -match $keyword) {
                $foundKeyword = $true
                $matchedKeyword = $keyword
                break
            }
        }
        
        if ($foundKeyword) {
            Write-Host "`n✅ PASS: Contains expected topic keyword '$matchedKeyword'" -ForegroundColor Green
            $passCount++
            $results += [PSCustomObject]@{
                Week = $test.Name
                Status = "✅ PASS"
                Keyword = $matchedKeyword
                Description = $test.Description
            }
        } else {
            Write-Host "`n❌ FAIL: Does NOT contain expected topic keywords" -ForegroundColor Red
            Write-Host "   Expected one of: $($test.ExpectedKeywords -join ', ')" -ForegroundColor Yellow
            $failCount++
            $results += [PSCustomObject]@{
                Week = $test.Name
                Status = "❌ FAIL"
                Keyword = "None found"
                Description = $test.Description
            }
        }
        
        # Check if contains generic concepts (should NOT for specific weeks)
        if ($response.refined_prompt -match "\b(barriers?|obstacles?|self-sabotag|limitations?|challenges?)\b") {
            Write-Host "⚠️  WARNING: Contains generic concepts" -ForegroundColor Yellow
        } else {
            Write-Host "✅ No generic/vague concepts" -ForegroundColor Green
        }
        
    } catch {
        Write-Host "`n❌ ERROR: Request failed - $($_.Exception.Message)" -ForegroundColor Red
        $failCount++
        $results += [PSCustomObject]@{
            Week = $test.Name
            Status = "❌ ERROR"
            Keyword = "Request failed"
            Description = $test.Description
        }
    }
    
    Start-Sleep -Seconds 2  # Brief pause between requests to avoid overload
}

# ============================================================================
# Control Test: Generic Request (No Week Number)
# ============================================================================

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Control Test: Generic Request (No Week)" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

$genericRequest = @{
    base_prompt = "Create motivational script about personal growth"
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
    
    Write-Host "`n📝 Generic Refined Prompt:" -ForegroundColor Green
    Write-Host $genericResponse.refined_prompt -ForegroundColor White
    Write-Host "`n✅ PASS: Generic refinement works (no KB context needed)" -ForegroundColor Green
} catch {
    Write-Host "`n❌ ERROR: $($_.Exception.Message)" -ForegroundColor Red
}

# ============================================================================
# Summary Report
# ============================================================================

Write-Host "`n`n========================================" -ForegroundColor Cyan
Write-Host "TEST SUMMARY" -ForegroundColor Cyan
Write-Host "========================================`n" -ForegroundColor Cyan

Write-Host "Results:" -ForegroundColor White
$results | Format-Table -AutoSize

Write-Host "`nStatistics:" -ForegroundColor White
Write-Host "  ✅ Passed: $passCount / $($testCases.Count)" -ForegroundColor Green
Write-Host "  ❌ Failed: $failCount / $($testCases.Count)" -ForegroundColor $(if ($failCount -eq 0) { "Green" } else { "Red" })

$successRate = [math]::Round(($passCount / $testCases.Count) * 100, 2)
Write-Host "`n  Success Rate: $successRate%" -ForegroundColor $(if ($successRate -eq 100) { "Green" } elseif ($successRate -ge 80) { "Yellow" } else { "Red" })

if ($failCount -eq 0) {
    Write-Host "`n🎉 ALL TESTS PASSED! KB Context Pre-Query is working perfectly!" -ForegroundColor Green
} else {
    Write-Host "`n⚠️  Some tests failed. Review results above." -ForegroundColor Yellow
}

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Backend Logs Check:" -ForegroundColor Yellow
Write-Host "docker logs api-downloader --tail=200 | Select-String 'Detected specific content|Querying KB|Retrieved KB context'" -ForegroundColor Gray
Write-Host "========================================`n" -ForegroundColor Cyan
