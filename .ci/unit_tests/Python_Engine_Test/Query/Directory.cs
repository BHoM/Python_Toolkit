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

using FluentAssertions;
using EngineQuery = BH.Engine.Python.Query;

namespace BH.Tests.Engine.Python.Query
{
    [NonParallelizable]
    public class Directory_Tests
    {
        [Test]
        public void DirectoryExtensions_IsNextToTheBHoMInstallation()
        {
            string expected = Path.Combine(Directory.GetParent(BH.Engine.Base.Query.BHoMFolder())!.FullName, "Extensions");

            EngineQuery.DirectoryExtensions().Should().Be(expected);
        }

        [Test]
        public void DirectoryEnvironments_DefaultsToExtensionsPython()
        {
            string? redirected = Environment.GetEnvironmentVariable(TestEnvironment.ExtensionsVariable);
            try
            {
                Environment.SetEnvironmentVariable(TestEnvironment.ExtensionsVariable, null);

                string expected = Path.Combine(EngineQuery.DirectoryExtensions(), "Python");
                Assume.That(Directory.Exists(expected), "BHoM must be installed (the default folder is not created by this test)");

                EngineQuery.DirectoryEnvironments().Should().Be(expected);
            }
            finally
            {
                Environment.SetEnvironmentVariable(TestEnvironment.ExtensionsVariable, redirected);
            }
        }

        [Test]
        public void DirectoryEnvironments_HonoursOverrideAndCreatesIt()
        {
            string? redirected = Environment.GetEnvironmentVariable(TestEnvironment.ExtensionsVariable);
            string custom = Path.Combine(TestEnvironment.Root, "custom_" + Guid.NewGuid().ToString("N"));
            try
            {
                Environment.SetEnvironmentVariable(TestEnvironment.ExtensionsVariable, custom);

                EngineQuery.DirectoryEnvironments().Should().Be(custom);
                Directory.Exists(custom).Should().BeTrue();
                EngineQuery.DirectoryTools().Should().Be(Path.Combine(custom, "tools"));
                EngineQuery.UVExecutable().Should().Be(Path.Combine(custom, "tools", "uv.exe"));
            }
            finally
            {
                Environment.SetEnvironmentVariable(TestEnvironment.ExtensionsVariable, redirected);
            }
        }

        [Test]
        public void TestsAreIsolatedFromProgramData()
        {
            EngineQuery.DirectoryEnvironments().Should().StartWith(TestEnvironment.Root);
        }
    }
}
