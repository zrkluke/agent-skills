$ErrorActionPreference = 'Stop'
$privateUv = Join-Path $PSScriptRoot '..\..\..\luke-runtime\bin\uv.exe'
$uv = if (Test-Path -LiteralPath $privateUv -PathType Leaf) { $privateUv } else { 'uv.exe' }
$scriptPath = Join-Path $PSScriptRoot 'documents.py'
$flags = @()
if ($args.Count -eq 1 -and $args[0] -eq 'repair') {
    $flags = @('--reinstall')
    $args = @('doctor')
}
& $uv --no-config run --no-env-file --python 3.12 --locked @flags --script $scriptPath @args
exit $LASTEXITCODE
