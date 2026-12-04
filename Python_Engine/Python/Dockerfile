# syntax=docker/dockerfile:1

# keep the UV version in sync with BH.Engine.Python.Query.UVVersion()
FROM ghcr.io/astral-sh/uv:0.13.10 AS uv
FROM mcr.microsoft.com/dotnet/aspnet:10.0-bookworm-slim AS dotnet

FROM python:3.10-slim-bookworm

COPY --from=uv /uv /opt/BHoM/Extensions/Python/tools/uv
COPY --from=dotnet /usr/share/dotnet /usr/share/dotnet

ENV DOTNET_ROOT=/usr/share/dotnet \
    PYTHONNET_RUNTIME=coreclr \
    UV_PYTHON_DOWNLOADS=never \
    UV_LINK_MODE=copy \
    PATH="/opt/BHoM/Extensions/Python/python_toolkit/.venv/bin:/opt/BHoM/Extensions/Python/tools:/usr/share/dotnet:${PATH}" \
    PYTHONPATH="/opt/BHoM/Assemblies"

WORKDIR /opt/BHoM/Extensions/Python/python_toolkit

# Requires the bhom-assemblies named build context.
COPY --from=bhom-assemblies . /opt/BHoM/Assemblies

COPY pkgs /opt/BHoM/Extensions/Python/

RUN /opt/BHoM/Extensions/Python/tools/uv sync --no-dev --no-editable --all-extras \
    && /opt/BHoM/Extensions/Python/tools/uv pip install --python .venv/bin/python \
        ../python_toolkit_units ../python_toolkit_data ../python_toolkit_plot ../python_toolkit_ui
