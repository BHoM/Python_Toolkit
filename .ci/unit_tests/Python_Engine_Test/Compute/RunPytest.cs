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
using FluentAssertions;
using EngineCompute = BH.Engine.Python.Compute;
using EngineQuery = BH.Engine.Python.Query;

namespace BH.Tests.Engine.Python.Compute
{
    [NonParallelizable]
    public class RunPytest : Base
    {
        private void PrepareTests()
        {
            // pytest comes from the shared UV cache (set up by TestEnvironment), so this is fast after the first run
            SetVariable("UV_CACHE_DIR", Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "uv", "cache"));
            Run(EngineQuery.UVExecutable(), "pip", "install", "--python", m_Environment.Executable, "pytest");
            Directory.CreateDirectory(Path.Combine(m_Root, "tests"));
            File.WriteAllText(Path.Combine(m_Root, "tests", "test_sample.py"),
                "import os\n\n"
                + "def test_passes():\n    assert True\n\n"
                + "def test_fails():\n    assert False, 'expected failure'\n\n"
                + "def test_analytics_disabled():\n    assert os.environ.get('DISABLE_BHOM_ANALYTICS') == '1'\n");
        }

        [Test]
        public void RunPytest_ReportsFailures()
        {
            PrepareTests();

            var result = EngineCompute.RunPytest(m_Root, run: true);

            result.Should().NotBeNull();
            result.Item1.Should().BeFalse();
            result.Item2.Should().Be(1);
            result.Item3.Should().Contain("expected failure").And.Contain("1 failed, 2 passed");
            File.Exists(result.Item4).Should().BeTrue();
            File.ReadAllText(result.Item4).Should().Contain("test_fails");
        }

        [Test]
        public void RunPytest_PassesArgumentsAndAcceptsEnvironment()
        {
            PrepareTests();

            var result = EngineCompute.RunPytest(m_Environment, "-k \"passes or analytics\"", run: true);

            result.Item1.Should().BeTrue(result.Item3);
            result.Item2.Should().Be(0);
            result.Item3.Should().Contain("2 passed");
            AssertNoErrors();
        }

        [Test]
        public void RunPytest_NotRunRecordsNote()
        {
            EngineCompute.RunPytest(m_Root, run: false).Should().BeNull();

            BH.Engine.Base.Query.CurrentEvents().Should().Contain(e => e.Type == EventType.Note && e.Message.Contains("pytest"));
        }

        [Test]
        public void RunPytest_MissingEnvironmentRecordsError()
        {
            string directory = Path.Combine(m_Root, "no_venv");
            Directory.CreateDirectory(directory);

            EngineCompute.RunPytest(directory, run: true).Should().BeNull();

            BH.Engine.Base.Query.CurrentEvents().Should().Contain(e => e.Type == EventType.Error && e.Message.Contains("No virtual environment"));
        }
    }
}
