# Windows PowerShell 5.1 or PowerShell 7. Keep the bootstrap ASCII for both.
param([string]$ConfigDir)

$ErrorActionPreference = 'Stop'
if (!$ConfigDir) {
    $base = if ($env:XDG_CONFIG_HOME) { $env:XDG_CONFIG_HOME } else { Join-Path $HOME '.config' }
    $ConfigDir = Join-Path $base 'opencode'
}
$ConfigDir = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($ConfigDir)
Write-Host "Setting up luke-document-reader in $ConfigDir"
$bin = Join-Path $ConfigDir 'luke-runtime\bin'
$uv = Join-Path $bin 'uv.exe'
if (!(Test-Path -LiteralPath $uv -PathType Leaf)) {
    $existing = Get-Command uv.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($existing) {
        $uv = $existing.Source
    } else {
        $arch = if ($env:PROCESSOR_ARCHITECTURE -eq 'ARM64' -or $env:PROCESSOR_ARCHITEW6432 -eq 'ARM64') { 'arm64' } elseif ([Environment]::Is64BitOperatingSystem) { 'x64' } else { throw 'Install uv manually on this architecture.' }
        $line = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'uv-wheels.txt') |
            Where-Object { $_.StartsWith("windows-$arch ") }
        if (!$line) { throw "No uv download for windows-$arch" }
        $platform, $hash, $url = $line.Split(' ')
        Write-Host "Downloading private uv for $platform..."
        [IO.Directory]::CreateDirectory($bin) | Out-Null
        $temp = Join-Path $bin ([IO.Path]::GetRandomFileName())
        try {
            Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $temp -TimeoutSec 180
            if ((Get-FileHash -LiteralPath $temp -Algorithm SHA256).Hash -ne $hash) {
                throw 'uv checksum mismatch'
            }
            Add-Type -AssemblyName System.IO.Compression.FileSystem
            $zip = [IO.Compression.ZipFile]::OpenRead($temp)
            try {
                $entry = $zip.Entries | Where-Object FullName -Like '*.data/scripts/uv.exe'
                [IO.Compression.ZipFileExtensions]::ExtractToFile($entry, "$temp.exe")
                [IO.File]::Move("$temp.exe", $uv)
            } finally { $zip.Dispose() }
        } finally {
            [IO.File]::Delete($temp)
            [IO.File]::Delete("$temp.exe")
        }
    }
}
& $uv --no-config run --no-env-file --python 3.12 --script (Join-Path $PSScriptRoot 'install.py') $ConfigDir $uv
exit $LASTEXITCODE
