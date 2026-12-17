FROM ghcr.io/astral-sh/uv:python3.12-bookworm@sha256:36e32fef1746d2e82b80f59c0a9a72ba0d96244cb55a80107d7f918c08954454 AS build
# Pin to a specific version of uv. The python3.12-bookworm image above stopped
# getting uv updates at 0.9.x, which can't read the current uv.lock.
COPY --from=ghcr.io/astral-sh/uv:0.12.13@sha256:b485bd65cc2cf1c9a93b3554012c9c3778cf7b1b5fd3d3096ce9e1226c97e1e6 /uv /uvx /usr/local/bin/

ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=0
ARG TARGETARCH
WORKDIR /app
RUN --mount=type=cache,id=apt-cache-${TARGETARCH},target=/var/cache/apt,sharing=locked \
    --mount=type=cache,id=apt-lib-${TARGETARCH},target=/var/lib/apt,sharing=locked \
    apt-get update && apt-get install -y cmake gcc portaudio19-dev --no-install-recommends
    # && rm -rf /var/lib/apt/lists/*
COPY uv.lock pyproject.toml /app/
RUN --mount=type=cache,id=uv-cache-${TARGETARCH},target=/root/.cache/uv \
    uv sync --no-install-project --no-editable
COPY . /app
RUN --mount=type=cache,id=uv-cache-${TARGETARCH},target=/root/.cache/uv \
    uv sync --no-editable --extra hue

FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS sendspin
ENV LEDFX_HTTP_ADDRESS_FILE=/home/ledfx/ledfx-config/.http-address
ENV HOME=/home/ledfx PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1 LEDFX_SENDSPIN_ONLY=1
# The Launchpad plugin imports RtMidi at startup, even without audio devices.
RUN apt-get update && apt-get install -y --no-install-recommends libasound2t64 \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 1000 ledfx && useradd --uid 1000 --gid 1000 --create-home ledfx \
    && install -d -o ledfx -g ledfx /home/ledfx/ledfx-config
WORKDIR /home/ledfx
COPY --from=build /app/.venv /app/.venv
# Built from the pinned frontend submodule by build_sendspin_ui.sh.
COPY frontend/build/ /app/.venv/lib/python3.12/site-packages/ledfx_frontend/
USER ledfx
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s \
    CMD python -c "import json,os,urllib.request as req; addr=open(os.environ['LEDFX_HTTP_ADDRESS_FILE']).read(); direct=req.build_opener(req.ProxyHandler({})); exit(not json.load(direct.open(f'http://{addr}/api/info', timeout=4))['features']['sendspin'])"
EXPOSE 8888/tcp
# LedFx handles KeyboardInterrupt for graceful shutdown when running as PID 1.
STOPSIGNAL SIGINT
ENTRYPOINT ["ledfx", "-c", "/home/ledfx/ledfx-config"]

FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS runner
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=0
ARG TARGETARCH
RUN --mount=type=cache,id=apt-cache-${TARGETARCH},target=/var/cache/apt,sharing=locked \
    --mount=type=cache,id=apt-lib-${TARGETARCH},target=/var/lib/apt,sharing=locked \
    apt-get update && apt-get install -y libportaudio2 pulseaudio --no-install-recommends && rm -rf /var/lib/apt/lists/*
ENV HOME="/home/ledfx"
ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONUNBUFFERED=1
ENV PULSE_SERVER="unix:$HOME/.config/pulse/pulseaudio.socket"
ENV PULSE_COOKIE="$HOME/.config/pulse/cookie"
RUN groupadd --gid 1000 ledfx \
  && useradd --uid 1000 --gid 1000 --create-home --home-dir "$HOME" ledfx \
  && usermod -aG audio,pulse,pulse-access ledfx \
  && chown -R ledfx:ledfx "$HOME"
WORKDIR "$HOME"
COPY ./ledfx_docker/pulse /etc/pulse
COPY --chmod=755 --chown=1000:1000 ./ledfx_docker/start.sh $HOME/start.sh
COPY --from=build --chown=1000:1000 /app/.venv /app/.venv
ARG GITHUB_SHA
ARG IS_RELEASE
ENV GITHUB_SHA=$GITHUB_SHA
ENV IS_RELEASE=$IS_RELEASE
USER ledfx
HEALTHCHECK --interval=60s --timeout=3s --start-period=3s --retries=3 \
  CMD pactl info > /dev/null 2>&1 || exit 1
EXPOSE 8888/tcp
ENTRYPOINT ["/home/ledfx/start.sh"]
LABEL org.opencontainers.image.source="https://github.com/LedFx/LedFx"
LABEL org.opencontainers.image.description="LedFx makes your LEDs dance to audio"
#build with "docker build -f ledfx_docker/Dockerfile -t ledfx ."
