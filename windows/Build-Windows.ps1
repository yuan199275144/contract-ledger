[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$BuildPython,
    [string]$OutputDir,
    [string]$PayloadDir,
    [switch]$AssembleOnly
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$cache = Join-Path $root '.build\cache'
if (!$OutputDir) { $OutputDir = Join-Path $root 'release' }
if (!$PayloadDir) { $PayloadDir = Join-Path $root ('.build\stage-' + [guid]::NewGuid().ToString('n')) }
$payload = [IO.Path]::GetFullPath($PayloadDir)
$null = New-Item -ItemType Directory -Force -Path $cache,$payload
$nupkg = Join-Path $cache 'webview2.1.0.4370.26.zip'
$sdk = Join-Path $cache 'webview2-sdk'
if (!(Test-Path -LiteralPath $nupkg)) {
    Invoke-WebRequest -Uri 'https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/1.0.4370.26/microsoft.web.webview2.1.0.4370.26.nupkg' -OutFile $nupkg
}
if ((Get-FileHash -LiteralPath $nupkg).Hash -ne '1C0DACAC84B70109B3FD42F90C53A0BA942ABC3A87590D7A4E0CCD86E4A06CF4') {
    throw "WebView2 SDK checksum mismatch: $nupkg"
}
if (!(Test-Path -LiteralPath "$sdk\lib\net462\Microsoft.Web.WebView2.Core.dll")) {
    Expand-Archive -LiteralPath $nupkg -DestinationPath $sdk -Force
}
if (!$AssembleOnly) {
    & $BuildPython "$PSScriptRoot\assemble.py" runtime $payload
    if ($LASTEXITCODE) { throw 'Python runtime assembly failed' }
    & $BuildPython -m pip install --only-binary=:all: --no-compile --disable-pip-version-check --target "$payload\runtime\Lib\site-packages" -r "$root\repo\backend\requirements.txt" -c "$PSScriptRoot\python-constraints.txt"
    if ($LASTEXITCODE) { throw 'Python dependency installation failed' }
    Push-Location (Join-Path $root 'repo\frontend')
    try {
        & npm.cmd ci --no-audit --no-fund
        if ($LASTEXITCODE) { throw 'npm ci failed' }
        & npm.cmd run build
        if ($LASTEXITCODE) { throw 'Vue compilation failed' }
    } finally { Pop-Location }
}
& $BuildPython "$PSScriptRoot\assemble.py" app $payload --sdk $sdk
if ($LASTEXITCODE) { throw 'Application assembly failed' }
$startupArchive = Join-Path $payload ('startup-' + [guid]::NewGuid().ToString('n') + '.tmp')
try {
    & "$payload\runtime\python.exe" -B "$PSScriptRoot\prepare_startup_cache.py" $startupArchive
    if ($LASTEXITCODE) { throw 'Desktop startup cache build failed' }
    Move-Item -LiteralPath $startupArchive -Destination (Join-Path $payload 'runtime\python312.zip') -Force
} finally {
    if (Test-Path -LiteralPath $startupArchive) { Remove-Item -LiteralPath $startupArchive }
}
$compiler = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
& $compiler /nologo /optimize+ /target:winexe /platform:x64 /codepage:65001 "/out:$payload\ContractLedger.exe" "/win32icon:$PSScriptRoot\Ledger.ico" /r:System.Windows.Forms.dll /r:System.Drawing.dll /r:System.dll "/r:$payload\Microsoft.Web.WebView2.Core.dll" "/r:$payload\Microsoft.Web.WebView2.WinForms.dll" "$PSScriptRoot\Desktop.cs"
if ($LASTEXITCODE) { throw 'Desktop launcher build failed' }
$priorDataDir = $env:CONTRACT_LEDGER_DATA_DIR
try {
    $env:CONTRACT_LEDGER_DATA_DIR = Join-Path $cache 'import-check'
    & "$payload\runtime\python.exe" -B -c "from main import app; import uvicorn, sqlite3; print(app.title, sqlite3.sqlite_version)"
    if ($LASTEXITCODE) { throw 'Offline runtime import failed' }
} finally { $env:CONTRACT_LEDGER_DATA_DIR = $priorDataDir }
& "$PSScriptRoot\installer\Build-Installer.ps1" -PayloadDir $payload -OutputDir $OutputDir
