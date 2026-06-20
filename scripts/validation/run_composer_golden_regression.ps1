param(
    [string]$CasesPath = "docs/PLANNING/fixtures/piv-comp-004/cases.json"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
Set-Location $repoRoot

$checks = New-Object System.Collections.Generic.List[object]
$hashes = New-Object System.Collections.Generic.List[object]

function Add-Check {
    param(
        [string]$Name,
        [bool]$Passed,
        [string]$Output
    )

    $checks.Add([PSCustomObject]@{
        name = $Name
        passed = $Passed
        output = $Output
    })
}

function Run-Check {
    param(
        [string]$Name,
        [scriptblock]$Action
    )

    try {
        $result = & $Action
        if ($null -eq $result) {
            $result = ""
        }
        Add-Check -Name $Name -Passed $true -Output ($result | Out-String).Trim()
    }
    catch {
        Add-Check -Name $Name -Passed $false -Output $_.Exception.Message
    }
}

Run-Check -Name "cases_file_exists" -Action {
    if (-not (Test-Path $CasesPath)) {
        throw "missing cases file: $CasesPath"
    }
    "ok"
}

$casesObj = $null
Run-Check -Name "cases_json_parse" -Action {
    $script:casesObj = Get-Content $CasesPath -Raw | ConvertFrom-Json
    if ($null -eq $script:casesObj.cases) {
        throw "cases array missing"
    }
    "count=$($script:casesObj.cases.Count)"
}

Run-Check -Name "required_formats_present" -Action {
    $required = @("script", "course", "pdf", "rewrite")
    $present = @($casesObj.cases | ForEach-Object { [string]$_.format } | Sort-Object -Unique)
    foreach ($f in $required) {
        if ($present -notcontains $f) {
            throw "missing required format: $f"
        }
    }
    "formats=$($present -join ',')"
}

Run-Check -Name "case_structure_and_fixtures" -Action {
    foreach ($c in $casesObj.cases) {
        if (-not $c.id) { throw "case missing id" }
        if (-not $c.format) { throw "case $($c.id) missing format" }
        if (-not $c.source_fixture_path) { throw "case $($c.id) missing source_fixture_path" }
        $fixturePath = Join-Path $repoRoot ([string]$c.source_fixture_path)
        if (-not (Test-Path $fixturePath)) {
            throw "case $($c.id) missing fixture file: $($c.source_fixture_path)"
        }

        $fixtureObj = Get-Content $fixturePath -Raw | ConvertFrom-Json
        if ($null -eq $fixtureObj.route) {
            throw "case $($c.id) fixture missing route"
        }
        if ($null -eq $fixtureObj.status_code) {
            throw "case $($c.id) fixture missing status_code"
        }

        $hash = (Get-FileHash -Algorithm SHA256 -Path $fixturePath).Hash
        $hashes.Add([PSCustomObject]@{
            case_id = [string]$c.id
            source_fixture_path = [string]$c.source_fixture_path
            sha256 = $hash
        })
    }
    "validated=$($casesObj.cases.Count)"
}

$failedChecks = @($checks | Where-Object { -not $_.passed })
$allPass = $failedChecks.Count -eq 0
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$reportPath = Join-Path $repoRoot "artifacts\validation\composer-golden-report-$stamp.json"

$report = [PSCustomObject]@{
    generated_at = (Get-Date).ToUniversalTime().ToString("o")
    overall_pass = $allPass
    check_count = $checks.Count
    checks = $checks
    fixture_hashes = $hashes
}

$report | ConvertTo-Json -Depth 10 | Set-Content -Encoding UTF8 $reportPath
Write-Host "COMPOSER_GOLDEN_REPORT=$reportPath"

if (-not $allPass) {
    throw "One or more composer golden checks failed"
}
