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

using BH.oM.Base.Debugging;
using BH.oM.Python;
using FluentAssertions;
using EngineCompute = BH.Engine.Python.Compute;
using EngineQuery = BH.Engine.Python.Query;

namespace BH.Tests.Engine.Python
{
    /// <summary>
    /// End-to-end tests of the full toolkit workflow, run in order against the isolated BHoM Python directory:
    /// deploy Python_Toolkit, create its environment, run its Python tests from C#, then scaffold a downstream toolkit
    /// that depends on it and create and test that toolkit's own environment.
    /// These need network access (or a warm UV cache) and take a few minutes: filter them with --filter "Category!=Integration".
    /// </summary>
    [NonParallelizable]
    [Category("Integration")]
    [TestFixture]
    public class PythonToolkit
    {
        private const string DownstreamName = "Smoke_Toolkit";
        private readonly Dictionary<string, string?> m_OriginalVariables = new();
        private static PythonEnvironment? m_Root;

        [OneTimeSetUp]
        public void IsolateJupyter()
        {
            string jupyter = Path.Combine(TestEnvironment.Root, "jupyter");
            foreach (string variable in new[] { "JUPYTER_DATA_DIR", "JUPYTER_PATH" })
            {
                m_OriginalVariables[variable] = Environment.GetEnvironmentVariable(variable);
                Environment.SetEnvironmentVariable(variable, jupyter);
            }
        }

        [OneTimeTearDown]
        public void RestoreJupyter()
        {
            foreach (var variable in m_OriginalVariables)
                Environment.SetEnvironmentVariable(variable.Key, variable.Value);
        }

        [SetUp]
        public void ClearEvents()
        {
            BH.Engine.Base.Compute.ClearCurrentEvents();
        }

        [Test, Order(1)]
        public void InstallPythonToolkitVenv_CreatesEnvironment()
        {
            TestEnvironment.DeployPythonToolkit();

            m_Root = EngineCompute.InstallPythonToolkitVenv(run: true, reload: false);

            AssertNoErrors();
            m_Root.Should().NotBeNull();
            File.Exists(m_Root!.Executable).Should().BeTrue();
            EngineCompute.RunPythonString(m_Root, "import python_toolkit.bhom.analytics, matplotlib; print('ok')").Should().Be("ok");
            File.ReadAllText(Path.Combine(EngineQuery.DirectoryEnvironments(), "Python_Toolkit", "pyproject.toml"))
                .Should().Contain($"version = \"{BH.Engine.Base.Query.BHoMVersion()}\"");
        }

        [Test, Order(2)]
        public void RunPytest_PythonToolkitTestsPass()
        {
            Assume.That(m_Root, Is.Not.Null, "requires the Python_Toolkit environment");

            var result = EngineCompute.RunPytest(m_Root!, "-m \"not slow\"", run: true);

            TestContext.Progress.WriteLine(result.Item3);
            result.Item1.Should().BeTrue("pytest must pass:\n{0}", result.Item3);
            File.Exists(result.Item4).Should().BeTrue();
            AssertNoErrors();
        }

        [Test, Order(3)]
        public void CreateToolkit_DownstreamToolkitBuildsAndPassesItsTests()
        {
            Assume.That(m_Root, Is.Not.Null, "requires the Python_Toolkit environment");
            string directory = Path.Combine(EngineQuery.DirectoryEnvironments(), DownstreamName);
            string pythonVersion = string.Join(".", EngineQuery.Version(m_Root!)!.Split(".").Take(2));

            var created = EngineCompute.CreateToolkit(DownstreamName, directory, pythonVersion, run: true);

            created.Item1.Should().BeTrue(created.Item2);
            created.Item2.Should().Contain("Next steps");
            File.Exists(Path.Combine(directory, "src", "smoke_toolkit", "example.py")).Should().BeTrue();

            // the downstream toolkit resolves Python_Toolkit from the deployed location, in its own environment
            PythonEnvironment venv = EngineCompute.VirtualEnvironment(Path.Combine(directory, "pyproject.toml"), reload: false);
            AssertNoErrors();
            venv.Should().NotBeNull();
            venv.Executable.Should().StartWith(directory);
            EngineCompute.RunPythonString(venv, "import smoke_toolkit.example as e; print(e.add(1, 2))").Should().Be("3");

            var tests = EngineCompute.RunPytest(venv, run: true);
            tests.Item1.Should().BeTrue(tests.Item3);
        }

        [Test, Order(4)]
        public void RemoveEverything_CleansUp()
        {
            Assume.That(m_Root, Is.Not.Null, "requires the Python_Toolkit environment");
            string uvBackup = Path.Combine(TestEnvironment.Root, "uv.backup.exe");
            File.Copy(EngineQuery.UVExecutable(), uvBackup, true);

            EngineCompute.RemoveEverything(run: true);

            EngineQuery.VirtualEnvironmentExists("Python_Toolkit").Should().BeFalse();
            EngineQuery.VirtualEnvironmentExists(DownstreamName).Should().BeFalse();
            File.Exists(Path.Combine(EngineQuery.DirectoryEnvironments(), "Python_Toolkit", "pyproject.toml")).Should().BeTrue();
            AssertNoErrors();

            // restore UV for any fixtures that run afterwards
            File.Copy(uvBackup, EngineQuery.UVExecutable(), true);
        }

        private static void AssertNoErrors()
        {
            BH.Engine.Base.Query.CurrentEvents().Where(e => e.Type == EventType.Error).Select(e => e.Message).Should().BeEmpty();
        }
    }
}
