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
using System.Collections.Generic;
using System.ComponentModel;
using System.IO;
using System.Linq;

namespace BH.Engine.Python
{
    public static partial class Compute
    {
        [Description("Create a new BHoM Python toolkit (pyproject.toml, source package, tests and documentation) from the standard template. " +
            "The new toolkit depends on Python_Toolkit (and any other given toolkits) from the BHoM Python environments directory, extends the shared ruff configuration, and is ready for `uv sync`. " +
            "This runs python_toolkit.scaffold using the Python_Toolkit environment, which must already be installed (see InstallPythonToolkitVenv).")]
        [Input("name", "The toolkit name, e.g. \"Wind_Toolkit\". The Python package will be its lower-case form, e.g. \"wind_toolkit\".")]
        [Input("targetDirectory", "The (new or empty) folder to create the toolkit in, typically <Repository>/<Toolkit>_Engine/Python.")]
        [Input("pythonVersion", "The major.minor Python version the toolkit uses, e.g. \"3.11\" (3.10 or later).")]
        [Input("dependencies", "Other BHoM Python toolkits or packages this toolkit depends on, by name (e.g. \"python_toolkit_ui\" or \"LadybugTools_Toolkit\"). python_toolkit is always included.")]
        [Input("extras", "Optional python_toolkit extras to depend on: \"clr\". UI, plotting, data helpers and unit conversion are separate packages: list them in dependencies instead (e.g. \"python_toolkit_plot\").")]
        [Input("run", "Set to True to create the toolkit.")]
        [MultiOutput(0, "success", "True if the toolkit was created.")]
        [MultiOutput(1, "output", "The scaffold output, including the next steps to wire the toolkit into BHoM.")]
        public static Output<bool, string> CreateToolkit(string name, string targetDirectory, string pythonVersion = "3.10", List<string> dependencies = null, List<string> extras = null, bool run = false)
        {
            if (string.IsNullOrWhiteSpace(name) || string.IsNullOrWhiteSpace(targetDirectory))
            {
                Base.Compute.RecordError("A toolkit name and target directory are required.");
                return null;
            }

            string arguments = $"-m python_toolkit.scaffold \"{name}\" --output \"{Path.GetFullPath(targetDirectory)}\" --python \"{pythonVersion}\" --extensions-dir \"{Query.DirectoryEnvironments()}\"";
            foreach (string dependency in (dependencies ?? new List<string>()).Where(d => !string.IsNullOrWhiteSpace(d)))
                arguments += $" --depends-on \"{dependency}\"";
            foreach (string extra in (extras ?? new List<string>()).Where(e => !string.IsNullOrWhiteSpace(e)))
                arguments += $" --extras \"{extra}\"";

            if (!run)
            {
                Base.Compute.RecordNote($"The following will be executed using the {Query.ToolkitName()} environment: python {arguments}");
                return null;
            }

            if (!Query.VirtualEnvironmentExists(Query.ToolkitName()))
            {
                Base.Compute.RecordError($"The {Query.ToolkitName()} environment is required to create toolkits. Install it first using InstallPythonToolkitVenv.");
                return null;
            }

            PythonEnvironment venv = Query.VirtualEnvironment(Query.ToolkitName());
            Output<string, string, int> result = RunCommandStdout($"\"{venv.Executable}\" {arguments}");

            return new Output<bool, string>
            {
                Item1 = result.Item3 == 0,
                Item2 = result.Item3 == 0 ? result.Item1 : result.Item2,
            };
        }

        /***************************************************/

        [Description("Build a toolkit's HTML documentation with Sphinx, from the docstrings in its source code. Output is written to <toolkitDirectory>/docs/_build/html.")]
        [Input("toolkitDirectory", "The directory containing the toolkit's pyproject.toml and docs/conf.py.")]
        [Input("run", "Set to True to build the documentation.")]
        [Output("index", "The path to the built documentation's index.html, or null on failure.")]
        public static string BuildDocumentation(string toolkitDirectory, bool run = false)
        {
            if (string.IsNullOrWhiteSpace(toolkitDirectory) || !File.Exists(Path.Combine(toolkitDirectory, "docs", "conf.py")))
            {
                Base.Compute.RecordError($"No Sphinx configuration (docs/conf.py) was found in {toolkitDirectory}.");
                return null;
            }

            toolkitDirectory = Path.GetFullPath(toolkitDirectory);
            string output = Path.Combine(toolkitDirectory, "docs", "_build", "html");
            string arguments = $"run --all-extras --group docs sphinx-build -b html docs \"{output}\"";

            if (!run)
            {
                Base.Compute.RecordNote($"The following will be executed from \"{toolkitDirectory}\": uv {arguments}");
                return null;
            }

            InstallUV(true);
            if (RunUV(arguments, startDirectory: toolkitDirectory, timeoutMinutes: 30).Item3 != 0)
                return null;

            string index = Path.Combine(output, "index.html");
            return File.Exists(index) ? index : null;
        }
    }
}
