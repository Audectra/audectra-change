# Runs the engine as bin/audectra-change does, for a call from PowerShell:
# PowerShell hands the extensionless bash launcher to Windows to open, and
# finds this file before it. Windows PowerShell 5.1 runs it too.

# Where PowerShell passes arguments to a program the legacy way, it drops
# the quotes inside one; escaped here, the engine gets each whole.
$legacy = (Get-Variable PSNativeCommandArgumentPassing -ValueOnly -ErrorAction SilentlyContinue) -in $null, 'Legacy'
$arguments = @(foreach ($argument in $args) {
    if (-not $legacy) { $argument; continue }
    $escaped = $argument -replace '(\\*)"', '$1$1\"'
    if ($escaped -match '\s') { $escaped -replace '(\\+)$', '$1$1' } else { $escaped }
})
foreach ($name in 'python3', 'python') {
    $python = Get-Command $name -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $python) { continue }
    # Running it checks the version, and refuses the Windows Store's
    # stand-in, which prints where to get Python and exits non-zero.
    & $python.Source -c 'import sys; sys.exit(sys.version_info < (3, 10))' *> $null
    if ($LASTEXITCODE -ne 0) { continue }
    & $python.Source (Join-Path $PSScriptRoot '../engine/main.py') @arguments
    exit $LASTEXITCODE
}
[Console]::Error.WriteLine('audectra-change: the plugin needs Python 3.10 or later, and neither python3 nor python on the PATH is one')
exit 2
