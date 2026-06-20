param(
  [Parameter(Mandatory=$true)]
  [string]$Repo,
  [string]$InputFile = "docs/PLANNING/github_issues_piv.ndjson",
  [switch]$DryRun
)

# Requires: gh auth login
if (-not (Get-Command gh -ErrorAction SilentlyContinue)) {
  Write-Error "GitHub CLI (gh) is required."
  exit 1
}

if (-not (Test-Path $InputFile)) {
  Write-Error "Input file not found: $InputFile"
  exit 1
}

Get-Content $InputFile | ForEach-Object {
  if ([string]::IsNullOrWhiteSpace($_)) { return }
  $item = $_ | ConvertFrom-Json

  $body = $item.body
  $title = $item.title
  $labels = ($item.labels -join ",")

  if ($DryRun) {
    Write-Host "[DRYRUN] $title"
    return
  }

  $args = @("issue","create","--repo",$Repo,"--title",$title,"--body",$body)
  if ($labels) { $args += @("--label",$labels) }
  if ($item.milestone) { $args += @("--milestone",$item.milestone) }

  gh @args | Out-Host
}
