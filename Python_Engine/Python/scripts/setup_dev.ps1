# One-off setup for developing this repository:
#   * enables the git hooks in .githooks (ruff before commit, tests before push, install after commit and merge)
#   * creates Python_Engine/Python/.venv with every package installed in editable mode
$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot

Push-Location $projectRoot
try {
    git config core.hooksPath .githooks
    if ($LASTEXITCODE -ne 0) { throw "Could not enable the git hooks." }
    uv sync
    if ($LASTEXITCODE -ne 0) { throw "uv sync failed with exit code $LASTEXITCODE." }
    Write-Host "Git hooks enabled. Each commit now installs the committed Python packages into the BHoM extensions directory."
    Write-Host "Set BHOM_SKIP_DEPLOY=1 to turn that off, or BHOM_PYTHON_EXTENSIONS_DIR to install elsewhere."
}
finally {
    Pop-Location
}
