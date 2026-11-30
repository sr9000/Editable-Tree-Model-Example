# syntax=docker/dockerfile:1
#
# Containerised build image for EditableTreeModel's PyInstaller one-file
# binary. Application source is NEVER copied into this image — it is
# bind-mounted read-only at run time (see packaging/docker/build.sh) so a
# source-only change never invalidates these layers.
#
# Build:  docker build -t editabletreemodel-build -f packaging/docker/Dockerfile packaging/docker/
# Run:    see packaging/docker/build.sh
FROM python:3.14-slim-trixie

# --- OS libraries PyInstaller's *analysis* phase needs in order to import
# PySide6 (Qt platform plugins), numpy, pandas, and gmpy2 -----------------
# binutils supplies objdump/strip, which PyInstaller shells out to when
# processing ELF binaries during collection.
# libgssapi-krb5-2 was added after a real failure: PyInstaller's
# hook-PySide6.QtNetwork.py imports PySide6.QtNetwork to probe its OpenSSL
# config, and that import chain needs libgssapi_krb5.so.2 (GSS-API/Kerberos,
# a QtNetwork runtime dependency) even though the app itself never touches
# Kerberos.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        libgl1 \
        libegl1 \
        libxkbcommon0 \
        libglib2.0-0 \
        libdbus-1-3 \
        libfontconfig1 \
        libgssapi-krb5-2 \
        binutils \
    && rm -rf /var/lib/apt/lists/*

# Pinned uv image: the same uv version CI and the docs use.
COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /uvx /bin/

# Fixed, in-image environment location (not in-project) so it survives even
# though /src is a read-only bind mount at run time and is not part of this
# image at all.
ENV UV_PROJECT_ENVIRONMENT=/opt/venvs/app \
    UV_LINK_MODE=copy \
    PIP_NO_CACHE_DIR=1

# Bake the locked runtime + build dependencies into the image. The source
# tree is not copied: build.sh bind-mounts it read-only only at run time.
WORKDIR /src
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-default-groups --group build --no-install-project

# The container runs as an arbitrary uid (build.sh passes --user "$(id -u):$(id -g)").
# Nothing at run time may need to write outside /tmp and /out: HOME=/tmp
# gives Qt a writable-by-anyone home (world-writable, sticky bit).
ENV HOME=/tmp

# Call the baked binary directly: `uv run` would probe/sync the project at
# container start, which the read-only /src mount cannot support.
ENTRYPOINT ["/opt/venvs/app/bin/pyinstaller"]
