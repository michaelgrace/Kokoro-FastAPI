param()

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
Push-Location $repoRoot

try {
    $failures = New-Object System.Collections.Generic.List[string]

    $submoduleLines = @(git submodule status --recursive)
    foreach ($line in $submoduleLines) {
        if ([string]::IsNullOrWhiteSpace($line)) {
            continue
        }

        $prefix = $line.Substring(0, 1)
        if ($prefix -eq "-") {
            $failures.Add("Submodule not initialized: $line")
        }
        elseif ($prefix -eq "+") {
            $failures.Add("Submodule checked out at unexpected commit: $line")
        }
    }

    $submodules = @()
    $configLines = @(git config --file .gitmodules --get-regexp path 2>$null)
    foreach ($line in $configLines) {
        $parts = $line -split "\s+", 2
        if ($parts.Count -eq 2 -and -not [string]::IsNullOrWhiteSpace($parts[1])) {
            $submodules += $parts[1].Trim()
        }
    }

    foreach ($submodule in $submodules) {
        $worktreeStatus = @(git -C $submodule status --porcelain)
        if ($worktreeStatus.Count -gt 0) {
            $failures.Add("Submodule has local edits: $submodule")
        }

        $stashEntries = @(git -C $submodule stash list)
        if ($stashEntries.Count -gt 0) {
            $failures.Add("Submodule has stash entries: $submodule")
        }
    }

    if ($failures.Count -gt 0) {
        Write-Host "SUBMODULE_PREFLIGHT_FAILED" -ForegroundColor Red
        foreach ($failure in $failures) {
            Write-Host "- $failure"
        }
        exit 1
    }

    Write-Host "SUBMODULE_PREFLIGHT_OK" -ForegroundColor Green
}
finally {
    Pop-Location
}