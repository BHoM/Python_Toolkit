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

using System.Diagnostics;
using EngineQuery = BH.Engine.Python.Query;

namespace BH.Tests.Engine.Python
{
    /// <summary>
    /// Runs once around every test in this assembly. All BHoM Python directories are redirected to a temporary folder
    /// (via BHOM_PYTHON_EXTENSIONS_DIR), so tests never read or modify the real %ProgramData%\BHoM installation.
    /// </summary>
    [SetUpFixture]
    public class TestEnvironment
    {
        public const string ExtensionsVariable = "BHOM_PYTHON_EXTENSIONS_DIR";

        private static readonly Dictionary<string, string?> m_Original = new();

        /// <summary>The temporary folder standing in for %ProgramData%\BHoM\Extensions\Python.</summary>
        public static string Root { get; private set; } = null!;

        /// <summary>The repository's Python_Engine/Python/pkgs/python_toolkit folder (the root toolkit's source).</summary>
        public static string PythonSource
        {
            get
            {
                DirectoryInfo? directory = new(TestContext.CurrentContext.TestDirectory);
                while (directory != null && !File.Exists(Path.Combine(directory.FullName, "Python_Engine", "Python", "pkgs", "python_toolkit", "pyproject.toml")))
                    directory = directory.Parent;
                if (directory == null)
                    throw new DirectoryNotFoundException("The repository's python_toolkit package folder could not be found.");
                return Path.Combine(directory.FullName, "Python_Engine", "Python", "pkgs", "python_toolkit");
            }
        }

        [OneTimeSetUp]
        public void RedirectBHoMPythonDirectories()
        {
            Root = Path.Combine(Path.GetTempPath(), "bhom_python_tests_" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(Root);
            Set(ExtensionsVariable, Root);

            // Reuse the user's own UV interpreter store and cache (rather than the per-run tools folder) so tests do not
            // download Python and packages on every run. These are respected by Query.UVEnvironmentVariables().
            string appData = Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData);
            string localAppData = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            SetIfUnset("UV_PYTHON_INSTALL_DIR", Path.Combine(appData, "uv", "python"));
            SetIfUnset("UV_CACHE_DIR", Path.Combine(localAppData, "uv", "cache"));

            SeedUV();
        }

        [OneTimeTearDown]
        public void RestoreBHoMPythonDirectories()
        {
            foreach (var variable in m_Original)
                Environment.SetEnvironmentVariable(variable.Key, variable.Value);
            m_Original.Clear();

            try
            {
                if (Directory.Exists(Root))
                    Directory.Delete(Root, true);
            }
            catch (Exception ex) when (ex is IOException || ex is UnauthorizedAccessException)
            {
                TestContext.Progress.WriteLine($"Could not fully remove {Root}: {ex.Message}");
            }
        }

        /// <summary>Copy the python_toolkit source into the redirected directory, as the build's deploy step would.</summary>
        public static string DeployPythonToolkit()
        {
            string target = Path.Combine(EngineQuery.DirectoryEnvironments(), "python_toolkit");
            CopyDirectory(PythonSource, target);
            return target;
        }

        private static void CopyDirectory(string source, string target)
        {
            Directory.CreateDirectory(target);
            foreach (string file in Directory.GetFiles(source))
            {
                string name = Path.GetFileName(file);
                if (name == "uv.lock" || name.EndsWith(".pyc") || name == ".pytest_results.xml")
                    continue;
                File.Copy(file, Path.Combine(target, name), true);
            }
            foreach (string directory in Directory.GetDirectories(source))
            {
                string name = Path.GetFileName(directory);
                if (name.StartsWith(".") || (name.StartsWith("__") && name.EndsWith("__")) || name == "_build" || name == "autoapi")
                    continue;
                CopyDirectory(directory, Path.Combine(target, name));
            }
        }

        // Copy an installed UV of the pinned version, if one exists, to avoid downloading it for every test run.
        private static void SeedUV()
        {
            string installed = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.CommonApplicationData), "BHoM", "Extensions", "Python", "tools", "uv.exe");
            if (!File.Exists(installed))
                return;

            using Process process = Process.Start(new ProcessStartInfo(installed, "--version") { RedirectStandardOutput = true, UseShellExecute = false, CreateNoWindow = true })!;
            string version = process.StandardOutput.ReadToEnd();
            process.WaitForExit();
            if (version.StartsWith($"uv {EngineQuery.UVVersion()} "))
                File.Copy(installed, EngineQuery.UVExecutable(), true);
        }

        private static void Set(string name, string value)
        {
            if (!m_Original.ContainsKey(name))
                m_Original[name] = Environment.GetEnvironmentVariable(name);
            Environment.SetEnvironmentVariable(name, value);
        }

        private static void SetIfUnset(string name, string value)
        {
            if (string.IsNullOrEmpty(Environment.GetEnvironmentVariable(name)))
                Set(name, value);
        }
    }
}
