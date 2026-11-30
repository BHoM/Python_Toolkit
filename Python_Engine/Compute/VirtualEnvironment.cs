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
using BH.oM.Python;
using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.IO;
using System.Text.RegularExpressions;

namespace BH.Engine.Python
{
    public static partial class Compute
    {
        // matches a static `version = "x"` line, capturing any trailing comment so it can be preserved when re-stamping
        private static readonly Regex m_VersionField = new Regex(@"(?m)^(?<prefix>[ \t]*version[ \t]*=[ \t]*)(?<quote>['""])(?<value>[^'""\r\n]*)\k<quote>(?<suffix>[ \t]*(?:#[^\r\n]*)?)(?=\r?$)");

        /***************************************************/

        [Description("Create a Python Virtual Environment of a given version and name.")]
        [Input("version", "The version of Python to use for this environment.")]
        [Input("name", "The name of this venv.")]
        [Input("reload", "Reload the virtual environment rather than recreating it, if it already exists.")]
        [Output("venv", "The resultant venv.")]
        public static PythonEnvironment VirtualEnvironment(string version, string name, bool reload = true)
        {
            if (Query.VirtualEnvironmentExists(name))
            {
                if (reload)
                {
                    PythonEnvironment existingVenv = new PythonEnvironment() { Executable = Query.VirtualEnvironmentExecutable(name), Name = name };
                    string existingVersion = Query.Version(existingVenv);
                    if (existingVersion == null || (existingVersion != version && !existingVersion.StartsWith(version + ".", StringComparison.Ordinal)))
                    {
                        BH.Engine.Base.Compute.RecordError($"The requested environment already exists using Python {existingVersion}, but is being requested with Python {version}. Either provide a different name, a matching version, or remove the existing environment.");
                        return null;
                    }
                    return existingVenv;
                }
                else
                {
                    RemoveVirtualEnvironment(name: name, run: true);
                }
            }

            InstallUV(true); // ensure UV is installed

            string directory = Path.Combine(Query.DirectoryEnvironments(), name);
            Directory.CreateDirectory(directory);

            if (RunUV($"venv \"{Path.Combine(directory, ".venv")}\" --python \"{version}\"", startDirectory: directory).Item3 != 0)
                return null;

            PythonEnvironment venv = new PythonEnvironment() { Executable = Query.VirtualEnvironmentExecutable(name), Name = name };

            InstallJupyterKernel(venv: venv);

            return venv;
        }

        [Description("Create (or update) a Python virtual environment from a toolkit's pyproject.toml, deployed in the BHoM Python environments directory (i.e. <DirectoryEnvironments>/<ToolkitName>/pyproject.toml). " +
            "The project's version is stamped with the current BHoM version, any local toolkit dependencies declared in [tool.uv.sources] are checked to be present, then the environment is synchronised using UV (including all extras and the default dependency groups) and registered as a Jupyter kernel.")]
        [Input("tomlFile", "The path to a TOML file containing venv configuration.")]
        [Input("reload", "Update the existing virtual environment in place (fast) rather than deleting and recreating it, if it already exists.")]
        [Output("venv", "The resultant venv.")]
        public static PythonEnvironment VirtualEnvironment(string tomlFile, bool reload = true)
        {
            if (string.IsNullOrWhiteSpace(tomlFile) || !File.Exists(tomlFile))
            {
                Base.Compute.RecordError($"TOML file not found at {tomlFile}");
                return null;
            }

            tomlFile = Path.GetFullPath(tomlFile);
            string directory = Path.GetDirectoryName(tomlFile);
            string name = Path.GetFileName(directory);

            string expectedDirectory = Path.Combine(Query.DirectoryEnvironments(), name);
            if (!string.Equals(directory, expectedDirectory, StringComparison.OrdinalIgnoreCase))
            {
                Base.Compute.RecordError($"The TOML file must be deployed within the BHoM Python environments directory, at {Path.Combine(expectedDirectory, "pyproject.toml")}. For development outside this directory, run `uv sync` from the project folder instead.");
                return null;
            }

            // a package must have an associated TOML file, a README.md and a src/<package_name>
            string readmeFile = Path.Combine(directory, "README.md");
            if (!File.Exists(readmeFile))
            {
                Base.Compute.RecordError($"README.md file not found at {readmeFile}");
                return null;
            }

            string packageName = StampVersion(tomlFile, Base.Query.BHoMVersion());
            if (packageName == null)
                return null;

            string packageFile = Path.Combine(directory, "src", packageName, "__init__.py");
            if (!File.Exists(packageFile))
            {
                Base.Compute.RecordError($"A Python package must contain a .\\src\\{packageName}\\__init__.py file.");
                return null;
            }

            if (!CheckLocalSources(tomlFile))
                return null;

            if (Query.VirtualEnvironmentExists(name) && !reload)
                RemoveVirtualEnvironment(name: name, run: true);

            InstallUV(true); // ensure UV is installed

            if (RunUV("sync --all-extras", startDirectory: directory).Item3 != 0)
                return null;

            PythonEnvironment venv = new PythonEnvironment() { Executable = Query.VirtualEnvironmentExecutable(name), Name = name };
            if (venv.Executable == null)
                return null;

            InstallJupyterKernel(venv: venv);

            return venv;
        }

        /***************************************************/
        /****  Private methods                          ****/
        /***************************************************/

        // A TOML table's content, from its header up to the next table header.
        private static Match TomlTable(string toml, string table)
        {
            return Regex.Match(toml, @"(?ms)^[ \t]*\[" + Regex.Escape(table) + @"\][ \t]*(?:#[^\r\n]*)?\r?\n(?<content>.*?)(?=^[ \t]*\[|\z)");
        }

        /***************************************************/

        // Set the static [project] version to the given version, preserving formatting and comments. Returns the [project] name, or null on failure.
        private static string StampVersion(string tomlFile, string version)
        {
            string toml = File.ReadAllText(tomlFile);
            Match project = TomlTable(toml, "project");
            string packageName = Regex.Match(project.Groups["content"].Value,
                @"(?m)^[ \t]*name[ \t]*=[ \t]*['""](?<name>[^'""\r\n]+)['""]").Groups["name"].Value;
            if (!project.Success || string.IsNullOrWhiteSpace(packageName))
            {
                Base.Compute.RecordError($"A [project] section with a package name is required in {tomlFile}.");
                return null;
            }

            Group content = project.Groups["content"];
            Match versionField = m_VersionField.Match(content.Value);
            if (!versionField.Success)
            {
                Base.Compute.RecordError($"A static [project] version is required in {tomlFile}.");
                return null;
            }

            if (versionField.Groups["value"].Value != version)
            {
                string quote = versionField.Groups["quote"].Value;
                string updatedProject = m_VersionField.Replace(content.Value,
                    match => match.Groups["prefix"].Value + quote + version + quote + match.Groups["suffix"].Value, 1);
                File.WriteAllText(tomlFile, toml.Substring(0, content.Index) + updatedProject + toml.Substring(content.Index + content.Length));
            }

            return packageName;
        }

        /***************************************************/

        // Ensure every local path declared in [tool.uv.sources] exists (i.e. dependent BHoM toolkits are installed), following
        // the whole dependency chain (dependencies of dependencies), and stamp the versions of deployed toolkits along the way.
        private static bool CheckLocalSources(string tomlFile)
        {
            HashSet<string> visited = new HashSet<string>(StringComparer.OrdinalIgnoreCase) { Path.GetDirectoryName(tomlFile) };
            return CheckLocalSources(tomlFile, new List<string> { Path.GetFileName(Path.GetDirectoryName(tomlFile)) }, visited);
        }

        /***************************************************/

        private static bool CheckLocalSources(string tomlFile, List<string> chain, HashSet<string> visited)
        {
            string directory = Path.GetDirectoryName(tomlFile);
            Match sources = TomlTable(File.ReadAllText(tomlFile), "tool.uv.sources");
            if (!sources.Success)
                return true;

            bool success = true;
            MatchCollection entries = Regex.Matches(sources.Groups["content"].Value,
                @"(?m)^[ \t]*(?<name>[A-Za-z0-9_.\-]+)[ \t]*=[ \t]*\{[^}\r\n]*\bpath[ \t]*=[ \t]*['""](?<path>[^'""\r\n]+)['""]");
            foreach (Match entry in entries)
            {
                string dependencyName = entry.Groups["name"].Value;
                string dependencyDirectory = Path.GetFullPath(Path.Combine(directory, entry.Groups["path"].Value));
                string dependencyToml = Path.Combine(dependencyDirectory, "pyproject.toml");

                // each toolkit is only checked once, which also guards against circular dependencies
                if (!visited.Add(dependencyDirectory))
                    continue;

                List<string> dependencyChain = new List<string>(chain) { dependencyName };
                if (!File.Exists(dependencyToml))
                {
                    string via = chain.Count > 1 ? $" (required via {string.Join(" -> ", dependencyChain)})" : "";
                    Base.Compute.RecordError($"{chain[chain.Count - 1]} depends on {dependencyName}{via}, which was not found at {dependencyDirectory}. Install (or build) the BHoM toolkit providing {dependencyName} first.");
                    success = false;
                    continue;
                }

                // only stamp deployed toolkits; never modify source repositories
                if (dependencyDirectory.StartsWith(Query.DirectoryEnvironments(), StringComparison.OrdinalIgnoreCase))
                    success &= StampVersion(dependencyToml, Base.Query.BHoMVersion()) != null;

                success &= CheckLocalSources(dependencyToml, dependencyChain, visited);
            }

            return success;
        }
    }
}
