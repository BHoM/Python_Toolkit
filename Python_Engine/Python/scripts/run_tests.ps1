param (
    [switch]$IncludeSlow,
    [switch]$Coverage
)

# Run this toolkit's tests. Slow tests (marked @pytest.mark.slow) are skipped unless -IncludeSlow is given.
$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot

$arguments = @()
if (-not $IncludeSlow) { $arguments += @("-m", "not slow") }
if ($Coverage) { $arguments += @("--cov", "--cov-report=term-missing") }

Push-Location $projectRoot
try {
    uv run --all-extras pytest @arguments
    exit $LASTEXITCODE
}
finally {
    Pop-Location
}
