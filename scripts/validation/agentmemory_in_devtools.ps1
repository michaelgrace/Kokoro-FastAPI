param(
    [ValidateSet("health", "livez", "status", "logs")]
    [string]$Action = "status"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$baseUrl = "http://localhost:3911/agentmemory"

function Get-AgentMemoryAuthHeader {
    $secret = (docker exec agentmemory bash -lc "cat /data/.hmac").Trim()
    if ([string]::IsNullOrWhiteSpace($secret)) {
        throw "AgentMemory secret was empty."
    }

    return @{ Authorization = "Bearer $secret" }
}

if ($Action -eq "health") {
    $headers = Get-AgentMemoryAuthHeader
    $authHeader = $headers.Authorization
    curl.exe -fsS -H "Authorization: $authHeader" "$baseUrl/health"
    exit $LASTEXITCODE
}

if ($Action -eq "livez") {
    curl.exe -fsS "$baseUrl/livez"
    exit $LASTEXITCODE
}

if ($Action -eq "logs") {
    docker logs --tail 200 agentmemory
    exit $LASTEXITCODE
}

docker exec agentmemory bash -lc "agentmemory status"