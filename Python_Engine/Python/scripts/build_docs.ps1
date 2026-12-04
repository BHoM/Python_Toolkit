param (
	[string]$Package = "python_toolkit",
	[switch]$Serve,
	[ValidateRange(1, 65535)]
	[int]$Port = 8000
)

# Build the HTML documentation of one package with Sphinx (installed from the "docs" dependency group).
$ErrorActionPreference = "Stop"
$projectRoot = Join-Path (Split-Path -Parent $PSScriptRoot) "pkgs\$Package"
$outputDirectory = Join-Path $projectRoot "docs\_build\html"

Push-Location $projectRoot
try {
	uv run --all-extras --group docs sphinx-build -b html docs $outputDirectory
	if ($LASTEXITCODE -ne 0) { throw "Sphinx build failed with exit code $LASTEXITCODE." }
	Write-Host "Documentation was built at $outputDirectory."

	if ($Serve) {
		Write-Host "Serving documentation at http://127.0.0.1:$Port/ (press Ctrl+C to stop)."
		uv run python -m http.server $Port --bind 127.0.0.1 --directory $outputDirectory
	}
}
finally {
	Pop-Location
}
