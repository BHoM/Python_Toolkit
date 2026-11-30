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

using BH.oM.Base.Attributes;
using System.Collections.Generic;
using System.ComponentModel;
using System.IO;

namespace BH.Engine.Python
{
    public static partial class Query
    {
        [Description("The BHoM-managed UV executable. UV installations on PATH are not used.")]
        [Output("executable", "The path to uv.exe in the BHoM tools directory.")]
        public static string UVExecutable()
        {
            return Path.Combine(DirectoryTools(), "uv.exe");
        }

        [Description("The version of UV that BHoM installs and expects. Pinning this keeps environment creation reproducible across machines.")]
        [Output("version", "The pinned UV version.")]
        public static string UVVersion()
        {
            return "0.13.10";
        }

        [Description("Environment variables applied to every BHoM-managed UV call. These keep UV-managed Python interpreters, the package cache and UV tools inside the BHoM tools directory, so environments work for every user on the machine and RemoveUV removes everything. Variables already set in the current process are respected and not overridden.")]
        [Output("variables", "The environment variables to apply when running UV.")]
        public static Dictionary<string, string> UVEnvironmentVariables()
        {
            string tools = DirectoryTools();
            Dictionary<string, string> defaults = new Dictionary<string, string>
            {
                { "UV_PYTHON_INSTALL_DIR", Path.Combine(tools, "python") },
                { "UV_CACHE_DIR", Path.Combine(tools, "cache") },
                { "UV_TOOL_DIR", Path.Combine(tools, "uvtools") },
                { "UV_TOOL_BIN_DIR", Path.Combine(tools, "uvtools", "bin") },
                { "UV_NO_MODIFY_PATH", "1" },
                { "UV_PYTHON_PREFERENCE", "managed" },
            };

            Dictionary<string, string> result = new Dictionary<string, string>();
            foreach (KeyValuePair<string, string> variable in defaults)
            {
                if (string.IsNullOrEmpty(System.Environment.GetEnvironmentVariable(variable.Key)))
                    result[variable.Key] = variable.Value;
            }
            return result;
        }
    }
}
