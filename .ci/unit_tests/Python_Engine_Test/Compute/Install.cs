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

using BH.oM.Python;
using FluentAssertions;
using EngineCompute = BH.Engine.Python.Compute;
using EngineQuery = BH.Engine.Python.Query;

namespace BH.Tests.Engine.Python.Compute
{
    [NonParallelizable]
    public class Install : Base
    {
        [Test]
        public void InstallUV_InstallsPinnedVersion()
        {
            EngineCompute.InstallUV(run: true);

            Run(EngineQuery.UVExecutable(), "--version").Should().StartWith($"uv {EngineQuery.UVVersion()} ");
            AssertNoErrors();
        }

        [Test]
        public void InstallUV_SkipsWhenPinnedVersionPresent()
        {
            EngineCompute.InstallUV(run: true);
            DateTime timestamp = File.GetLastWriteTimeUtc(EngineQuery.UVExecutable());

            EngineCompute.InstallUV(run: true);

            File.GetLastWriteTimeUtc(EngineQuery.UVExecutable()).Should().Be(timestamp);
            AssertNoErrors();
        }

        [Test]
        public void InstallUV_DoesNotModifyPathOrInstallGlobalTools()
        {
            string? path = Environment.GetEnvironmentVariable("PATH");

            EngineCompute.InstallUV(run: true);

            Environment.GetEnvironmentVariable("PATH").Should().Be(path);
            Directory.Exists(Path.Combine(m_Root, "tools")).Should().BeFalse("no UV tools should be installed");
            AssertNoErrors();
        }

        [Test]
        public void InstallUV_NotRunRecordsNote()
        {
            EngineCompute.InstallUV(run: false);

            BH.Engine.Base.Query.CurrentEvents().Should().Contain(e => e.Type == BH.oM.Base.Debugging.EventType.Note);
            AssertNoErrors();
        }

        [Test]
        public void UVEnvironmentVariables_KeepManagedFilesInToolsDirectory()
        {
            SetVariable("UV_PYTHON_INSTALL_DIR", "");
            SetVariable("UV_CACHE_DIR", "");

            var variables = EngineQuery.UVEnvironmentVariables();

            variables["UV_PYTHON_INSTALL_DIR"].Should().StartWith(EngineQuery.DirectoryTools());
            variables["UV_CACHE_DIR"].Should().StartWith(EngineQuery.DirectoryTools());
            variables["UV_NO_MODIFY_PATH"].Should().Be("1");
        }

        [Test]
        public void UVEnvironmentVariables_RespectExistingValues()
        {
            SetVariable("UV_CACHE_DIR", Path.Combine(m_Root, "my-cache"));

            EngineQuery.UVEnvironmentVariables().Should().NotContainKey("UV_CACHE_DIR");
        }

        [Test]
        public void InstallPackages_SkipsSatisfiedVersion()
        {
            PreparePackageVersions();
            EngineCompute.InstallPackages(m_Environment, ["bhom-repeat-package==1.0.0"], run: true);
            string metadata = PackageMetadata("bhom_repeat_package", "1.0.0");
            DateTime timestamp = File.GetLastWriteTimeUtc(metadata);

            EngineCompute.InstallPackages(m_Environment, ["bhom-repeat-package>=1,<2"], run: true);

            File.GetLastWriteTimeUtc(metadata).Should().Be(timestamp);
            AssertNoErrors();
        }

        [Test]
        public void InstallPackages_ChangesUnsatisfiedVersion()
        {
            PreparePackageVersions();
            EngineCompute.InstallPackages(m_Environment, ["bhom-repeat-package==1.0.0"], run: true);

            EngineCompute.InstallPackages(m_Environment, ["bhom-repeat-package==2.0.0"], run: true);

            File.Exists(PackageMetadata("bhom_repeat_package", "2.0.0")).Should().BeTrue();
            File.Exists(PackageMetadata("bhom_repeat_package", "1.0.0")).Should().BeFalse();
            AssertNoErrors();
        }

        [Test]
        public void InstallPackages_RegistersAlreadyInstalledProjectDependency()
        {
            PreparePackageVersions();
            EngineCompute.InstallPackages(m_Environment, ["bhom-repeat-package==1.0.0"], run: true);
            string metadata = PackageMetadata("bhom_repeat_package", "1.0.0");
            DateTime timestamp = File.GetLastWriteTimeUtc(metadata);
            CreateProject();

            EngineCompute.InstallPackages(m_Environment, ["bhom-repeat-package==1.0.0"], run: true);

            File.ReadAllText(Path.Combine(m_Root, "pyproject.toml")).Should().Contain("bhom-repeat-package==1.0.0");
            File.GetLastWriteTimeUtc(metadata).Should().Be(timestamp);
            AssertNoErrors();
        }

        [Test]
        public void InstallPackageLocal_SkipsSameUnchangedEditableSource()
        {
            string source = CreateLocalPackage("source with spaces");
            EngineCompute.InstallPackageLocal(m_Environment, source, run: true);
            string metadata = PackageMetadata("bhom_local_package", "1.0.0");
            File.Exists(metadata).Should().BeTrue();
            DateTime timestamp = File.GetLastWriteTimeUtc(metadata);

            EngineCompute.InstallPackageLocal(m_Environment, source, run: true);

            File.GetLastWriteTimeUtc(metadata).Should().Be(timestamp);
            AssertNoErrors();
        }

        [Test]
        public void InstallPackageLocal_ReplacesDifferentEditableSource()
        {
            string first = CreateLocalPackage("first");
            string second = CreateLocalPackage("second");
            EngineCompute.InstallPackageLocal(m_Environment, first, run: true);

            EngineCompute.InstallPackageLocal(m_Environment, second, run: true);

            string directUrl = Path.Combine(Path.GetDirectoryName(PackageMetadata("bhom_local_package", "1.0.0"))!, "direct_url.json");
            File.ReadAllText(directUrl).Should().Contain(new Uri(second + Path.DirectorySeparatorChar).AbsoluteUri.TrimEnd('/'));
            AssertNoErrors();
        }

        [Test]
        public void InstallPackageLocal_UpdatesChangedVersion()
        {
            string source = CreateLocalPackage("local");
            EngineCompute.InstallPackageLocal(m_Environment, source, run: true);
            string project = Path.Combine(source, "pyproject.toml");
            File.WriteAllText(project, File.ReadAllText(project).Replace("1.0.0", "2.0.0"));

            EngineCompute.InstallPackageLocal(m_Environment, source, run: true);

            File.Exists(PackageMetadata("bhom_local_package", "2.0.0")).Should().BeTrue();
            File.Exists(PackageMetadata("bhom_local_package", "1.0.0")).Should().BeFalse();
            AssertNoErrors();
        }

        [Test]
        public void InstallPackageLocal_RegistersProjectDependency()
        {
            string source = CreateLocalPackage("local");
            EngineCompute.InstallPackageLocal(m_Environment, source, run: true);
            CreateProject();

            EngineCompute.InstallPackageLocal(m_Environment, source, run: true);

            File.ReadAllText(Path.Combine(m_Root, "pyproject.toml")).Should().Contain("bhom-local-package");
            AssertNoErrors();
        }

        [Test]
        public void InstallJupyterKernel_DoesNotModifyProjectToml()
        {
            CreateProject();
            string toml = Path.Combine(m_Root, "pyproject.toml");
            string before = File.ReadAllText(toml);

            EngineCompute.InstallJupyterKernel(m_Environment);

            File.ReadAllText(toml).Should().Be(before);
            File.Exists(Path.Combine(m_Root, "jupyter", "kernels", m_Environment.Name, "kernel.json")).Should().BeTrue();
            AssertNoErrors();
        }

        [Test]
        public void InstallPackages_MissingEnvironmentRecordsError()
        {
            EngineCompute.InstallPackages(new PythonEnvironment { Name = m_Environment.Name + "_missing", Executable = "missing.exe" }, ["anything"], run: true);

            BH.Engine.Base.Query.CurrentEvents().Should().Contain(e => e.Type == BH.oM.Base.Debugging.EventType.Error);
        }

        [Test]
        public void InstallJupyterKernel_SkipsExistingRegistration()
        {
            EngineCompute.InstallJupyterKernel(m_Environment);
            string kernel = Path.Combine(m_Root, "jupyter", "kernels", m_Environment.Name, "kernel.json");
            File.Exists(kernel).Should().BeTrue();
            DateTime timestamp = File.GetLastWriteTimeUtc(kernel);

            EngineCompute.InstallJupyterKernel(m_Environment);

            File.GetLastWriteTimeUtc(kernel).Should().Be(timestamp);
            AssertNoErrors();
        }
    }
}
