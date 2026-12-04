param (
    [switch]$Check
)

# Format and lint every package with the shared BHoM ruff standard (see ../pkgs/python_toolkit/ruff.toml).
# Use -Check to verify without modifying files (as CI does). The git hooks (enable them with
# setup_dev.ps1) check staged files on every commit.
$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot

Push-Location $projectRoot
try {
    if ($Check) {
        uv run ruff format --check .
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        uv run ruff check .
    }
    else {
        uv run ruff format .
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        uv run ruff check --fix .
    }
    exit $LASTEXITCODE
}
finally {
    Pop-Location
}
