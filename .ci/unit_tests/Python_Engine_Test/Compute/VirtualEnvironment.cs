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

namespace BH.Tests.Engine.Python.Compute
{
    [NonParallelizable]
    public class VirtualEnvironment
    {
        private readonly Dictionary<string, string?> m_OriginalVariables = [];
        private string m_TestDirectory = null!;
        private string m_Name = null!;
        private string m_Directory = null!;

        [OneTimeSetUp]
        public void SetUpTools()
        {
            m_TestDirectory = Path.Combine(Path.GetTempPath(), "bhom_lifecycle_" + Guid.NewGuid().ToString("N"));
            foreach (string variable in new[] { "UV_TOOL_DIR", "UV_TOOL_BIN_DIR", "JUPYTER_DATA_DIR", "JUPYTER_PATH" })
            {
                m_OriginalVariables[variable] = Environment.GetEnvironmentVariable(variable);
                Environment.SetEnvironmentVariable(variable, Path.Combine(m_TestDirectory, variable));
            }
        }

        [SetUp]
        public void SetUp()
        {
            m_Name = "bhom_lifecycle_" + Guid.NewGuid().ToString("N");
            m_Directory = Path.Combine(EngineQuery.DirectoryEnvironments(), m_Name);
            BH.Engine.Base.Compute.ClearCurrentEvents();
        }

        [TearDown]
        public void CleanUpEnvironment()
        {
            if (EngineQuery.VirtualEnvironmentExists(m_Name))
                EngineCompute.RemoveVirtualEnvironment(m_Name, run: true);
            if (Directory.Exists(m_Directory))
                Directory.Delete(m_Directory, true);
            BH.Engine.Base.Compute.ClearCurrentEvents();
        }

        [OneTimeTearDown]
        public void CleanUpTools()
        {
            foreach (var variable in m_OriginalVariables)
                Environment.SetEnvironmentVariable(variable.Key, variable.Value);
            if (Directory.Exists(m_TestDirectory))
                Directory.Delete(m_TestDirectory, true);
        }

        [Test]
        public void VirtualEnvironment_FromTargetVersion_CreatesReloadsAndRemovesEnvironmentAndKernel()
        {
            PythonEnvironment venv = EngineCompute.VirtualEnvironment("3.11", m_Name);
            venv.Should().NotBeNull();
            File.Exists(venv.Executable).Should().BeTrue();
            EngineQuery.Version(venv).Should().StartWith("3.11.");
            EngineCompute.RunPythonString(venv, "import ipykernel; print('ready')").Should().Be("ready");
            EngineCompute.VirtualEnvironment("3.11", m_Name, reload: true).Executable.Should().Be(venv.Executable);
            File.Exists(KernelFile()).Should().BeTrue();

            EngineCompute.RemoveVirtualEnvironment(m_Name, run: true);

            Directory.Exists(Path.Combine(m_Directory, ".venv")).Should().BeFalse();
            File.Exists(KernelFile()).Should().BeFalse();
            AssertNoErrors();
        }

        [Test]
        public void VirtualEnvironment_FromTOML_CreatesReloadsAndRemovesEnvironmentAndKernel()
        {
            string packageDirectory = Path.Combine(m_Directory, "src", m_Name);
            Directory.CreateDirectory(packageDirectory);
            File.WriteAllText(Path.Combine(packageDirectory, "__init__.py"), "");
            File.WriteAllText(Path.Combine(m_Directory, "README.md"), "");
            string tomlFile = Path.Combine(m_Directory, "pyproject.toml");
            File.WriteAllText(tomlFile,
                $"[project]\nname = '{m_Name}'\nversion = '0.1.0' # project version\nreadme = 'README.md'\n"
                + "requires-python = '>=3.11,<3.12'\ndependencies = []\n"
                + "[build-system]\nrequires = ['hatchling']\nbuild-backend = 'hatchling.build'\n"
                + "[tool.bhom]\nversion = 'leave-this-alone'\n");

            PythonEnvironment venv = EngineCompute.VirtualEnvironment(tomlFile, reload: false);
            venv.Should().NotBeNull();
            string version = BH.Engine.Base.Query.BHoMVersion();
            File.ReadAllText(tomlFile).Should().Contain($"version = '{version}' # project version")
                .And.Contain("version = 'leave-this-alone'");
            EngineCompute.RunPythonString(venv,
                $"import importlib.metadata; print(importlib.metadata.version('{m_Name}'))").Should().Be(version);

            EngineCompute.VirtualEnvironment(tomlFile, reload: false).Should().NotBeNull();
            File.Exists(Path.Combine(packageDirectory, "__init__.py")).Should().BeTrue();

            // a redeployed (unstamped) TOML is re-stamped on reload, and the installed metadata follows
            File.WriteAllText(tomlFile, File.ReadAllText(tomlFile).Replace($"version = '{version}'", "version = '999.999.999'"));
            EngineCompute.VirtualEnvironment(tomlFile, reload: true).Should().NotBeNull();
            File.ReadAllText(tomlFile).Should().Contain($"version = '{version}' # project version");
            EngineCompute.RunPythonString(venv,
                $"import importlib.metadata; print(importlib.metadata.version('{m_Name}'))").Should().Be(version);
            File.ReadAllText(tomlFile).Should().NotContain("ipykernel", "registering the kernel must not add dependencies");
            EngineCompute.VirtualEnvironment(tomlFile, reload: true).Executable.Should().Be(venv.Executable);
            EngineCompute.RemoveVirtualEnvironment(m_Name, run: true);

            Directory.Exists(Path.Combine(m_Directory, ".venv")).Should().BeFalse();
            File.Exists(KernelFile()).Should().BeFalse();
            AssertNoErrors();
        }

        [Test]
        public void VirtualEnvironment_FromTOML_StampsCRLFVersionWithoutComment()
        {
            string tomlFile = CreateToolkitFiles(
                "[project]\r\nname = 'NAME'\r\nversion = \"0.1.0\"\r\nrequires-python = '>=3.10'\r\n"
                + "[tool.uv.sources]\r\nmissing_toolkit = { path = \"../Missing_Toolkit\", editable = true }\r\n");

            // the missing dependency stops creation before syncing, after the version has been stamped
            EngineCompute.VirtualEnvironment(tomlFile).Should().BeNull();

            File.ReadAllText(tomlFile).Should().Contain($"version = \"{BH.Engine.Base.Query.BHoMVersion()}\"\r\nrequires-python");
        }

        [Test]
        public void VirtualEnvironment_FromTOML_MissingDependencyToolkitRecordsError()
        {
            string tomlFile = CreateToolkitFiles(
                "[project]\nname = 'NAME'\nversion = '0.1.0'\n\n"
                + "[tool.uv.sources]\nmissing_toolkit = { path = \"../Missing_Toolkit\", editable = true }\n");

            EngineCompute.VirtualEnvironment(tomlFile).Should().BeNull();

            BH.Engine.Base.Query.CurrentEvents().Should().Contain(e => e.Type == EventType.Error && e.Message.Contains("missing_toolkit"));
            EngineQuery.VirtualEnvironmentExists(m_Name).Should().BeFalse();
        }

        [Test]
        public void VirtualEnvironment_FromTOML_StampsDeployedDependencyVersion()
        {
            string dependency = Path.Combine(EngineQuery.DirectoryEnvironments(), m_Name + "_dependency");
            Directory.CreateDirectory(dependency);
            try
            {
                File.WriteAllText(Path.Combine(dependency, "pyproject.toml"), "[project]\nname = 'dep'\nversion = '999.999.999'  # placeholder\n");
                string tomlFile = CreateToolkitFiles(
                    "[project]\nname = 'NAME'\nversion = '0.1.0'\n\n"
                    + $"[tool.uv.sources]\ndep = {{ path = \"../{m_Name}_dependency\", editable = true }}\n"
                    + "other = { path = \"../Missing\" }\n");

                EngineCompute.VirtualEnvironment(tomlFile).Should().BeNull(); // "other" is missing

                File.ReadAllText(Path.Combine(dependency, "pyproject.toml"))
                    .Should().Contain($"version = '{BH.Engine.Base.Query.BHoMVersion()}'  # placeholder");
            }
            finally
            {
                Directory.Delete(dependency, true);
            }
        }

        [Test]
        public void VirtualEnvironment_FromTOML_MissingTransitiveDependencyRecordsErrorWithChain()
        {
            // this toolkit -> middle (deployed) -> deep_toolkit (missing)
            string middle = Path.Combine(EngineQuery.DirectoryEnvironments(), m_Name + "_middle");
            Directory.CreateDirectory(middle);
            try
            {
                File.WriteAllText(Path.Combine(middle, "pyproject.toml"),
                    "[project]\nname = 'middle'\nversion = '999.999.999'\n\n"
                    + "[tool.uv.sources]\ndeep_toolkit = { path = \"../Deep_Toolkit\", editable = true }\n");
                string tomlFile = CreateToolkitFiles(
                    "[project]\nname = 'NAME'\nversion = '0.1.0'\n\n"
                    + $"[tool.uv.sources]\nmiddle = {{ path = \"../{m_Name}_middle\", editable = true }}\n");

                EngineCompute.VirtualEnvironment(tomlFile).Should().BeNull();

                BH.Engine.Base.Query.CurrentEvents().Should().Contain(e => e.Type == EventType.Error
                    && e.Message.Contains("deep_toolkit")
                    && e.Message.Contains($"{m_Name} -> middle -> deep_toolkit"));
                EngineQuery.VirtualEnvironmentExists(m_Name).Should().BeFalse();
                File.ReadAllText(Path.Combine(middle, "pyproject.toml"))
                    .Should().Contain($"version = '{BH.Engine.Base.Query.BHoMVersion()}'", "deployed toolkits along the chain are stamped");
            }
            finally
            {
                Directory.Delete(middle, true);
            }
        }

        [Test]
        public void VirtualEnvironment_FromTOML_CircularDependencyIsCheckedOnce()
        {
            // this toolkit <-> middle, and middle also needs a missing toolkit (so creation stops before syncing)
            string middle = Path.Combine(EngineQuery.DirectoryEnvironments(), m_Name + "_middle");
            Directory.CreateDirectory(middle);
            try
            {
                File.WriteAllText(Path.Combine(middle, "pyproject.toml"),
                    "[project]\nname = 'middle'\nversion = '0.1.0'\n\n"
                    + $"[tool.uv.sources]\nback = {{ path = \"../{m_Name}\", editable = true }}\n"
                    + "missing = { path = \"../Missing\" }\n");
                string tomlFile = CreateToolkitFiles(
                    "[project]\nname = 'NAME'\nversion = '0.1.0'\n\n"
                    + $"[tool.uv.sources]\nmiddle = {{ path = \"../{m_Name}_middle\", editable = true }}\n");

                EngineCompute.VirtualEnvironment(tomlFile).Should().BeNull();

                BH.Engine.Base.Query.CurrentEvents().Where(e => e.Type == EventType.Error)
                    .Should().ContainSingle(e => e.Message.Contains("missing"));
            }
            finally
            {
                Directory.Delete(middle, true);
            }
        }

        [Test]
        public void VirtualEnvironment_FromTOML_OutsideEnvironmentsDirectoryRecordsError()
        {
            string outside = Path.Combine(m_TestDirectory, m_Name);
            Directory.CreateDirectory(outside);
            string tomlFile = Path.Combine(outside, "pyproject.toml");
            File.WriteAllText(tomlFile, "[project]\nname = 'x'\nversion = '0.1.0'\n");

            EngineCompute.VirtualEnvironment(tomlFile).Should().BeNull();

            BH.Engine.Base.Query.CurrentEvents().Should().Contain(e => e.Type == EventType.Error && e.Message.Contains("must be deployed"));
        }

        private string CreateToolkitFiles(string toml)
        {
            Directory.CreateDirectory(Path.Combine(m_Directory, "src", m_Name));
            File.WriteAllText(Path.Combine(m_Directory, "src", m_Name, "__init__.py"), "");
            File.WriteAllText(Path.Combine(m_Directory, "README.md"), "");
            string tomlFile = Path.Combine(m_Directory, "pyproject.toml");
            File.WriteAllText(tomlFile, toml.Replace("NAME", m_Name));
            return tomlFile;
        }

        private string KernelFile()
        {
            return Path.Combine(Environment.GetEnvironmentVariable("JUPYTER_DATA_DIR")!, "kernels", m_Name, "kernel.json");
        }

        private static void AssertNoErrors()
        {
            BH.Engine.Base.Query.CurrentEvents().Where(e => e.Type == EventType.Error).Select(e => e.Message).Should().BeEmpty();
        }
    }
}
