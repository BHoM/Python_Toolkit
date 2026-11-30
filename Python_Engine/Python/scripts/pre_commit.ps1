param (
    [switch]$Check
)

# Format and lint this toolkit with the shared BHoM ruff standard (see ../ruff.toml).
# Use -Check to verify without modifying files (as CI does). To run automatically on every commit, install the
# repository's git hooks once with: uv run pre-commit install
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
