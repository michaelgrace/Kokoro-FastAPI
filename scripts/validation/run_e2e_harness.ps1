param(
    [ValidateSet("full", "slice")]
    [string]$SemgrepMode = "slice",
    [int]$SemgrepTimeoutSeconds = 240,
    [switch]$EnableSecretScan,
    [switch]$EnablePlaywrightSmoke
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..\")).Path
Set-Location $repoRoot

$checks = New-Object System.Collections.Generic.List[object]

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

    $start = Get-Date
    Write-Host "RUN_CHECK_START name=$Name started_at=$($start.ToUniversalTime().ToString('o'))"

    try {
        $result = & $Action
        if ($null -eq $result) {
            $result = ""
        }
        $elapsed = ((Get-Date) - $start).TotalSeconds
        Write-Host "RUN_CHECK_PASS name=$Name elapsed_seconds=$([math]::Round($elapsed, 2))"
        Add-Check -Name $Name -Passed $true -Output ($result | Out-String).Trim()
    }
    catch {
        $elapsed = ((Get-Date) - $start).TotalSeconds
        Write-Host "RUN_CHECK_FAIL name=$Name elapsed_seconds=$([math]::Round($elapsed, 2))"
        Add-Check -Name $Name -Passed $false -Output $_.Exception.Message
    }
}

function Test-ContainerRunning {
    param(
        [string]$Name
    )

    $names = docker ps --format "{{.Names}}"
    return $names -contains $Name
}

function Get-SemgrepHostScope {
    param(
        [string]$Mode
    )

    if ($Mode -eq "full") {
        return @("services", "packages", "shipfree", "scripts")
    }

    return @(
        "services/api/main.py",
        "services/api/adapters/openmontage_adapter.py",
        "services/api/adapters/composer_jobs_adapter.py",
        "scripts/validation/run_e2e_harness.ps1"
    )
}

function Get-SemgrepContainerScope {
    param(
        [string]$Mode
    )

    if ($Mode -eq "full") {
        return @("/workspace/services", "/workspace/packages", "/workspace/shipfree", "/workspace/scripts")
    }

    return @(
        "/workspace/services/api/main.py",
        "/workspace/services/api/adapters/openmontage_adapter.py",
        "/workspace/services/api/adapters/composer_jobs_adapter.py",
        "/workspace/scripts/validation/run_e2e_harness.ps1"
    )
}

function Get-SemgrepConfigArgs {
    param(
        [string]$Mode
    )

    return @("--config", "auto")
}

function Invoke-ExternalWithTimeout {
    param(
        [string]$FilePath,
        [string[]]$Arguments,
        [int]$TimeoutSeconds,
        [string]$DisplayName
    )

    $stdoutPath = Join-Path $env:TEMP ("$DisplayName-stdout-{0}.log" -f ([guid]::NewGuid().ToString("N")))
    $stderrPath = Join-Path $env:TEMP ("$DisplayName-stderr-{0}.log" -f ([guid]::NewGuid().ToString("N")))

    try {
        $proc = Start-Process -FilePath $FilePath -ArgumentList $Arguments -PassThru -NoNewWindow -RedirectStandardOutput $stdoutPath -RedirectStandardError $stderrPath

        $timedOut = $false
        try {
            Wait-Process -Id $proc.Id -Timeout $TimeoutSeconds -ErrorAction Stop
        }
        catch [System.TimeoutException] {
            $timedOut = $true
        }

        if ($timedOut) {
            Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
            throw "$DisplayName timeout after $TimeoutSeconds seconds"
        }

        $proc.Refresh()
        $stdout = if (Test-Path $stdoutPath) { Get-Content $stdoutPath -Raw } else { "" }
        $stderr = if (Test-Path $stderrPath) { Get-Content $stderrPath -Raw } else { "" }
        $combined = (($stdout + "`n" + $stderr).Trim())

        if ($proc.ExitCode -ne 0) {
            if ([string]::IsNullOrWhiteSpace($combined)) {
                throw "$DisplayName failed with exit code $($proc.ExitCode)"
            }
            throw $combined
        }

        return $combined
    }
    finally {
        Remove-Item $stdoutPath -Force -ErrorAction SilentlyContinue
        Remove-Item $stderrPath -Force -ErrorAction SilentlyContinue
    }
}

function Invoke-WithTimeoutRetry {
    param(
        [string]$FilePath,
        [string[]]$Arguments,
        [int]$TimeoutSeconds,
        [string]$DisplayName
    )

    try {
        return Invoke-ExternalWithTimeout -FilePath $FilePath -Arguments $Arguments -TimeoutSeconds $TimeoutSeconds -DisplayName $DisplayName
    }
    catch {
        $message = $_.Exception.Message
        if ($message -notlike "*timeout after*") {
            throw
        }

        $retryTimeout = [int][Math]::Max($TimeoutSeconds + 60, [Math]::Ceiling($TimeoutSeconds * 1.5))
        Write-Host "RUN_CHECK_RETRY name=$DisplayName reason=timeout retry_timeout_seconds=$retryTimeout"
        return Invoke-ExternalWithTimeout -FilePath $FilePath -Arguments $Arguments -TimeoutSeconds $retryTimeout -DisplayName "${DisplayName}_retry"
    }
}

function Invoke-PlaywrightInContainer {
    param(
        [string]$BaseUrl,
        [string]$GrepPattern
    )

    $repoMount = "${repoRoot}:/workspace"
    docker run --rm --add-host=host.docker.internal:host-gateway -v $repoMount -w /workspace/shipfree -e "PLAYWRIGHT_BASE_URL=$BaseUrl" mcr.microsoft.com/playwright:v1.55.1-jammy /bin/bash -lc "npm install --no-audit --no-fund --legacy-peer-deps && npm run test:e2e:playwright -- --grep '$GrepPattern'"
}

function Invoke-ContractValidatorInContainer {
    param(
        [string]$ScriptPath
    )

    $repoMount = "${repoRoot}:/workspace"
    docker run --rm -v $repoMount -w /workspace/services/api studio-harness-api:latest python $ScriptPath
}

Run-Check -Name "docker_compose_up" -Action {
    docker compose up -d --build | Out-String
}

Run-Check -Name "security_semgrep" -Action {
    $hostScope = Get-SemgrepHostScope -Mode $SemgrepMode
    $containerScope = Get-SemgrepContainerScope -Mode $SemgrepMode
    $configArgs = Get-SemgrepConfigArgs -Mode $SemgrepMode
    $commonArgs = @("scan", "--error") + $configArgs

    $cmd = Get-Command semgrep -ErrorAction SilentlyContinue
    if ($null -ne $cmd) {
        Invoke-WithTimeoutRetry -FilePath "semgrep" -Arguments ($commonArgs + $hostScope) -TimeoutSeconds $SemgrepTimeoutSeconds -DisplayName "semgrep_host_scan"
        return
    }

    if (Test-ContainerRunning -Name "devtools-semgrep") {
        Invoke-WithTimeoutRetry -FilePath "docker" -Arguments (@("exec", "devtools-semgrep", "semgrep") + $commonArgs + $containerScope) -TimeoutSeconds $SemgrepTimeoutSeconds -DisplayName "semgrep_container_scan"
        return
    }

    throw "semgrep_not_found: install Semgrep locally or start devtools-semgrep container"
}

Run-Check -Name "security_trivy" -Action {
    $cmd = Get-Command trivy -ErrorAction SilentlyContinue
    if ($null -ne $cmd) {
        try {
            trivy image --severity CRITICAL,HIGH --exit-code 1 studio-harness-api:latest
            return
        }
        catch {
            trivy fs --severity CRITICAL,HIGH --exit-code 1 services/api
            return
        }
        return
    }

    if (Test-ContainerRunning -Name "devtools-trivy") {
        try {
            docker exec devtools-trivy trivy image --severity CRITICAL,HIGH --exit-code 1 studio-harness-api:latest
            return
        }
        catch {
            docker exec devtools-trivy trivy fs --severity CRITICAL,HIGH --exit-code 1 /workspace/services/api
            return
        }
        return
    }

    throw "trivy_not_found: install Trivy locally or start devtools-trivy container"
}

Run-Check -Name "security_gitleaks" -Action {
    if (-not $EnableSecretScan) {
        "skipped: use -EnableSecretScan to run gitleaks secret scan"
        return
    }

    $cmd = Get-Command gitleaks -ErrorAction SilentlyContinue
    if ($null -ne $cmd) {
        gitleaks detect --source . --no-banner --redact --exit-code 1
        return
    }

    if (Test-ContainerRunning -Name "devtools-gitleaks") {
        docker exec devtools-gitleaks gitleaks detect --source /workspace --no-banner --redact --exit-code 1
        return
    }

    throw "gitleaks_not_found: install gitleaks locally or start devtools-gitleaks container"
}

Run-Check -Name "api_health" -Action {
    curl.exe -s --retry 25 --retry-all-errors --retry-delay 1 http://127.0.0.1:18011/health
}

Run-Check -Name "playwright_shipfree_smoke" -Action {
    if (-not $EnablePlaywrightSmoke) {
        "skipped: use -EnablePlaywrightSmoke to run Playwright smoke check"
        return
    }

    Invoke-PlaywrightInContainer -BaseUrl "http://host.docker.internal:18011" -GrepPattern "health endpoint is available|intake endpoint returns run id|production endpoint returns ready metadata and checksum is stable"
}

Run-Check -Name "contract_story_manifest" -Action {
    Invoke-ContractValidatorInContainer -ScriptPath "tests/validate_story_manifest_contract.py"
}

Run-Check -Name "contract_transcript_normalization" -Action {
    Invoke-ContractValidatorInContainer -ScriptPath "tests/validate_transcript_normalization_contract.py"
}

Run-Check -Name "contract_headroom_compression" -Action {
    Invoke-ContractValidatorInContainer -ScriptPath "tests/validate_headroom_compression_contract.py"
}

Run-Check -Name "contract_archon_adapter" -Action {
    Invoke-ContractValidatorInContainer -ScriptPath "tests/validate_archon_adapter_contract.py"
}

Run-Check -Name "contract_openmontage_adapter" -Action {
    Invoke-ContractValidatorInContainer -ScriptPath "tests/validate_openmontage_adapter_contract.py"
}

Run-Check -Name "contract_openmontage_api_error_mapping" -Action {
    Invoke-ContractValidatorInContainer -ScriptPath "tests/validate_openmontage_api_error_mapping.py"
}

Run-Check -Name "contract_composer_jobs" -Action {
    Invoke-ContractValidatorInContainer -ScriptPath "tests/validate_composer_jobs_contract.py"
}

Run-Check -Name "api_intake_and_lifecycle" -Action {
    $transcriptObj = Get-Content services/api/tests/fixtures/transcript_uploaded_media.json -Raw | ConvertFrom-Json
    $payloadObj = @{
        story_id = "story_e2e_001"
        project_id = "project_shipfree_demo"
        manifest_version = "0.1.0"
        compression_enabled = $true
        transcript = $transcriptObj
    }

    $payload = $payloadObj | ConvertTo-Json -Depth 12 -Compress
    $intake = curl.exe -s -X POST http://127.0.0.1:18011/v1/intake/story -H "Content-Type: application/json" -d "$payload"
    $intakeObj = $intake | ConvertFrom-Json

    if (-not $intakeObj.run_id) {
        throw "missing run_id from intake response"
    }

    $s0 = curl.exe -s "http://127.0.0.1:18011/v1/runs/$($intakeObj.run_id)?simulate_elapsed_seconds=0" | ConvertFrom-Json
    $s2 = curl.exe -s "http://127.0.0.1:18011/v1/runs/$($intakeObj.run_id)?simulate_elapsed_seconds=2" | ConvertFrom-Json
    $s5 = curl.exe -s "http://127.0.0.1:18011/v1/runs/$($intakeObj.run_id)?simulate_elapsed_seconds=5" | ConvertFrom-Json

    if ($s0.status -ne "queued") { throw "expected queued at t=0" }
    if ($s2.status -ne "running") { throw "expected running at t=2" }
    if ($s5.status -ne "completed") { throw "expected completed at t=5" }
    if (-not $s5.compression_quality_guard_pass) { throw "compression quality guard did not pass" }

    "run_id=$($intakeObj.run_id); statuses=queued,running,completed"
}

Run-Check -Name "api_production_metadata" -Action {
    $manifestObj = Get-Content packages/story-manifest/examples/talking-head-minimal.json -Raw | ConvertFrom-Json
    $payload = @{ manifest = $manifestObj } | ConvertTo-Json -Depth 12 -Compress
    $respA = curl.exe -s -X POST http://127.0.0.1:18011/v1/production/talking-head -H "Content-Type: application/json" -d "$payload"
    $respB = curl.exe -s -X POST http://127.0.0.1:18011/v1/production/talking-head -H "Content-Type: application/json" -d "$payload"

    try {
        $objA = $respA | ConvertFrom-Json
    }
    catch {
        throw "failed_to_parse_production_response_A: $respA"
    }

    try {
        $objB = $respB | ConvertFrom-Json
    }
    catch {
        throw "failed_to_parse_production_response_B: $respB"
    }

    if (-not $objA.artifact_id) { throw "missing artifact_id" }
    if ($objA.status -ne "ready") { throw "expected status ready" }
    if ($objA.format -ne "mp4") { throw "expected format mp4" }

    if ($objA.checksum -ne $objB.checksum) { throw "expected stable checksum across repeated identical manifest submissions" }
    if ($objA.artifact_id -ne $objB.artifact_id) { throw "expected stable artifact_id across repeated identical manifest submissions" }
    if ($objA.duration_ms -ne $objB.duration_ms) { throw "expected stable duration_ms across repeated identical manifest submissions" }

    "artifact_id=$($objA.artifact_id); checksum_stable=true; status=$($objA.status); format=$($objA.format)"
}

$failedChecks = @($checks | Where-Object { -not $_.passed })
$allPass = $failedChecks.Count -eq 0
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$reportPath = Join-Path $repoRoot "artifacts\validation\e2e-report-$stamp.json"

$report = [PSCustomObject]@{
    generated_at = (Get-Date).ToUniversalTime().ToString("o")
    overall_pass = $allPass
    check_count = $checks.Count
    checks = $checks
}

$report | ConvertTo-Json -Depth 8 | Set-Content -Encoding UTF8 $reportPath
Write-Host "E2E_REPORT=$reportPath"

if (-not $allPass) {
    throw "One or more E2E checks failed"
}
