# Installs any missing prerequisites (Git, Python 3.10+) with winget, then runs
# install_shell.py. Works in Windows PowerShell 5.1 and PowerShell 7.
#
#   powershell -ExecutionPolicy Bypass -File .\install_shell.ps1 [career-folder]
param (
    [string]$Folder
)

function Test-Git {
    [bool](Get-Command git -CommandType Application -ErrorAction SilentlyContinue)
}

# Returns the path of a usable interpreter, or nothing. Candidates are run, not
# just looked up, because of the Microsoft Store "python" stub.
function Find-Python {
    $check = 'import sys, venv, ensurepip; print(sys.executable); sys.exit(sys.version_info < (3, 10))'
    foreach ($name in 'py', 'python', 'python3') {
        if (-not (Get-Command $name -CommandType Application -ErrorAction SilentlyContinue)) { continue }
        $options = @()
        if ($name -eq 'py') { $options = @('-3') }
        $found = & $name @options -c $check 2>$null
        if ($LASTEXITCODE -eq 0 -and $found) { return "$found".Trim() }
    }
}

function Install-Package([string]$Id) {
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
        throw "winget is not available. Install 'App Installer' from the Microsoft Store, or install $Id yourself, then run this again."
    }
    Write-Host "Installing $Id with winget..." -ForegroundColor Yellow
    winget install --id $Id --exact --source winget --accept-package-agreements --accept-source-agreements
    if ($LASTEXITCODE -ne 0) { throw "winget could not install $Id (exit code $LASTEXITCODE)." }

    # Pick up the new PATH entries without losing this session's own.
    $env:Path = @(
        $env:Path
        [Environment]::GetEnvironmentVariable('Path', 'Machine')
        [Environment]::GetEnvironmentVariable('Path', 'User')
    ) -join [IO.Path]::PathSeparator
}

if (-not (Test-Git)) { Install-Package 'Git.Git' }
if (-not (Find-Python)) { Install-Package 'Python.Python.3.13' }

if (-not (Test-Git)) { throw 'Git was installed but is not on PATH yet. Open a new terminal and run this again.' }
$python = Find-Python
if (-not $python) { throw 'No Python 3.10+ was found. Open a new terminal and run this again.' }

$arguments = @(Join-Path $PSScriptRoot 'install_shell.py')
if ($Folder) { $arguments += $Folder }
& $python @arguments
exit $LASTEXITCODE
