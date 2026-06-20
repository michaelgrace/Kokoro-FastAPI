param(
    [string]$AuthPath = "$HOME\.codex\auth.json",
    [string[]]$OutPaths = @(
        ".env.archon-harness",
        ".env.archon-devtools"
    ),
    [string]$OutPath
)

$ErrorActionPreference = 'Stop'

if (-not (Test-Path -LiteralPath $AuthPath)) {
    throw "Codex auth file not found at $AuthPath"
}

if ($PSBoundParameters.ContainsKey('OutPath')) {
    $OutPaths = @($OutPath)
}

$raw = Get-Content -LiteralPath $AuthPath -Raw
$json = $raw | ConvertFrom-Json

if (-not $json.tokens) {
    throw "Invalid auth.json: missing tokens object"
}

$idToken = [string]$json.tokens.id_token
$accessToken = [string]$json.tokens.access_token
$refreshToken = [string]$json.tokens.refresh_token
$accountId = [string]$json.tokens.account_id

if ([string]::IsNullOrWhiteSpace($idToken) -or
    [string]::IsNullOrWhiteSpace($accessToken) -or
    [string]::IsNullOrWhiteSpace($refreshToken) -or
    [string]::IsNullOrWhiteSpace($accountId)) {
    throw "Invalid auth.json: one or more required token fields are missing"
}

$lines = @(
    "CODEX_ID_TOKEN=$idToken",
    "CODEX_ACCESS_TOKEN=$accessToken",
    "CODEX_REFRESH_TOKEN=$refreshToken",
    "CODEX_ACCOUNT_ID=$accountId"
)

foreach ($targetPath in $OutPaths) {
    Set-Content -LiteralPath $targetPath -Value $lines -Encoding utf8
    Write-Output "Wrote Codex auth variables to $targetPath"
}
Write-Output "No token values were printed."
