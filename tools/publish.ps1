<#
.SYNOPSIS
Publishes a new version: creates a fixed tag (v1.2.3) and moves the major tag (v1)
that client workflows use, both at the current commit of origin/main.
PowerShell version of publish.sh. Works in Windows PowerShell 5.1 and PowerShell 7.

.PARAMETER Version
patch  compatible bug fix (default)   v1.0.0 -> v1.0.1
minor  compatible new feature         v1.0.1 -> v1.1.0
major  breaking change                v1.1.0 -> v2.0.0
X.Y.Z  an exact version

.PARAMETER DryRun
Show what would happen, change nothing (-n).

.PARAMETER Yes
Do not ask for confirmation (-y).

.PARAMETER Test
Run the tests first. Needs requirements-test.txt installed (-t).

.EXAMPLE
.\tools\publish.ps1 -DryRun

.EXAMPLE
.\tools\publish.ps1 minor -Yes
#>
[CmdletBinding()]
param(
    [Parameter(Position = 0)][string]$Version = 'patch',
    [Alias('n')][switch]$DryRun,
    [Alias('y')][switch]$Yes,
    [Alias('t')][switch]$Test,
    [Alias('h')][switch]$Help
)

$ErrorActionPreference = 'Stop'

function Show-Usage {
    @'
Usage: tools\publish.ps1 [patch|minor|major|X.Y.Z] [options]

  patch   compatible bug fix (default)   v1.0.0 -> v1.0.1
  minor   compatible new feature         v1.0.1 -> v1.1.0
  major   breaking change                v1.1.0 -> v2.0.0
  X.Y.Z   an exact version

Options:
  -DryRun (-n)   show what would happen, change nothing
  -Yes (-y)      do not ask for confirmation
  -Test (-t)     run the tests first (needs requirements-test.txt installed)
  -Help (-h)     show this help
'@
}

function Stop-Script([string]$Message) {
    [Console]::Error.WriteLine("Error: $Message")
    exit 1
}

# Runs git and returns its output lines. Git writes progress to stderr, which
# Windows PowerShell 5.1 would treat as an error, so success is judged by the
# exit code alone. Pass git's arguments as one list. -AllowFailure returns
# instead of throwing; the exit code is then in $script:GitExit.
function Invoke-Git {
    param([string[]]$GitArgs, [switch]$AllowFailure)
    $previous = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try { $output = & git @GitArgs 2>$null } finally { $ErrorActionPreference = $previous }
    if ($LASTEXITCODE -ne 0 -and -not $AllowFailure) { throw "git $($GitArgs -join ' ') failed." }
    $script:GitExit = $LASTEXITCODE
    return @($output | Where-Object { $_ -ne $null })
}

if ($Help) { Show-Usage; exit 0 }

$semver = '^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$'
$bump = $Version.ToLowerInvariant()
if ($bump -notin @('patch', 'minor', 'major')) {
    $bump = $Version -replace '^v', ''
    if ($bump -notmatch $semver) {
        [Console]::Error.WriteLine((Show-Usage))
        Stop-Script "unknown argument '$Version'"
    }
}

if (-not (Get-Command git -ErrorAction SilentlyContinue)) { Stop-Script 'git is not installed or not on PATH' }
$top = @(Invoke-Git @('rev-parse', '--show-toplevel') -AllowFailure)
if ($script:GitExit -ne 0 -or -not $top) { Stop-Script 'not inside a git repository' }
Set-Location -LiteralPath $top[0]

# Only publish exactly what is on origin/main.
$branch = @(Invoke-Git @('symbolic-ref', '--short', '-q', 'HEAD') -AllowFailure)[0]
if ($branch -ne 'main') { Stop-Script 'switch to the main branch first' }
if (Invoke-Git @('status', '--porcelain')) { Stop-Script 'you have uncommitted or untracked files' }
Invoke-Git @('fetch', '--quiet', 'origin', 'main') | Out-Null
if (@(Invoke-Git @('rev-parse', 'HEAD'))[0] -ne @(Invoke-Git @('rev-parse', 'FETCH_HEAD'))[0]) {
    Stop-Script 'main differs from origin/main. Pull (the Tests workflow commits badges) or push first.'
}

# The remote's tags are the truth: a stale local tag must not pick the version.
$remoteTags = @(Invoke-Git @('ls-remote', '--tags', '--refs', 'origin') | ForEach-Object { ($_ -split "`t")[1] -replace '^refs/tags/', '' })
$releaseTags = @($remoteTags | Where-Object { $_ -match '^v\d+\.\d+\.\d+$' })
$latest = $null
if ($releaseTags.Count -gt 0) {
    $latest = ($releaseTags | ForEach-Object { [version]($_ -replace '^v', '') } | Sort-Object | Select-Object -Last 1).ToString()
}

if ($bump -in @('patch', 'minor', 'major')) {
    if (-not $latest) {
        $next = '1.0.0'
    } else {
        $parts = $latest.Split('.') | ForEach-Object { [int]$_ }
        switch ($bump) {
            'patch' { $next = "$($parts[0]).$($parts[1]).$($parts[2] + 1)" }
            'minor' { $next = "$($parts[0]).$($parts[1] + 1).0" }
            'major' { $next = "$($parts[0] + 1).0.0" }
        }
    }
} else {
    $next = $bump
}
$tag = "v$next"
$majorTag = "v$($next.Split('.')[0])"

if ($remoteTags -contains $tag) { Stop-Script "$tag already exists. Version tags are never moved." }
# The major tag must not go backwards to an older version.
$inMajor = @($remoteTags + $tag | Where-Object { $_ -match "^$([regex]::Escape($majorTag))\.\d+\.\d+$" })
$newestInMajor = ($inMajor | ForEach-Object { [version]($_ -replace '^v', '') } | Sort-Object | Select-Object -Last 1).ToString()
if ("v$newestInMajor" -ne $tag) { Stop-Script "$tag is older than v$newestInMajor, so $majorTag would move backwards" }

$latestText = if ($latest) { "v$latest" } else { 'none' }
Write-Output "Latest version: $latestText"
Write-Output "New version:    $tag"
Write-Output "Moves:          $majorTag"
Write-Output "Commit:         $(@(Invoke-Git @('log', '-1', '--format=%h %s'))[0])"
if ($latest -and $latest.Split('.')[0] -ne $next.Split('.')[0]) {
    Write-Output "Note: clients stay on v$($latest.Split('.')[0]) until they change their workflows to @$majorTag."
}

if ($Test) {
    Write-Output 'Running tests...'
    $python = @('python3', 'python', 'py') | Where-Object { Get-Command $_ -ErrorAction SilentlyContinue } | Select-Object -First 1
    if (-not $python) { Stop-Script 'Python was not found, so the tests cannot run; nothing was published' }
    & $python -m pytest -q -o addopts= -p no:cacheprovider
    if ($LASTEXITCODE -ne 0) { Stop-Script 'tests failed; nothing was published' }
    if (Invoke-Git @('status', '--porcelain')) { Stop-Script 'the tests changed files; nothing was published' }
}

if ($DryRun) {
    Write-Output 'Dry run: nothing was tagged or pushed.'
    exit 0
}
if (-not $Yes) {
    $answer = Read-Host "Publish $tag? [y/N]"
    if ($answer -notmatch '^[Yy]$') { Stop-Script 'cancelled' }
}

# -f only replaces an unpushed local leftover
Invoke-Git @('tag', '-f', '-a', $tag, '-m', "Release $tag") | Out-Null
Invoke-Git @('tag', '-f', $majorTag) | Out-Null
# Both tags update together or not at all. Only the major tag may be overwritten.
Invoke-Git @('push', '--quiet', '--atomic', 'origin', "refs/tags/$tag", "+refs/tags/$majorTag") -AllowFailure | Out-Null
if ($script:GitExit -ne 0) {
    Invoke-Git @('tag', '-d', $tag) -AllowFailure | Out-Null
    Invoke-Git @('fetch', '--quiet', '--force', 'origin', "refs/tags/${majorTag}:refs/tags/$majorTag") -AllowFailure | Out-Null
    if ($script:GitExit -ne 0) { Invoke-Git @('tag', '-d', $majorTag) -AllowFailure | Out-Null }
    Stop-Script 'push failed; nothing was published'
}

$remoteUrl = @(Invoke-Git @('remote', 'get-url', 'origin'))[0] -replace '^git@github\.com:', 'https://github.com/' -replace '\.git$', ''
Write-Output "Published $tag and moved $majorTag."
Write-Output 'To list it on the Marketplace, draft a release from the tag and tick the Marketplace box:'
Write-Output "  $remoteUrl/releases/new?tag=$tag"
