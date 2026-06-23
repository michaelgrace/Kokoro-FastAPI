# Manual RAGFlow Chunk Size Update Instructions
# Since RAGFlow API might not support programmatic dataset updates

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Update RAGFlow Chunk Size (Manual)" -ForegroundColor Cyan
Write-Host "========================================`n" -ForegroundColor Cyan

Write-Host "PROBLEM:" -ForegroundColor Yellow
Write-Host "  512-token chunks split week titles across multiple chunks" -ForegroundColor White
Write-Host "  Example: 'Week 7' in one chunk, 'Forgiveness' in another" -ForegroundColor White
Write-Host ""

Write-Host "SOLUTION:" -ForegroundColor Yellow
Write-Host "  Increase chunk size to 1536 tokens (3x larger)" -ForegroundColor White
Write-Host "  Keeps 'Week 7: Setting Yourself Free Through Forgiveness' together" -ForegroundColor White
Write-Host ""

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Manual Steps (RAGFlow UI)" -ForegroundColor Cyan
Write-Host "========================================`n" -ForegroundColor Cyan

Write-Host "1. Open RAGFlow UI:" -ForegroundColor Yellow
Write-Host "   http://localhost:8080" -ForegroundColor Cyan
Write-Host ""

Write-Host "2. Navigate to Datasets:" -ForegroundColor Yellow
Write-Host "   - Click 'Knowledge Base' or 'Datasets' in sidebar" -ForegroundColor White
Write-Host "   - Find 'BTI Training' dataset" -ForegroundColor White
Write-Host ""

Write-Host "3. Update Chunk Settings:" -ForegroundColor Yellow
Write-Host "   - Click Settings/Edit icon for BTI Training" -ForegroundColor White
Write-Host "   - Find 'Chunk Token Number' or 'Chunk Size'" -ForegroundColor White
Write-Host "   - Change from 512 → 1536" -ForegroundColor Cyan
Write-Host "   - Save changes" -ForegroundColor White
Write-Host ""

Write-Host "4. Re-parse Documents:" -ForegroundColor Yellow
Write-Host "   - Go to Documents tab in BTI Training" -ForegroundColor White
Write-Host "   - Select all documents (or just the PDF)" -ForegroundColor White
Write-Host "   - Click 'Re-parse' or 'Reprocess' button" -ForegroundColor White
Write-Host "   - Wait 2-5 minutes for completion" -ForegroundColor White
Write-Host ""

Write-Host "5. Verify Parsing Complete:" -ForegroundColor Yellow
Write-Host "   - Document status should show 'Parsed' or 'Complete'" -ForegroundColor White
Write-Host "   - Green checkmark or success indicator" -ForegroundColor White
Write-Host ""

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Alternative: Delete & Re-upload" -ForegroundColor Cyan
Write-Host "========================================`n" -ForegroundColor Cyan

Write-Host "If re-parsing doesn't work:" -ForegroundColor Yellow
Write-Host "1. Update dataset chunk size to 1536 (step 3 above)" -ForegroundColor White
Write-Host "2. Delete existing PDF document" -ForegroundColor White
Write-Host "3. Re-upload PDF with new chunk settings" -ForegroundColor White
Write-Host ""

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "After Update: Test Results" -ForegroundColor Cyan
Write-Host "========================================`n" -ForegroundColor Cyan

Write-Host "Run test script to verify fix:" -ForegroundColor Yellow
Write-Host "   .\test-refiner-kb-context.ps1" -ForegroundColor Cyan
Write-Host ""

Write-Host "Expected improvements:" -ForegroundColor Yellow
Write-Host "   ✅ Week 7 mentions 'forgiveness' (not generic 'deserving')" -ForegroundColor Green
Write-Host "   ✅ Week 9 mentions 'support system' (not generic 'question practice')" -ForegroundColor Green
Write-Host "   ✅ Week 8 still works correctly ('intuition')" -ForegroundColor Green
Write-Host ""

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Technical Details" -ForegroundColor Cyan
Write-Host "========================================`n" -ForegroundColor Cyan

Write-Host "Current setup:" -ForegroundColor Yellow
Write-Host "   Chunk size: 512 tokens (~350-400 words)" -ForegroundColor White
Write-Host "   Problem: Week titles split across chunks" -ForegroundColor White
Write-Host ""

Write-Host "After update:" -ForegroundColor Yellow
Write-Host "   Chunk size: 1536 tokens (~1000-1200 words)" -ForegroundColor White
Write-Host "   Benefit: Week titles stay with content" -ForegroundColor White
Write-Host ""

Write-Host "Why 1536?" -ForegroundColor Yellow
Write-Host "   - 3x larger than current (512 * 3)" -ForegroundColor White
Write-Host "   - Keeps full lesson titles intact" -ForegroundColor White
Write-Host "   - Still small enough for good search precision" -ForegroundColor White
Write-Host "   - Standard size for many RAG systems" -ForegroundColor White
Write-Host ""
