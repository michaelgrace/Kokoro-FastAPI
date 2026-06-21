param(
    [ValidateSet("init", "sync", "status", "explore", "query")]
    [string]$Action = "status",
    [string]$Text = "How does story intake move from API boundary to Archon orchestration and run status?"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

if ($Action -eq "init") {
    docker exec codegraph bash -lc "cd /workspace; codegraph init"
    exit $LASTEXITCODE
}

if ($Action -eq "status") {
    docker exec codegraph bash -lc "cd /workspace; codegraph status"
    exit $LASTEXITCODE
}

if ($Action -eq "sync") {
    docker exec codegraph bash -lc "cd /workspace; codegraph sync"
    exit $LASTEXITCODE
}

if ($Action -eq "explore") {
    docker exec codegraph bash -lc "cd /workspace; codegraph explore \"$Text\""
    exit $LASTEXITCODE
}

docker exec codegraph bash -lc "cd /workspace; codegraph query \"$Text\""