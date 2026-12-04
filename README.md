[![License: LGPL v3](https://img.shields.io/badge/License-LGPL%20v3-blue.svg)](https://www.gnu.org/licenses/lgpl-3.0)

# Python_Toolkit

The Python_Toolkit manages the Python environments used by BHoM, and provides `python_toolkit`: the root Python
package that every BHoM Python toolkit builds on (logging, usage analytics, BHoM conversion, the C#-callable wrapper
and the shared code and visual style rules).

Environments are managed with [uv](https://docs.astral.sh/uv/), driven from C# (`BH.Engine.Python`), so they can be
created, updated, tested and removed from any BHoM UI.

## Packages

Each folder in [Python_Engine/Python/pkgs](Python_Engine/Python/pkgs) is a standalone package that can later move to
its own repository.

| Package | What it provides | Depends on |
| --- | --- | --- |
| [`python_toolkit`](Python_Engine/Python/pkgs/python_toolkit) | logging, analytics, BHoM conversion, shared style rules, scaffolding | standard library only |
| [`python_toolkit_units`](Python_Engine/Python/pkgs/python_toolkit_units) | unit conversion | standard library only |
| [`python_toolkit_data`](Python_Engine/Python/pkgs/python_toolkit_data) | time series, cardinal directions, decay rates, string helpers | core, numpy, pandas |
| [`python_toolkit_plot`](Python_Engine/Python/pkgs/python_toolkit_plot) | matplotlib and plotly plotting | core, data |
| [`python_toolkit_ui`](Python_Engine/Python/pkgs/python_toolkit_ui) | tkinter windows and widgets | core, plot |

The core never depends on another package; tests enforce this.

### Moving from the single-package layout

| Before | Now |
| --- | --- |
| `python_toolkit.bhom_tkinter` / `python_toolkit[ui]` | `python_toolkit_ui` |
| `python_toolkit.plot` / `python_toolkit[plot]` | `python_toolkit_plot` |
| `python_toolkit.helpers` | `python_toolkit_data` |
| `python_toolkit.units` | `python_toolkit_units` |

There are no compatibility shims. A toolkit depending on one of these adds it to `dependencies` and
`[tool.uv.sources]`, writing the path to `python_toolkit` in lower case.

## How it fits together

```
C:\ProgramData\BHoM\Extensions\Python\
├── tools\                      uv.exe (pinned version), plus the Python interpreters and package cache it manages
├── python_toolkit\             the root toolkit
│   ├── pyproject.toml          standard-library core + optional "clr" and "graph" extras
│   ├── ruff.toml               the shared formatting/linting standard
│   └── .venv\                  created by InstallPythonToolkitVenv (core only)
├── python_toolkit_ui\          each sibling package has its own folder (and .venv, if one is created)
├── ...
└── <Other>_Toolkit\            deployed by building that toolkit
    ├── pyproject.toml          depends on python_toolkit via [tool.uv.sources] path = "...\python_toolkit"
    └── .venv\                  its own environment, with its own Python version
```

- **Every toolkit is a standalone uv project** with its own `.venv` and Python version. Shared code is not copied:
  each toolkit lists `python_toolkit` (and any other package it needs) as a dependency, installed from the deployed
  folder through a [uv path source](https://docs.astral.sh/uv/concepts/projects/dependencies/#path). This is why the
  root package supports every Python from 3.10 and has no required third-party dependencies.
- **Building** `Python_Engine` copies each package into the folder above, and the DLLs into
  `C:\ProgramData\BHoM\Assemblies`. Pass `-p:BHoMSkipDeploy=true` to build without deploying.
- **Creating an environment** (`Compute.VirtualEnvironment(tomlFile)`) stamps the toolkit's version with the BHoM
  version, checks that the packages it depends on are deployed, runs `uv sync`, and registers a Jupyter kernel.

## Using it from C#

| Method | Purpose |
| --- | --- |
| `Compute.InstallUV(run)` | Install the pinned uv (`Query.UVVersion()`) into the tools folder. Called automatically when needed. |
| `Compute.InstallPythonToolkitVenv(run, reload)` | Create or update the `python_toolkit` (core) environment. |
| `Compute.VirtualEnvironment(tomlFile, reload)` | Create or update any deployed toolkit's environment from its `pyproject.toml`. |
| `Compute.VirtualEnvironment(version, name, reload)` | Create a bare environment with a given Python version. |
| `Compute.RunPytest(toolkitDirectory or venv, arguments, run)` | Run a toolkit's pytest suite. Returns pass/fail, exit code, output and a JUnit XML report. |
| `Compute.CreateToolkit(name, targetDirectory, pythonVersion, dependencies, extras, run)` | Scaffold a new Python toolkit (see below). |
| `Compute.BuildDocumentation(toolkitDirectory, run)` | Build a toolkit's HTML documentation from its docstrings. |
| `Compute.UpdateBHoMPackages(venv)` | Re-sync an environment with its `pyproject.toml`. |
| `Compute.RunCommandStdout(command, ...)` | Run a command, returning stdout, stderr and the exit code (-1 on timeout). |
| `Compute.RunPythonString(venv, script)` | Run a Python script in an environment and return its output. |
| `Compute.RemoveVirtualEnvironment` / `RemoveJupyterKernel` / `RemoveUV` / `RemoveEverything` | Clean up. Toolkit code is always kept. |

Methods with side effects take `run = false` by default. When not run, they record a note describing what would
happen.

uv is only ever run from the BHoM tools folder, never from `PATH`. Its interpreters and cache are kept in that
folder too, so environments work for every user on the machine and `RemoveUV` removes everything uv installed.

## Creating a new Python toolkit

From C# (`Compute.CreateToolkit`), from VS Code (the *Python: new toolkit* task), or from a terminal:

```powershell
cd Python_Engine/Python
uv run bhom-new-toolkit Wind_Toolkit --output C:/repos/Wind_Toolkit/Wind_Toolkit_Engine/Python --python 3.11 --depends-on python_toolkit_plot
```

This generates a ready-to-use project with a `pyproject.toml`, an example module (logging and usage analytics),
pytest tests, Sphinx documentation and the shared ruff configuration. It also prints the csproj snippet that deploys
the toolkit when it is built. See the [python_toolkit README](Python_Engine/Python/pkgs/python_toolkit/README.md) for the
conventions.

## Developing this repository

Prerequisites: BHoM installed in `C:\ProgramData\BHoM`, the .NET SDK, and [uv](https://docs.astral.sh/uv/).

**In VS Code**, open the repository folder and accept the recommended extensions, then:

- `Ctrl+Shift+B` builds the solution without deploying (*C#: build and deploy to BHoM* deploys).
- *Tasks: Run Test Task* runs the C# tests or the Python tests. The Python tests also appear in the Testing panel
  once *Python: sync* has created `Python_Engine/Python/.venv`.

**From a terminal:**

```powershell
cd Python_Engine/Python
.\scripts\setup_dev.ps1                       # once: enable the git hooks and create .venv
uv run pytest                                 # every package; add -m "not slow" to skip end-to-end tests
uv run ruff format; uv run ruff check --fix

dotnet build Python_Toolkit.sln -p:BHoMSkipDeploy=true                                  # from the repository root
dotnet test .ci/unit_tests/Python_Engine_Test/Python_Engine_Test.csproj --filter "Category!=Integration"
dotnet test .ci/unit_tests/Python_Engine_Test/Python_Engine_Test.csproj --filter "Category=Integration"   # end to end
```

**New or changed behaviour must come with pytest tests.** Pull requests need 80% coverage of changed lines.

### Local copy and installed copy

You work in the repository, using `Python_Engine/Python/.venv`, where every package is installed in editable mode.
BHoM users run the copy in `C:\ProgramData\BHoM\Extensions\Python`. After `setup_dev.ps1`, the git hooks keep that
copy in step with your commits:

| Hook | What happens |
| --- | --- |
| pre-commit | ruff checks the staged Python files (nothing is modified) |
| post-commit, post-merge, rebase | the **last commit** is installed into the extensions directory; uncommitted edits are not |
| pre-push | the tests run |

- To try uncommitted edits in BHoM: `uv run python scripts/deploy.py --working-tree`.
- To stop hooks installing: set `BHOM_SKIP_DEPLOY=1`. To install elsewhere: set `BHOM_PYTHON_EXTENSIONS_DIR`.
- Existing `.venv` folders are kept, and re-synchronised when a `pyproject.toml` changes.
- `DEPLOYED.json` in each installed package records which commit it came from.
- Switching branches does not install anything. Building `Python_Engine` in Visual Studio installs the files on disk.

The C# tests never touch `C:\ProgramData\BHoM\Extensions\Python`; they redirect it to a temporary folder.

## Want to contribute? ##

BHoM is an open-source project and would be nothing without its community. Take a look at our contributing guidelines and tips [here](https://github.com/BHoM/BHoM/blob/main/CONTRIBUTING.md).


## Licence ##

BHoM is free software licenced under GNU Lesser General Public Licence - [https://www.gnu.org/licenses/lgpl-3.0.html](https://www.gnu.org/licenses/lgpl-3.0.html)  
Each contributor holds copyright over their respective contributions.
The project versioning (Git) records all such contribution source information.
See [LICENSE](https://github.com/BHoM/BHoM/blob/main/LICENSE) and [COPYRIGHT_HEADER](https://github.com/BHoM/BHoM/blob/main/COPYRIGHT_HEADER.txt).
