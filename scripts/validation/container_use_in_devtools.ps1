param(
    [ValidateSet("logs", "sync", "health")]
    [string]$Action = "health"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$containerRepoPath = "/workspace/monorepo-0"
$dockerExe = "C:\Program Files\Docker\Docker\resources\bin\docker.exe"

function Sync-ContainerUseWorkspace {
    $tempRoot = Join-Path $env:TEMP ("container-use-sync-" + [guid]::NewGuid().ToString("N"))
    try {
        New-Item -ItemType Directory -Path $tempRoot | Out-Null
        $cloneRoot = Join-Path $tempRoot "repo"
        git clone --no-hardlinks --quiet $repoRoot $cloneRoot
        & $dockerExe exec container-use sh -lc "mkdir -p $containerRepoPath && find $containerRepoPath -mindepth 1 -maxdepth 1 -exec rm -rf {} +"
        & $dockerExe cp (Join-Path $cloneRoot ".") "container-use:${containerRepoPath}"
    }
    finally {
        if (Test-Path $tempRoot) {
            Remove-Item $tempRoot -Recurse -Force
        }
    }
}

if ($Action -eq "logs") {
    & $dockerExe logs --tail 200 container-use
    exit $LASTEXITCODE
}

if ($Action -eq "sync") {
    Sync-ContainerUseWorkspace
    exit $LASTEXITCODE
}

curl.exe -fsS http://localhost:3810/healthz | Write-Output