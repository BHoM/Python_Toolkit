<#
.SYNOPSIS
    Remove BHoM Python environments. Needs neither Python nor uv.
.DESCRIPTION
    By default removes this toolkit's .venv and Jupyter kernel. Toolkit source code is always kept.
.PARAMETER All
    Remove every environment and kernel in the BHoM Python extensions directory, and the tools directory
    (uv, the Python interpreters it manages and its cache). Mirrors BH.Engine.Python.Compute.RemoveEverything.
.PARAMETER Force
    Do not ask for confirmation.
.PARAMETER WhatIf
    List what would be removed without removing anything.
#>
[CmdletBinding(SupportsShouldProcess = $true)]
param (
    [switch]$All,
    [switch]$Force,
    [switch]$Run
)

. "$PSScriptRoot\shared.ps1"

function Uninstall-Toolkit {
    $workspaceRoot = Split-Path -Parent $PSScriptRoot
    $toolkitName = Get-ToolkitName

    Remove-Kernel -KernelName $toolkitName
    Remove-PathIfExists -Path (Join-Path $workspaceRoot ".venv") -Description "the $toolkitName virtual environment" -FunctionName $MyInvocation.MyCommand.Name
}

function Uninstall-Everything {
    $functionName = $MyInvocation.MyCommand.Name
    $extensions = Get-ExtensionsDirectory

    if (-not (Test-Path -LiteralPath $extensions)) {
        Write-InfoMessage -Message "Nothing is installed in $extensions." -FunctionName $functionName
        return
    }

    foreach ($directory in Get-ChildItem -LiteralPath $extensions -Directory) {
        $environment = Join-Path $directory.FullName ".venv"
        if (Test-Path -LiteralPath $environment) {
            Remove-Kernel -KernelName $directory.Name
            Remove-PathIfExists -Path $environment -Description "the $($directory.Name) virtual environment" -FunctionName $functionName
        }
    }

    Remove-PathIfExists -Path (Join-Path $extensions "tools") -Description "uv, its Python interpreters and cache" -FunctionName $functionName
}

function Uninstall-Package {
    $functionName = $MyInvocation.MyCommand.Name

    if ($All) {
        $target = "every BHoM Python environment and Jupyter kernel, and uv"
    }
    else {
        $target = "the $(Get-ToolkitName) environment and Jupyter kernel"
    }

    if (-not ($Force -or $WhatIfPreference)) {
        $userInput = Read-UserInput -Message "Do you really want to remove ${target}? (y/n): "
        if ($userInput -ne "y") {
            Write-InfoMessage -Message "Uninstallation aborted by the user." -FunctionName $functionName
            return
        }
    }

    if ($All) {
        Uninstall-Everything
    }
    else {
        Uninstall-Toolkit
    }
    Write-InfoMessage -Message "Uninstallation finished." -FunctionName $functionName
}

if ($Run -or $MyInvocation.InvocationName -ne '.') {
    Uninstall-Package
}
