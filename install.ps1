<#
.SYNOPSIS
    One-command installer for Mock Master (`mock-master`).
.DESCRIPTION
    Installs `mock-master` for Antigravity, Claude Code, Cursor, or Codex—globally or into a project.
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\install.ps1
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\install.ps1 -TargetHost antigravity -Scope global
#>
[CmdletBinding()]
param(
    [ValidateSet("antigravity", "claude", "cursor", "codex", "all")]
    [string]$TargetHost = "",

    [ValidateSet("global", "project")]
    [string]$Scope = "",

    [string]$ProjectPath = "",

    [switch]$Uninstall
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$SkillsSrc = Join-Path $RepoRoot "skills"
$PluginName = "mock-master"

if (-not (Test-Path (Join-Path $RepoRoot "plugin.json"))) {
    Write-Error "Could not find plugin.json next to install.ps1 ($RepoRoot)."
}

function Select-Interactive {
    Write-Host ""
    Write-Host "=== Mock Master Universal Interview Installer ===" -ForegroundColor Cyan
    Write-Host "1) Antigravity (Recommended)"
    Write-Host "2) Claude Code"
    Write-Host "3) Cursor"
    Write-Host "4) Codex"
    Write-Host "5) All of the above"
    $hostChoice = Read-Host "Choose your AI tool [1-5] (default: 1)"
    $script:TargetHost = switch ($hostChoice) {
        "2" { "claude" }
        "3" { "cursor" }
        "4" { "codex" }
        "5" { "all" }
        default { "antigravity" }
    }

    Write-Host ""
    Write-Host "Install scope:"
    Write-Host "1) Global (available in every workspace - Recommended)"
    Write-Host "2) Project only (inside one specific folder)"
    $scopeChoice = Read-Host "Choose scope [1-2] (default: 1)"
    $script:Scope = if ($scopeChoice -eq "2") { "project" } else { "global" }

    if ($script:Scope -eq "project" -and -not $script:ProjectPath) {
        $script:ProjectPath = Read-Host "Enter full path to your project folder"
    }
}

function Copy-DirClean([string]$Source, [string]$Destination) {
    if (Test-Path $Destination) {
        Remove-Item -LiteralPath $Destination -Recurse -Force
    }
    New-Item -ItemType Directory -Path $Destination -Force | Out-Null
    $skip = @(".git", "__pycache__", ".eval-results", ".pytest_cache", "_mock", "_mock-output")
    Get-ChildItem -LiteralPath $Source -Force | Where-Object { $skip -notcontains $_.Name } | ForEach-Object {
        Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $Destination $_.Name) -Recurse -Force
    }
}

function Install-SkillsList([string]$TargetSkillsRoot, [bool]$IsUninstall) {
    if (-not $IsUninstall -and -not (Test-Path $TargetSkillsRoot)) {
        New-Item -ItemType Directory -Path $TargetSkillsRoot -Force | Out-Null
    }
    $skillDirs = Get-ChildItem -LiteralPath $SkillsSrc -Directory
    foreach ($dir in $skillDirs) {
        $dest = Join-Path $TargetSkillsRoot $dir.Name
        if ($IsUninstall) {
            if (Test-Path $dest) { Remove-Item -LiteralPath $dest -Recurse -Force }
        } else {
            Copy-DirClean -Source $dir.FullName -Destination $dest
        }
    }
    return $skillDirs.Count
}

if (-not $TargetHost) {
    Select-Interactive
}
if (-not $Scope) {
    $Scope = "global"
}
if ($Scope -eq "project") {
    if (-not $ProjectPath) {
        $ProjectPath = (Get-Location).Path
    }
    if (-not (Test-Path $ProjectPath)) {
        Write-Error "ProjectPath does not exist: $ProjectPath"
    }
    $BaseHome = (Resolve-Path $ProjectPath).Path
} else {
    $BaseHome = $env:USERPROFILE
}

$hostsToRun = if ($TargetHost -eq "all") { @("antigravity", "claude", "cursor", "codex") } else { @($TargetHost) }

foreach ($h in $hostsToRun) {
    switch ($h) {
        "antigravity" {
            $dest = if ($Scope -eq "global") {
                Join-Path $BaseHome ".gemini\config\plugins\$PluginName"
            } else {
                Join-Path $BaseHome ".agents\plugins\$PluginName"
            }
            if ($Uninstall) {
                if (Test-Path $dest) { Remove-Item -LiteralPath $dest -Recurse -Force }
                Write-Host "[Antigravity] Removed $dest" -ForegroundColor Yellow
            } else {
                Copy-DirClean -Source $RepoRoot -Destination $dest
                Write-Host "[Antigravity] Installed plugin -> $dest" -ForegroundColor Green
            }
        }
        "claude" {
            $dest = Join-Path $BaseHome ".claude\skills"
            $cnt = Install-SkillsList -TargetSkillsRoot $dest -IsUninstall ([bool]$Uninstall)
            Write-Host "[Claude Code] $(if ($Uninstall) {'Removed'} else {'Installed'}) $cnt skills -> $dest" -ForegroundColor $(if ($Uninstall) {'Yellow'} else {'Green'})
        }
        "cursor" {
            $dest = Join-Path $BaseHome ".cursor\skills"
            $cnt = Install-SkillsList -TargetSkillsRoot $dest -IsUninstall ([bool]$Uninstall)
            Write-Host "[Cursor] $(if ($Uninstall) {'Removed'} else {'Installed'}) $cnt skills -> $dest" -ForegroundColor $(if ($Uninstall) {'Yellow'} else {'Green'})
        }
        "codex" {
            $dest = Join-Path $BaseHome ".codex\skills"
            $cnt = Install-SkillsList -TargetSkillsRoot $dest -IsUninstall ([bool]$Uninstall)
            Write-Host "[Codex] $(if ($Uninstall) {'Removed'} else {'Installed'}) $cnt skills -> $dest" -ForegroundColor $(if ($Uninstall) {'Yellow'} else {'Green'})
        }
    }
}

if (-not $Uninstall) {
    Write-Host ""
    if (Get-Command python -ErrorAction SilentlyContinue) {
        Write-Host "Python detected: live session timer, pause/resume & cross-session self-learning enabled." -ForegroundColor DarkGray
    } else {
        Write-Host "Note: Python 3.11+ not detected. Interactive interviews still work natively; install Python 3.11+ later for persistent timer & self-learning tracking." -ForegroundColor Yellow
    }
    Write-Host "Done! Restart or refresh your AI tool if /mock commands do not appear immediately." -ForegroundColor Cyan
}
