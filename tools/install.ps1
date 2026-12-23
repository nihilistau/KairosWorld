# Installs Kairos-World in the folder above this one. Run install.bat, which calls this.
#   -Yes        answer yes to every question
#   -NoStart    don't open it at the end
#   -NoShortcut don't offer a desktop shortcut
# Nothing is installed outside this folder unless you say yes: Python and Node.js come from
# winget, and the shortcut goes on your desktop. To remove Kairos-World, delete this folder.
param([switch]$Yes, [switch]$NoStart, [switch]$NoShortcut)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $Root

function Say($text) { Write-Host $text }
function Step($text) { Write-Host ''; Write-Host $text -ForegroundColor Cyan }
function Stop-Here($text) { Write-Host ''; Write-Host $text -ForegroundColor Yellow; exit 1 }

function Ask($question) {
    if ($Yes) { return $true }
    $a = Read-Host "$question [Y/n]"
    return ($a -eq '' -or $a -match '^[Yy]')
}

# A program's exit code, with its messages left on the screen. Windows PowerShell turns anything a
# program writes to its error stream into a failure while the preference is Stop.
function Run($exe, [string[]]$list) {
    $old = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try { & $exe @list | Out-Host } finally { $ErrorActionPreference = $old }
    return $LASTEXITCODE
}

# The full path of a Python 3.11 or newer, or nothing. The Microsoft Store's stand-in for
# python.exe prints an advert and fails this check, so it is never picked.
function Find-Python {
    $tries = @()
    if (Get-Command py -ErrorAction SilentlyContinue) {
        foreach ($v in '-3.13', '-3.12', '-3.11', '-3') { $tries += , @('py', $v) }
    }
    foreach ($n in 'python', 'python3') {
        if (Get-Command $n -ErrorAction SilentlyContinue) { $tries += , @($n) }
    }
    foreach ($v in '313', '312', '311') {
        $p = Join-Path $env:LOCALAPPDATA "Programs\Python\Python$v\python.exe"
        if (Test-Path -LiteralPath $p) { $tries += , @($p) }
    }
    $ErrorActionPreference = 'Continue'
    foreach ($t in $tries) {
        $extra = @($t | Select-Object -Skip 1)
        $found = & $t[0] @extra -c "import sys; print(sys.executable if sys.version_info >= (3, 11) else '')" 2>$null
        if ($LASTEXITCODE -eq 0 -and $found -and (Test-Path -LiteralPath "$found")) { return "$found" }
    }
    return $null
}

# Programs installed a moment ago aren't on this window's PATH yet.
function Update-Path {
    $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
}

function Install-WithWinget($id, $name, $link) {
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
        Stop-Here "$name is needed. Get it from $link, then run install.bat again."
    }
    if (-not (Ask "$name is needed. Install it now with winget?")) {
        Stop-Here "Get $name from $link, then run install.bat again."
    }
    $null = Run 'winget' @('install', '--id', $id, '-e', '--source', 'winget', '--accept-package-agreements', '--accept-source-agreements')
    Update-Path
}

Say 'Kairos-World'
Say "Installing in $Root"

Step '1 of 3  Python'
$venv = Join-Path $Root '.venv\Scripts\python.exe'
if (Test-Path -LiteralPath $venv) {
    $null = & $venv -c "import sys" 2>$null
    if ($LASTEXITCODE -ne 0) {
        Stop-Here "The .venv folder here no longer works, usually because Python was removed or this folder was moved. Delete the .venv folder and run install.bat again. Your worlds are not in it."
    }
} else {
    $python = Find-Python
    if (-not $python) {
        Install-WithWinget 'Python.Python.3.13' 'Python' 'https://www.python.org/downloads/'
        $python = Find-Python
        if (-not $python) { Stop-Here 'Python was installed but cannot be found yet. Close this window and run install.bat again.' }
    }
    Say "Using $python"
    if ((Run $python @('-m', 'venv', '.venv')) -ne 0) { Stop-Here 'Could not make the .venv folder. Is this folder read-only?' }
}
if ((Run $venv @('-m', 'pip', 'install', '--disable-pip-version-check', '--quiet', '-e', '.')) -ne 0) {
    Stop-Here "Couldn't download the Python parts. Check your internet connection and run install.bat again."
}
Say 'Ready.'

Step '2 of 3  The interface'
if (Test-Path -LiteralPath (Join-Path $Root 'ui\dist\index.html')) {
    Say 'Ready.'
} else {
    # A release zip has it built already. A copy from git needs Node.js to build it, once.
    if (-not (Get-Command npm.cmd -ErrorAction SilentlyContinue)) {
        Install-WithWinget 'OpenJS.NodeJS.LTS' 'Node.js' 'https://nodejs.org'
        if (-not (Get-Command npm.cmd -ErrorAction SilentlyContinue)) { Stop-Here 'Node.js was installed but cannot be found yet. Close this window and run install.bat again.' }
    }
    Push-Location (Join-Path $Root 'ui')
    try {
        if ((Run 'npm.cmd' @('ci', '--no-fund', '--no-audit')) -ne 0) { Stop-Here "Couldn't download the interface's parts. Check your internet connection and run install.bat again." }
        if ((Run 'npm.cmd' @('run', 'build')) -ne 0) { Stop-Here 'The interface did not build. The messages above say why.' }
    } finally { Pop-Location }
}

Step '3 of 3  Shortcut'
if ($NoShortcut) {
    Say 'Skipped.'
} else {
    $link = Join-Path ([Environment]::GetFolderPath('Desktop')) 'Kairos-World.lnk'
    if (Test-Path -LiteralPath $link) {
        Say 'There is one on your desktop already.'
    } elseif (Ask 'Put a shortcut on your desktop?') {
        $s = (New-Object -ComObject WScript.Shell).CreateShortcut($link)
        $s.TargetPath = Join-Path $Root 'kworld.bat'
        $s.WorkingDirectory = $Root
        $s.WindowStyle = 7
        $s.IconLocation = Join-Path $Root 'ui\dist\kairos-world.ico'
        $s.Description = 'Open Kairos-World'
        $s.Save()
        Say 'Done.'
    }
}

Write-Host ''
Write-Host 'Installed.' -ForegroundColor Green
if ($NoStart) {
    Say 'Open it any time with kworld.bat.'
} else {
    Say 'Opening it in your browser. It lives in the new window: closing that window closes the world.'
    Start-Process -FilePath (Join-Path $Root 'kworld.bat') -WorkingDirectory $Root
}
exit 0
