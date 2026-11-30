/*
 * This file is part of the Buildings and Habitats object Model (BHoM)
 * Copyright (c) 2015 - 2026, the respective contributors. All rights reserved.
 *
 * Each contributor holds copyright over their respective contributions.
 * The project versioning (Git) records all such contribution source information.
 *                                           
 *                                                                              
 * The BHoM is free software: you can redistribute it and/or modify         
 * it under the terms of the GNU Lesser General Public License as published by  
 * the Free Software Foundation, either version 3.0 of the License, or          
 * (at your option) any later version.                                          
 *                                                                              
 * The BHoM is distributed in the hope that it will be useful,              
 * but WITHOUT ANY WARRANTY; without even the implied warranty of               
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the                 
 * GNU Lesser General Public License for more details.                          
 *                                                                            
 * You should have received a copy of the GNU Lesser General Public License     
 * along with this code. If not, see <https://www.gnu.org/licenses/lgpl-3.0.html>.      
 */

using BH.oM.Base;
using BH.oM.Base.Attributes;
using BH.oM.Python;
using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.IO;
using System.Linq;

namespace BH.Engine.Python
{
    public static partial class Compute
    {
        [Description("Install the pinned version of UV (see Query.UVVersion) into the BHoM tools directory. UV installations elsewhere (e.g. on PATH) are never used, and the process PATH is not modified. If UV is already present at the pinned version, nothing happens.")]
        [Input("run", "Set to True to install UV.")]
        public static void InstallUV(bool run = false)
        {
            string uvExecutable = Query.UVExecutable();
            string version = Query.UVVersion();

            if (!run)
            {
                Base.Compute.RecordNote($"UV {version} will be installed to {uvExecutable} if it is not already present.");
                return;
            }

            if (File.Exists(uvExecutable) && InstalledUVVersion(uvExecutable) == version)
                return;

            string toolsDirectory = Query.DirectoryTools();
            string command = "powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -Command \"$ErrorActionPreference = 'Stop'; "
                + $"$env:UV_INSTALL_DIR = '{toolsDirectory.Replace("'", "''")}'; $env:UV_NO_MODIFY_PATH = '1'; "
                + $"irm https://astral.sh/uv/{version}/install.ps1 | iex\"";
            if (RunCommand(command, true, null, 10, null).Item3 != 0)
                return;

            string installed = File.Exists(uvExecutable) ? InstalledUVVersion(uvExecutable) : null;
            if (installed != version)
                Base.Compute.RecordError($"UV installation did not produce UV {version} at {uvExecutable} (found: {installed ?? "nothing"}).");
        }

        /***************************************************/

        private static string InstalledUVVersion(string uvExecutable)
        {
            // output takes the form "uv 0.13.10 (e3e7c1eac 2026-11-24 x86_64-pc-windows-msvc)"
            Output<string, string, int> result = RunCommand($"\"{uvExecutable}\" --version", true, null, 1, null);
            if (result.Item3 != 0)
                return null;

            string[] parts = result.Item1.Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries);
            return parts.Length > 1 ? parts[1] : null;
        }

        /***************************************************/

        [Description("Register a Jupyter kernel for a given venv unless that kernel already exists. If ipykernel is missing it is installed into the environment without modifying any project pyproject.toml.")]
        [Input("venv", "The Python environment to register as a kernel.")]
        public static void InstallJupyterKernel(this PythonEnvironment venv)
        {
            if (venv == null || !File.Exists(venv.Executable))
            {
                Base.Compute.RecordError("A valid Python environment is required to install a Jupyter kernel.");
                return;
            }

            if (JupyterKernelExists(venv, venv.Name, true) != false)
                return;

            // uv pip install (rather than uv add) never modifies the project's pyproject.toml
            if (RunUV($"pip install --python \"{venv.Executable}\" ipykernel").Item3 != 0)
                return;

            string directory = Path.GetDirectoryName(Path.GetDirectoryName(Path.GetDirectoryName(venv.Executable)));
            string cmd = $"\"{venv.Executable}\" -m ipykernel install --user --name \"{venv.Name}\" --display-name \"{venv.Name}\"";
            RunCommandStdout(command: cmd, startDirectory: directory);
        }

        /***************************************************/

        [PreviousVersion("9.3", "BH.Engine.Python.Compute.InstallPackages(BH.oM.Python.PythonEnvironment, System.Collections.Generic.List<System.String>)")]
        [Description("Install a list of packages to a given Python executable. UV retains satisfied versions and registers project dependencies when applicable.")]
        [Input("venv", "The Python environment to install the packages to.")]
        [Input("packages", "The packages to install.")]
        [Input("run", "Run this method.")]
        public static void InstallPackages(
            this PythonEnvironment venv,
            List<string> packages,
            bool run = false
        )
        {
            if (venv == null || packages == null || packages.Count == 0)
            {
                Base.Compute.RecordError("A Python environment and at least one package are required.");
                return;
            }

            string directory = Query.VirtualEnvironmentDirectory(venv.Name);
            if (directory == null)
                return;
            bool isProject = File.Exists(Path.Combine(directory, "pyproject.toml"));

            string uvCommand = isProject ? "add" : "pip install";
            string arguments = $"{uvCommand} --python \"{venv.Executable}\" {string.Join(" ", packages.Select(package => $"\"{package}\""))}";
            string cmd = $"\"{Query.UVExecutable()}\" {arguments}";

            if (run)
            {
                RunUV(arguments, startDirectory: directory);
            }
            else
            {
                Base.Compute.RecordNote($"The following command will be executed from \"{directory}\": {cmd}");
            }
        }

        [PreviousVersion("9.3", "BH.Engine.Python.Compute.InstallPackageLocal(BH.oM.Python.PythonEnvironment, System.String)")]
        [Description("Install a local editable Python package. An unchanged installation from the same directory is retained; project dependencies are still registered.")]
        [Input("venv", "The Python environment to install the packages to.")]
        [Input("packageDirectory", "The package to install.")]
        [Input("run", "Run this method.")]
        public static void InstallPackageLocal(
            this PythonEnvironment venv,
            string packageDirectory,
            bool run = false
        )
        {
            if (!Directory.Exists(packageDirectory))
            {
                Base.Compute.RecordError($"{packageDirectory} not found.");
                return;
            }

            if (venv == null)
            {
                Base.Compute.RecordError("A Python environment is required.");
                return;
            }

            packageDirectory = Path.GetFullPath(packageDirectory);
            string directory = Query.VirtualEnvironmentDirectory(venv.Name);
            if (directory == null)
                return;
            bool isProject = File.Exists(Path.Combine(directory, "pyproject.toml"));

            string uvCommand = isProject ? "add" : "pip install";
            string arguments = $"{uvCommand} --python \"{venv.Executable}\" --editable \"{packageDirectory}\"";
            string cmd = $"\"{Query.UVExecutable()}\" {arguments}";

            if (run)
            {
                if (!isProject)
                {
                    // Explicit local paths are otherwise always reinstalled by UV.
                    string script = "import importlib.metadata as m,json,pathlib,sys; "
                        + "p=pathlib.Path(sys.argv[1]).resolve(); "
                        + "sources=[p/f for f in ('pyproject.toml','setup.py','setup.cfg') if (p/f).exists()]; "
                        + "print(any((lambda u: u.get('dir_info',{}).get('editable',False) and "
                        + "u.get('url','').rstrip('/').lower()==p.as_uri().rstrip('/').lower() and "
                        + "all(f.stat().st_mtime<=pathlib.Path(d.locate_file(x)).stat().st_mtime for f in sources))"
                        + "(json.loads(d.read_text('direct_url.json') or '{}')) "
                        + "for d in m.distributions() for x in (d.files or []) if str(x).endswith('.dist-info/METADATA')))";
                    var installed = RunCommandStdout(
                        $"\"{venv.Executable}\" -c \"{script}\" \"{packageDirectory}\"", startDirectory: directory);
                    if (installed.Item3 != 0)
                        return;
                    if (installed.Item1 == "True")
                        return;
                    if (installed.Item1 != "False")
                    {
                        Base.Compute.RecordError($"Could not check the local package installation in {venv.Name}.");
                        return;
                    }
                }
                RunUV(arguments, startDirectory: directory);
            }
            else
            {
                Base.Compute.RecordNote($"The following command will be executed from \"{directory}\": {cmd}");
            }
        }

        private static bool? JupyterKernelExists(PythonEnvironment venv, string name, bool requireMatchingExecutable = false)
        {
            string script = "import importlib.util,pathlib,sys; "
                + "available=importlib.util.find_spec('jupyter_client') is not None; "
                + "manager=__import__('jupyter_client.kernelspec',fromlist=['KernelSpecManager']).KernelSpecManager() if available else None; "
                + "exists=available and sys.argv[1].lower() in manager.find_kernel_specs(); "
                + "print(exists and (sys.argv[2]=='False' or "
                + "pathlib.Path(manager.get_kernel_spec(sys.argv[1].lower()).argv[0]).resolve()==pathlib.Path(sys.executable).resolve()))";
            var result = RunCommandStdout($"\"{venv.Executable}\" -c \"{script}\" \"{name}\" {requireMatchingExecutable}");
            if (result.Item3 != 0)
                return null;
            if (result.Item1 == "True")
                return true;
            if (result.Item1 == "False")
                return false;

            Base.Compute.RecordError($"Could not check whether Jupyter kernel {name} exists.");
            return null;
        }

        [Description("Install the Python_Toolkit Python venv.")]
        [Input("run", "Run this method.")]
        [Input("reload", "Reload the virtual environment rather than recreating it, if it already exists.")]
        [Output("venv", "The resultant venv.")]
        public static PythonEnvironment InstallPythonToolkitVenv(
            bool run = false,
            bool reload = true
        )
        {
            string tomlFile = Path.Combine(Query.DirectoryEnvironments(), Query.ToolkitName(), "pyproject.toml");
            if (run)
            {
                return VirtualEnvironment(tomlFile: tomlFile, reload: reload);
            }
            return null;
        }
    }
}
