<#
.SYNOPSIS
Copy-install Iranti's skill into an agent's skills directory (Windows).

.DESCRIPTION
This is the fallback install. On Claude Code the plugin install is better,
because it also gives you the slash commands and it updates in place:

    /plugin marketplace add akinsanmi60/iranti
    /plugin install iranti@iranti-skills

The slash commands are a Claude Code plugin feature and are NOT part of a copy
install. On a copy install, ask in plain English instead — the skill loads by
its description.

.EXAMPLE
./scripts/install.ps1                 # install for Claude Code
./scripts/install.ps1 -All            # install for every known agent
./scripts/install.ps1 -Path D:\skills # install into D:\skills\iranti
./scripts/install.ps1 -List           # show the paths and whether they exist
./scripts/install.ps1 -Uninstall      # remove what this script installed
#>
[CmdletBinding()]
param(
    [switch]$All,
    [switch]$List,
    [switch]$Uninstall,
    [switch]$DryRun,
    [string]$Path
)

$ErrorActionPreference = 'Stop'

$src = Join-Path (Split-Path -Parent $PSScriptRoot) 'skills\iranti'
if (-not (Test-Path (Join-Path $src 'SKILL.md'))) {
    throw "cannot find $src\SKILL.md - run this from the clone"
}

# See INSTALL.md for where each path comes from. Codex honours $env:CODEX_HOME.
$home_ = $env:USERPROFILE
$codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $home_ '.codex' }
$agents = @(
    [pscustomobject]@{ Name = 'claude';   Dir = Join-Path $home_     '.claude\skills';  Confidence = 'verified' }
    [pscustomobject]@{ Name = 'opencode'; Dir = Join-Path $home_     '.agents\skills';  Confidence = 'OpenCode docs' }
    [pscustomobject]@{ Name = 'codex';    Dir = Join-Path $codexHome 'skills';          Confidence = 'guides + local' }
    [pscustomobject]@{ Name = 'hermes';   Dir = Join-Path $home_     '.hermes\skills';  Confidence = 'community guides' }
)

function Install-Here([string]$dir) {
    $dest = Join-Path $dir 'iranti'
    if ($DryRun) { Write-Output "would copy  $src  ->  $dest"; return }
    if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
    if (Test-Path $dest) { Remove-Item $dest -Recurse -Force }
    Copy-Item $src $dest -Recurse
    Write-Output "installed   $dest"
}

function Remove-Here([string]$dir) {
    $dest = Join-Path $dir 'iranti'
    if (-not (Test-Path $dest)) { return }
    if ($DryRun) { Write-Output "would remove $dest"; return }
    Remove-Item $dest -Recurse -Force
    Write-Output "removed     $dest"
}

if ($List) {
    Write-Output "source: $src"
    $agents | ForEach-Object {
        $status = if (Test-Path (Join-Path $_.Dir 'iranti')) { 'installed' }
                  elseif (Test-Path $_.Dir)                  { 'dir exists' }
                  else                                       { 'not present' }
        [pscustomobject]@{ Name = $_.Name; Directory = $_.Dir; Confidence = $_.Confidence; Status = $status }
    } | Format-Table -AutoSize
    Write-Output "Any other agent that loads Agent Skills: -Path <its skills dir>"
    Write-Output "Where each path comes from, and how sure we are: INSTALL.md"
    return
}

if ($Path)           { Install-Here $Path }
elseif ($All)        { $agents | ForEach-Object { Install-Here $_.Dir } }
elseif ($Uninstall)  { $agents | ForEach-Object { Remove-Here  $_.Dir } }
else                 { Install-Here $agents[0].Dir }

if (-not $DryRun) {
    Write-Output ''
    Write-Output 'The skill is installed. The slash commands (/iranti:hunt and the rest) are'
    Write-Output 'Claude Code plugin features and are NOT part of a copy install - on a copy'
    Write-Output 'install, ask in plain English instead and the skill loads by description.'
}
