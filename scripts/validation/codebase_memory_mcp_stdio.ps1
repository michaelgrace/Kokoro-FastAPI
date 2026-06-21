Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$dockerExe = "C:\Program Files\Docker\Docker\resources\bin\docker.exe"
$containerName = "codebase-memory-mcp"

if (-not (Test-Path $dockerExe)) {
    Write-Error "Docker CLI not found at $dockerExe"
}

$running = & $dockerExe inspect -f "{{.State.Running}}" $containerName 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Error "Container '$containerName' was not found. Start the devtools stack first."
}

if (($running | Out-String).Trim() -ne "true") {
    & $dockerExe start $containerName | Out-Null
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Container '$containerName' is not running and could not be started."
    }
}

& $dockerExe exec -i $containerName codebase-memory-mcp @args
exit $LASTEXITCODE