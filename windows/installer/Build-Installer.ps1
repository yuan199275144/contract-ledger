#requires -Version 5.1
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$PayloadDir,
    [Parameter(Mandatory)][string]$OutputDir,
    [ValidatePattern('^\d+\.\d+\.\d+(\.\d+)?$')][string]$Version = '1.1.0.1',
    [string]$IsccPath
)

$ErrorActionPreference = 'Stop'
$payload = (Get-Item -LiteralPath $PayloadDir).FullName.TrimEnd('\')
$output = [IO.Path]::GetFullPath($ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputDir)).TrimEnd('\')
if ($output -eq $payload -or $output.StartsWith($payload + '\', [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Choose an output directory outside the application payload.'
}
if (-not (Test-Path -LiteralPath (Join-Path $payload 'ContractLedger.exe') -PathType Leaf)) {
    throw "Missing ContractLedger.exe in $payload"
}
foreach ($directory in 'app', 'runtime') {
    if (-not (Test-Path -LiteralPath (Join-Path $payload $directory) -PathType Container)) {
        throw "Missing $directory directory in $payload"
    }
}

$toolsRoot = Join-Path $env:LOCALAPPDATA 'ContractLedger-BuildTools\InnoSetup-6.7.3'
if (-not $IsccPath) {
    # Pinned upstream release. SHA-256 is also published in Microsoft's winget manifest.
    $compilerDir = Join-Path $toolsRoot 'compiler'
    $IsccPath = Join-Path $compilerDir 'ISCC.exe'
    if (-not (Test-Path -LiteralPath $IsccPath -PathType Leaf)) {
        [void][IO.Directory]::CreateDirectory($toolsRoot)
        $download = Join-Path $toolsRoot 'innosetup-6.7.3.exe'
        $expected = '9c73c3bae7ed48d44112a0f48e66742c00090bdb5bef71d9d3c056c66e97b732'
        if (-not (Test-Path -LiteralPath $download -PathType Leaf) -or (Get-FileHash -LiteralPath $download).Hash -ne $expected) {
            $url = 'https://github.com/jrsoftware/issrc/releases/download/is-6_7_3/innosetup-6.7.3.exe'
            Invoke-WebRequest -Uri $url -UseBasicParsing -OutFile $download
        }
        if ((Get-FileHash -LiteralPath $download).Hash -ne $expected) {
            throw 'Compiler download did not match the expected SHA-256.'
        }
        $arguments = @('/PORTABLE=1', '/CURRENTUSER', '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/NOICONS', '/SP-', ('/DIR="{0}"' -f $compilerDir))
        $setup = Start-Process -FilePath $download -ArgumentList $arguments -Wait -PassThru -WindowStyle Hidden
        if ($setup.ExitCode -ne 0) { throw "Compiler setup exited with code $($setup.ExitCode)" }
    }
}

$compiler = (Get-Item -LiteralPath $IsccPath).FullName
$language = Join-Path (Split-Path -Parent $compiler) 'Languages\ChineseSimplified.isl'
if (-not (Test-Path -LiteralPath $language -PathType Leaf)) {
    # The official 6.5+ translation was included in newer compiler packages.
    [void][IO.Directory]::CreateDirectory($toolsRoot)
    $language = Join-Path $toolsRoot 'ChineseSimplified.isl'
    $languageHash = 'e0b0b350e2245f3c5e65586dfe43d574f6e7f06f2261149aba284954b3fc9a8d'
    if (-not (Test-Path -LiteralPath $language -PathType Leaf) -or (Get-FileHash -LiteralPath $language).Hash -ne $languageHash) {
        $languageUrl = 'https://raw.githubusercontent.com/jrsoftware/issrc/is-7_1_1/Files/Languages/ChineseSimplified.isl'
        Invoke-WebRequest -Uri $languageUrl -UseBasicParsing -OutFile $language
    }
    if ((Get-FileHash -LiteralPath $language).Hash -ne $languageHash) { throw 'Chinese translation SHA-256 mismatch.' }
}
[void][IO.Directory]::CreateDirectory($output)
& $compiler '/Q' "/O$output" "/DPayloadDir=$payload" "/DProductVersion=$Version" "/DChineseMessages=$language" (Join-Path $PSScriptRoot 'ContractLedger.iss')
if ($LASTEXITCODE -ne 0) { throw "ISCC exited with code $LASTEXITCODE" }
(Get-Item -LiteralPath (Join-Path $output "ContractLedger-Setup-$Version-x64.exe")).FullName
