FROM python:3.12.13-slim-bookworm@sha256:4766d8b510c428e595d74b9cc5bbb2fae8e26316fffb4adc89908d79aacd58a2 AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 UV_LINK_MODE=copy \
    HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 \
    HF_HUB_DISABLE_IMPLICIT_TOKEN=1 DO_NOT_TRACK=1 TORCH_DEVICE_BACKEND_AUTOLOAD=0 \
    OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 HOME=/tmp \
    HF_HOME=/tmp/hf MPLCONFIGDIR=/tmp/mpl
RUN pip install --no-cache-dir uv==0.13.6 && useradd --uid 10001 --no-create-home spike2
WORKDIR /app
COPY spikes/layout-semantic/pyproject.toml spikes/layout-semantic/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
ENV PATH="/app/.venv/bin:$PATH"

FROM base AS test
RUN uv sync --frozen --no-install-project
COPY spikes/layout-semantic/spike2 ./spike2
COPY spikes/layout-semantic/trusted-assets.json ./trusted-assets.json
COPY spikes/layout-semantic/tests ./tests
USER 10001:10001
CMD ["python", "-m", "pytest", "-q", "-p", "no:cacheprovider", "-m", "not integration"]

FROM base AS docling
# English OCR is explicitly selected. Native binaries/dictionaries are inventoried in-image.
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-eng libglib2.0-0 libgl1 \
    && rm -rf /var/lib/apt/lists/*
RUN uv sync --frozen --no-dev --extra docling --no-install-project \
    && dpkg-query -W > /app/debian-packages.txt \
    && find /usr/share/tesseract-ocr -type f -exec sha256sum {} \; > /app/ocr-assets.sha256
COPY spikes/layout-semantic/spike2 ./spike2
COPY spikes/layout-semantic/trusted-assets.json ./trusted-assets.json
USER 10001:10001
ENTRYPOINT ["python", "-m", "spike2.worker"]

FROM python:3.12.13-slim-bookworm@sha256:4766d8b510c428e595d74b9cc5bbb2fae8e26316fffb4adc89908d79aacd58a2 AS engine-build
RUN apt-get update && apt-get install -y --no-install-recommends cmake build-essential ca-certificates \
    && rm -rf /var/lib/apt/lists/*
ADD --checksum=sha256:2afd713a904ef05cc8fc77dd9a9bbdbd9090e4358c3cec08460200980757e8d9 https://codeload.github.com/ggml-org/llama.cpp/tar.gz/89a6a4704c2097f393ae644b0d8ede617e588639 /tmp/llama.tar.gz
RUN mkdir /src && tar xzf /tmp/llama.tar.gz -C /src --strip-components=1 \
    && cmake -S /src -B /build -DCMAKE_BUILD_TYPE=Release \
      -DGGML_CPU=ON -DGGML_NATIVE=OFF -DGGML_BLAS=OFF \
      -DGGML_CUDA=OFF -DGGML_METAL=OFF -DGGML_VULKAN=OFF -DGGML_RPC=OFF \
      -DGGML_BACKEND_DL=OFF -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF \
      -DLLAMA_BUILD_TOOLS=ON -DLLAMA_BUILD_SERVER=ON -DLLAMA_BUILD_APP=OFF \
      -DLLAMA_BUILD_UI=OFF -DLLAMA_USE_PREBUILT_UI=OFF -DLLAMA_CONNECT=OFF \
      -DLLAMA_OPENSSL=OFF -DLLAMA_SUBPROCESS=OFF \
    && cmake --build /build --target llama-server --parallel 4

FROM base AS semantic
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=engine-build /build/bin/ /engine/
COPY --from=engine-build /src/LICENSE /engine/LICENSE
RUN sha256sum /engine/* > /app/engine.sha256 && dpkg-query -W > /app/debian-packages.txt
ENV LD_LIBRARY_PATH=/engine
COPY spikes/layout-semantic/spike2 ./spike2
COPY spikes/layout-semantic/trusted-assets.json ./trusted-assets.json
USER 10001:10001
ENTRYPOINT ["python", "-m", "spike2.semantic_smoke"]

FROM docling AS docling-audit
USER root
RUN apt-get update && apt-get install -y --no-install-recommends strace \
    && rm -rf /var/lib/apt/lists/*
USER 10001:10001
ENTRYPOINT ["python", "-m", "spike2.audit", "docling"]

FROM semantic AS semantic-audit
USER root
RUN apt-get update && apt-get install -y --no-install-recommends strace \
    && rm -rf /var/lib/apt/lists/*
USER 10001:10001
ENTRYPOINT ["python", "-m", "spike2.audit", "nuextract"]
