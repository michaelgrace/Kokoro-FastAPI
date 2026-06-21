param(
    [ValidateSet("version", "ui", "sync", "index", "refresh", "projects", "status", "logs")]
    [string]$Action = "status"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$containerRepoPath = "/workspace/monorepo-0"
$projectName = "workspace-" + [System.IO.Path]::GetFileName($containerRepoPath.TrimEnd('/'))
$dockerExe = "C:\Program Files\Docker\Docker\resources\bin\docker.exe"

function Sync-CodebaseMemoryWorkspace {
    $tempRoot = Join-Path $env:TEMP ("codebase-memory-mcp-sync-" + [guid]::NewGuid().ToString("N"))
    try {
        New-Item -ItemType Directory -Path $tempRoot | Out-Null
        $tempTar = Join-Path $tempRoot "repo.tar"
        $extractRoot = Join-Path $tempRoot "repo"
        New-Item -ItemType Directory -Path $extractRoot | Out-Null
        git -C $repoRoot archive --format=tar -o $tempTar HEAD
        tar -xf $tempTar -C $extractRoot
        & $dockerExe exec codebase-memory-mcp sh -lc "rm -rf $containerRepoPath && mkdir -p $containerRepoPath"
        & $dockerExe cp (Join-Path $extractRoot ".") "codebase-memory-mcp:${containerRepoPath}"
    }
    finally {
        if (Test-Path $tempRoot) {
            Remove-Item $tempRoot -Recurse -Force
        }
    }
}

function Invoke-CodebaseMemoryIndex {
    $tempPayload = Join-Path $env:TEMP ("codebase-memory-mcp-index-" + [guid]::NewGuid().ToString("N") + ".json")
    try {
        Set-Content -Path $tempPayload -Value ('{"repo_path":"' + $containerRepoPath + '"}') -NoNewline
        & $dockerExe cp $tempPayload codebase-memory-mcp:/tmp/codebase-memory-index.json
        & $dockerExe exec codebase-memory-mcp sh -lc 'payload=$(cat /tmp/codebase-memory-index.json); codebase-memory-mcp cli index_repository "$payload"'
    }
    finally {
        if (Test-Path $tempPayload) {
            Remove-Item $tempPayload -Force
        }
    }
}

if ($Action -eq "version") {
    & $dockerExe exec codebase-memory-mcp codebase-memory-mcp --version
    exit $LASTEXITCODE
}

if ($Action -eq "ui") {
    curl.exe -sS -o NUL -w "%{http_code}" http://localhost:9749/
    exit $LASTEXITCODE
}

if ($Action -eq "logs") {
    & $dockerExe logs --tail 200 codebase-memory-mcp
    exit $LASTEXITCODE
}

if ($Action -eq "sync") {
    Sync-CodebaseMemoryWorkspace
    exit $LASTEXITCODE
}

if ($Action -eq "index") {
    & $dockerExe exec codebase-memory-mcp sh -lc "test -d $containerRepoPath"
    if ($LASTEXITCODE -ne 0) {
        Sync-CodebaseMemoryWorkspace
    }

    Invoke-CodebaseMemoryIndex
    exit $LASTEXITCODE
}

if ($Action -eq "refresh") {
    Sync-CodebaseMemoryWorkspace
    Invoke-CodebaseMemoryIndex
    exit $LASTEXITCODE
}

if ($Action -eq "projects") {
    & $dockerExe exec codebase-memory-mcp codebase-memory-mcp cli list_projects
    exit $LASTEXITCODE
}

$tempPayload = Join-Path $env:TEMP ("codebase-memory-mcp-status-" + [guid]::NewGuid().ToString("N") + ".json")
try {
    Set-Content -Path $tempPayload -Value ('{"project":"' + $projectName + '"}') -NoNewline
    & $dockerExe cp $tempPayload codebase-memory-mcp:/tmp/codebase-memory-status.json
    & $dockerExe exec codebase-memory-mcp sh -lc 'payload=$(cat /tmp/codebase-memory-status.json); codebase-memory-mcp cli index_status "$payload"'
}
finally {
    if (Test-Path $tempPayload) {
        Remove-Item $tempPayload -Force
    }
}