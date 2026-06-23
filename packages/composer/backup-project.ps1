#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Package-level backup wrapper (delegates to centralized script).

.DESCRIPTION
    Quick backup of current package using monorepo's centralized backup script.
    This wrapper exists in each package for convenience but uses the
    centralized logic in scripts\backup.ps1.

.PARAMETER Note
    Optional note to append to backup folder name.

.EXAMPLE
    # Quick backup with interactive note
    .\backup-project.ps1
    
.EXAMPLE
    # Backup with predefined note
    .\backup-project.ps1 -Note "before-refactor"
#>

param(
    [string]$Note = ""
)

# Detect package name from current directory
$packageName = Split-Path -Leaf $PSScriptRoot

# Find monorepo root (two levels up from packages/X/)
$monorepoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)

# Path to centralized backup script
$centralizedScript = Join-Path $monorepoRoot "scripts\backup.ps1"

if (!(Test-Path $centralizedScript)) {
    Write-Host "Error: Centralized backup script not found at: $centralizedScript" -ForegroundColor Red
    Write-Host "Please ensure scripts\backup.ps1 exists in monorepo root." -ForegroundColor Yellow
    exit 1
}

# Call centralized script with current package
Write-Host "📦 Backing up package: $packageName" -ForegroundColor Cyan
Write-Host ""

if ($Note -ne "") {
    & $centralizedScript -Target $packageName -Note $Note
} else {
    & $centralizedScript -Target $packageName
}
