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
using System.ComponentModel;
using System.IO;

namespace BH.Engine.Python
{
    public static partial class Compute
    {
        [Description("Run a toolkit's Python tests with pytest, using the toolkit's own virtual environment. The toolkit's pytest configuration (in its pyproject.toml) is used, and a JUnit XML report is written to <toolkitDirectory>/.pytest_results.xml.")]
        [Input("toolkitDirectory", "The directory containing the toolkit's pyproject.toml and .venv, e.g. Path.Combine(Query.DirectoryEnvironments(), \"Python_Toolkit\").")]
        [Input("arguments", "Additional pytest arguments, e.g. -m \"not slow\" or tests/test_core.py. Quote values with double quotes.")]
        [Input("run", "Set to True to run the tests.")]
        [Input("timeoutMinutes", "A number of minutes beyond which the test run is stopped.")]
        [MultiOutput(0, "passed", "True if every collected test passed.")]
        [MultiOutput(1, "exitCode", "The pytest exit code: 0 all passed, 1 some failed, 2 interrupted, 3 internal error, 4 usage error, 5 no tests collected, -1 timeout.")]
        [MultiOutput(2, "output", "The pytest console output (stdout followed by stderr).")]
        [MultiOutput(3, "report", "The path to the JUnit XML report, or null if none was written.")]
        public static Output<bool, int, string, string> RunPytest(string toolkitDirectory, string arguments = "", bool run = false, double timeoutMinutes = 30)
        {
            if (string.IsNullOrWhiteSpace(toolkitDirectory) || !Directory.Exists(toolkitDirectory))
            {
                Base.Compute.RecordError($"Toolkit directory not found: {toolkitDirectory}");
                return null;
            }

            toolkitDirectory = Path.GetFullPath(toolkitDirectory);
            string python = Path.Combine(toolkitDirectory, ".venv", "Scripts", "python.exe");
            string report = Path.Combine(toolkitDirectory, ".pytest_results.xml");
            string cmd = $"\"{python}\" -m pytest --junitxml=\"{report}\" {arguments}".Trim();

            if (!run)
            {
                Base.Compute.RecordNote($"The following command will be executed from \"{toolkitDirectory}\": {cmd}");
                return null;
            }

            if (!File.Exists(python))
            {
                Base.Compute.RecordError($"No virtual environment was found at {Path.Combine(toolkitDirectory, ".venv")}. Create it first (e.g. using VirtualEnvironment).");
                return null;
            }

            if (File.Exists(report))
                File.Delete(report);

            // tests must never write usage analytics to the real BHoM logs
            System.Collections.Generic.Dictionary<string, string> environment = new System.Collections.Generic.Dictionary<string, string> { { "DISABLE_BHOM_ANALYTICS", "1" } };
            Output<string, string, int> result = RunCommand(cmd, true, toolkitDirectory, timeoutMinutes, environment);

            return new Output<bool, int, string, string>
            {
                Item1 = result.Item3 == 0,
                Item2 = result.Item3,
                Item3 = string.IsNullOrEmpty(result.Item2) ? result.Item1 : result.Item1 + System.Environment.NewLine + result.Item2,
                Item4 = File.Exists(report) ? report : null,
            };
        }

        /***************************************************/

        [Description("Run the Python tests of the toolkit that owns the given virtual environment. See RunPytest(string, string, bool, double).")]
        [Input("venv", "A toolkit's Python environment.")]
        [Input("arguments", "Additional pytest arguments, e.g. -m \"not slow\". Quote values with double quotes.")]
        [Input("run", "Set to True to run the tests.")]
        [Input("timeoutMinutes", "A number of minutes beyond which the test run is stopped.")]
        [MultiOutput(0, "passed", "True if every collected test passed.")]
        [MultiOutput(1, "exitCode", "The pytest exit code.")]
        [MultiOutput(2, "output", "The pytest console output.")]
        [MultiOutput(3, "report", "The path to the JUnit XML report, or null if none was written.")]
        public static Output<bool, int, string, string> RunPytest(this PythonEnvironment venv, string arguments = "", bool run = false, double timeoutMinutes = 30)
        {
            if (venv == null || string.IsNullOrWhiteSpace(venv.Executable))
            {
                Base.Compute.RecordError("A valid Python environment is required.");
                return null;
            }

            // <toolkitDirectory>/.venv/Scripts/python.exe
            string toolkitDirectory = Path.GetDirectoryName(Path.GetDirectoryName(Path.GetDirectoryName(venv.Executable)));
            return RunPytest(toolkitDirectory, arguments, run, timeoutMinutes);
        }
    }
}
