FROM python:3.12.13-slim-bookworm@sha256:4766d8b510c428e595d74b9cc5bbb2fae8e26316fffb4adc89908d79aacd58a2 AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 UV_LINK_MODE=copy \
    HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 \
    ORT_DISABLE_TELEMETRY=1 HF_HUB_DISABLE_IMPLICIT_TOKEN=1 DO_NOT_TRACK=1 \
    TORCH_DEVICE_BACKEND_AUTOLOAD=0 \
    OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 DOCJSON_EXAMPLES=/app/examples
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir uv==0.13.6 \
    && useradd --create-home --uid 10001 docjson
WORKDIR /app
COPY spikes/baseline/pyproject.toml spikes/baseline/uv.lock ./
COPY spikes/baseline/src ./src
RUN uv sync --frozen --no-dev
COPY examples ./examples
COPY evals ./evals
COPY bench ./bench
ENV PATH="/app/.venv/bin:$PATH"

FROM base AS test
RUN uv sync --frozen
COPY spikes/baseline/tests ./tests
USER docjson
CMD ["python", "-m", "pytest", "-q", "-p", "no:cacheprovider"]

FROM base AS protected
RUN apt-get update && apt-get install -y --no-install-recommends nftables util-linux \
    && rm -rf /var/lib/apt/lists/*
COPY spikes/baseline/deploy ./deploy
RUN chmod 755 /app/deploy/entrypoint.sh
ENTRYPOINT ["/app/deploy/entrypoint.sh"]
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s CMD setpriv --reuid=10001 --regid=10001 --clear-groups --bounding-set=-all --inh-caps=-all --ambient-caps=-all --no-new-privs python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"
CMD ["docjson", "serve", "--host", "0.0.0.0"]

FROM protected AS model
RUN uv sync --frozen --no-dev --extra gliner

FROM model AS audit
RUN apt-get update && apt-get install -y --no-install-recommends strace tcpdump iproute2 \
    && rm -rf /var/lib/apt/lists/*

FROM protected AS runtime
