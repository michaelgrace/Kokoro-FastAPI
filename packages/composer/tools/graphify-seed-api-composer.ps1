param(
    [string]$Backend = "claude",
    [string]$Model = "claude-haiku-4-5-20251001",
    [int]$MaxConcurrency = 1,
    [int]$TokenBudget = 40000,
    [string]$Query = "what connects the knowledge base ingestion pipeline to content generation?",
    [string]$StageRoot = "$env:TEMP\composer-graphify-stage"
)

$ErrorActionPreference = "Stop"

$repoRoot = Resolve-Path (Join-Path $PSScriptRoot "..\..\..")
$packageRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$stagePackageRoot = Join-Path $StageRoot "composer"

Write-Host "[graphify] repo root: $repoRoot"
Write-Host "[graphify] package root: $packageRoot"

if (Test-Path $StageRoot) {
    Remove-Item $StageRoot -Recurse -Force
}

New-Item -ItemType Directory -Path $stagePackageRoot -Force | Out-Null

$robocopyArgs = @(
    $packageRoot,
    $stagePackageRoot,
    "/MIR",
    "/XD", ".git", "node_modules", "__pycache__", ".pytest_cache", "uploads", "data",
           "srt-raw", "captions", "bundle", "graphify-out", "yt_dlp", ".vscode",
    "/XF", "*.pyc", "*.pyo", ".env",
    "/NFL",
    "/NDL",
    "/NJH",
    "/NJS",
    "/NP"
)

Write-Host "[graphify] staging clean corpus with robocopy"
& robocopy @robocopyArgs | Out-Null
$robocopyExit = $LASTEXITCODE
if ($robocopyExit -ge 8) {
    throw "robocopy failed with exit code $robocopyExit"
}

Push-Location $repoRoot
try {
    Write-Host "[graphify] ensuring g-api-composer container is running"
    docker compose --profile composer up -d g-api-composer
    if ($LASTEXITCODE -ne 0) {
        throw "docker compose up failed"
    }

    Write-Host "[graphify] clearing old staged corpus inside container"
    docker exec g-api-composer sh -lc 'rm -rf /workspace/packages/composer'
    if ($LASTEXITCODE -ne 0) {
        throw "failed to clear prior container corpus"
    }

    Write-Host "[graphify] copying staged corpus into container"
    docker cp $stagePackageRoot g-api-composer:/workspace/packages/composer
    if ($LASTEXITCODE -ne 0) {
        throw "docker cp failed"
    }

    Write-Host "[graphify] extracting graph via $Backend ($Model)"
    docker exec -w /workspace g-api-composer sh -lc "graphify extract /workspace/packages/composer --backend $Backend --model '$Model' --token-budget $TokenBudget --max-concurrency $MaxConcurrency --no-viz"
    if ($LASTEXITCODE -ne 0) {
        throw "graphify extract failed"
    }

    $hostGraphifyOut = Join-Path $packageRoot "graphify-out"
    if (Test-Path $hostGraphifyOut) {
        Remove-Item $hostGraphifyOut -Recurse -Force
    }

    Write-Host "[graphify] copying graphify-out back to workspace"
    docker cp g-api-composer:/workspace/packages/composer/graphify-out $packageRoot
    if ($LASTEXITCODE -ne 0) {
        throw "failed to copy graphify-out back to workspace"
    }

    Write-Host "[graphify] querying graph"
    docker exec -w /workspace g-api-composer sh -lc "graphify query '$Query' --graph /workspace/packages/composer/graphify-out/graph.json"
    if ($LASTEXITCODE -ne 0) {
        throw "graphify query failed"
    }
}
finally {
    Pop-Location
}

Write-Host "[graphify] complete"
