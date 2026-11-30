[![License: LGPL v3](https://img.shields.io/badge/License-LGPL%20v3-blue.svg)](https://www.gnu.org/licenses/lgpl-3.0)

# Python_Toolkit

The Python_Toolkit manages the Python environments used by BHoM, and provides `python_toolkit`: the root Python
package that every BHoM Python toolkit builds on (logging, usage analytics, BHoM JSON conversion and the
C#-callable wrapper).

Environments are managed with [uv](https://docs.astral.sh/uv/), driven from C# (`BH.Engine.Python`), so they can be
created, updated, tested and removed from any BHoM UI.

## How it fits together

```
C:\ProgramData\BHoM\Extensions\Python\
├── tools\                      uv.exe (pinned version), plus the Python interpreters and package cache it manages
├── Python_Toolkit\             deployed by building this repository
│   ├── pyproject.toml          root package: standard-library core + optional extras
│   ├── ruff.toml               the shared formatting/linting standard
│   └── .venv\                  created by InstallPythonToolkitVenv
└── <Other>_Toolkit\            deployed by building that toolkit
    ├── pyproject.toml          depends on python_toolkit via [tool.uv.sources] path = "...\Python_Toolkit"
    └── .venv\                  its own environment, with its own Python version
```

- **Every toolkit is a standalone uv project** with its own `.venv` and Python version. Shared code is not copied:
  each toolkit lists `python_toolkit` (and any other toolkit it needs) as a dependency, installed from the deployed
  folder through a [uv path source](https://docs.astral.sh/uv/concepts/projects/dependencies/#path). This is why the
  root package supports every Python from 3.10 and has no required third-party dependencies.
- **Building** a toolkit's `_Engine` project copies its `Python` folder into the folder above, and its DLLs into
  `C:\ProgramData\BHoM\Assemblies`. Pass `-p:BHoMSkipDeploy=true` to build without deploying.
- **Creating the environment** (`Compute.VirtualEnvironment(tomlFile)`) stamps the toolkit's version with the BHoM
  version, checks that the toolkits it depends on are deployed, runs `uv sync`, and registers a Jupyter kernel.

## Using it from C#

| Method | Purpose |
| --- | --- |
| `Compute.InstallUV(run)` | Install the pinned uv (`Query.UVVersion()`) into the tools folder. Called automatically when needed. |
| `Compute.InstallPythonToolkitVenv(run, reload)` | Create or update the `Python_Toolkit` environment. |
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
uv run bhom-new-toolkit Wind_Toolkit --output C:/repos/Wind_Toolkit/Wind_Toolkit_Engine/Python --python 3.11
```

This generates a ready-to-use project with a `pyproject.toml`, an example module (logging and usage analytics),
pytest tests, Sphinx documentation and the shared ruff configuration. It also prints the csproj snippet that deploys
the toolkit when it is built. See [Python_Engine/Python/README.md](Python_Engine/Python/README.md) for the
conventions.

## Developing this repository

Prerequisites: BHoM installed in `C:\ProgramData\BHoM`, the .NET SDK, and [uv](https://docs.astral.sh/uv/).

**In VS Code**, open the repository folder and accept the recommended extensions, then:

- `Ctrl+Shift+B` builds the solution without deploying (*C#: build and deploy to BHoM* deploys).
- *Tasks: Run Test Task* runs the C# tests or the Python tests. The Python tests also appear in the Testing panel
  once *Python: sync* has created `Python_Engine/Python/.venv`.

**From a terminal:**

```powershell
dotnet build Python_Toolkit.sln -p:BHoMSkipDeploy=true
dotnet test .ci/unit_tests/Python_Engine_Test/Python_Engine_Test.csproj --filter "Category!=Integration"
dotnet test .ci/unit_tests/Python_Engine_Test/Python_Engine_Test.csproj --filter "Category=Integration"   # end to end, a few minutes

cd Python_Engine/Python
uv sync --all-extras
uv run pytest
uv run ruff format; uv run ruff check --fix
```

The C# tests never touch `C:\ProgramData\BHoM\Extensions\Python`. They redirect it to a temporary folder through the
`BHOM_PYTHON_EXTENSIONS_DIR` environment variable. The *Integration* tests do the following, end to end, in that
temporary folder:

1. Deploy `Python_Toolkit` and create its environment.
2. Run its pytest suite from C#.
3. Scaffold a downstream toolkit, then create and test its environment.

To format and lint on every commit, run `uv run --project Python_Engine/Python pre-commit install` once.

## Want to contribute? ##

BHoM is an open-source project and would be nothing without its community. Take a look at our contributing guidelines and tips [here](https://github.com/BHoM/BHoM/blob/main/CONTRIBUTING.md).


## Licence ##

BHoM is free software licenced under GNU Lesser General Public Licence - [https://www.gnu.org/licenses/lgpl-3.0.html](https://www.gnu.org/licenses/lgpl-3.0.html)  
Each contributor holds copyright over their respective contributions.
The project versioning (Git) records all such contribution source information.
See [LICENSE](https://github.com/BHoM/BHoM/blob/main/LICENSE) and [COPYRIGHT_HEADER](https://github.com/BHoM/BHoM/blob/main/COPYRIGHT_HEADER.txt).
