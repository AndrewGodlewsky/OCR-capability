ARG CUDA_DEVEL=nvidia/cuda:12.8.1-devel-ubuntu24.04@sha256:520292dbb4f755fd360766059e62956e9379485d9e073bbd2f6e3c20c270ed66
ARG CUDA_RUNTIME=nvidia/cuda:12.8.1-runtime-ubuntu24.04@sha256:ebef3c171eeef0298e4eb2e4be843105edf3b8b0ac45e0b43acee358e8046867
FROM ${CUDA_DEVEL} AS cuda-build
RUN apt-get update && apt-get install -y --no-install-recommends cmake build-essential ca-certificates && rm -rf /var/lib/apt/lists/*
ADD --checksum=sha256:2afd713a904ef05cc8fc77dd9a9bbdbd9090e4358c3cec08460200980757e8d9 https://codeload.github.com/ggml-org/llama.cpp/tar.gz/89a6a4704c2097f393ae644b0d8ede617e588639 /tmp/llama.tar.gz
RUN --mount=type=cache,target=/build mkdir /src && tar xzf /tmp/llama.tar.gz -C /src --strip-components=1 \
    && ln -s libcuda.so /usr/local/cuda/lib64/stubs/libcuda.so.1 \
    && cmake -S /src -B /build -DCMAKE_BUILD_TYPE=Release \
      -DCMAKE_EXE_LINKER_FLAGS=-Wl,-rpath-link,/usr/local/cuda/lib64/stubs \
      -DGGML_CPU=ON -DGGML_NATIVE=OFF -DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=120 \
      -DGGML_BLAS=OFF -DGGML_METAL=OFF -DGGML_VULKAN=OFF -DGGML_RPC=OFF -DGGML_BACKEND_DL=OFF \
      -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF -DLLAMA_BUILD_TOOLS=ON \
      -DLLAMA_BUILD_SERVER=ON -DLLAMA_BUILD_APP=OFF -DLLAMA_BUILD_UI=OFF \
      -DLLAMA_USE_PREBUILT_UI=OFF -DLLAMA_CONNECT=OFF -DLLAMA_OPENSSL=OFF -DLLAMA_SUBPROCESS=OFF \
    && cmake --build /build --target llama-server --parallel 4 && cp -a /build/bin /engine-output

FROM ${CUDA_RUNTIME} AS runtime-base
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends python3 python3-venv tesseract-ocr tesseract-ocr-eng libgomp1 ca-certificates strace \
    && rm -rf /var/lib/apt/lists/* \
    && python3 -m venv /opt/uv && /opt/uv/bin/pip install --no-cache-dir uv==0.13.6 \
    && useradd --uid 10001 --no-create-home spike3
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 UV_LINK_MODE=copy \
    HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 \
    HF_HUB_DISABLE_IMPLICIT_TOKEN=1 DO_NOT_TRACK=1 TORCH_DEVICE_BACKEND_AUTOLOAD=0 \
    OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 HOME=/tmp \
    HF_HOME=/tmp/hf MPLCONFIGDIR=/tmp/mpl PATH=/app/.venv/bin:/opt/uv/bin:$PATH
WORKDIR /app
COPY spikes/field-confidence/pyproject.toml spikes/field-confidence/uv.lock ./
RUN uv sync --frozen --no-install-project --no-dev

FROM runtime-base AS test
RUN uv sync --frozen --no-install-project
COPY spikes/field-confidence/spike3 ./spike3
COPY spikes/field-confidence/tests ./tests
COPY spikes/field-confidence/trusted-assets.json ./trusted-assets.json
COPY bench/frozen.json bench/variants-v2-frozen.json ./fixtures/bench/
ENV SPIKE3_TEST_ROOT=/app/fixtures
USER 10001:10001
CMD ["python", "-m", "pytest", "-q", "-p", "no:cacheprovider", "-m", "not integration"]

FROM ${CUDA_DEVEL} AS cpu-build
RUN apt-get update && apt-get install -y --no-install-recommends cmake build-essential ca-certificates && rm -rf /var/lib/apt/lists/*
ADD --checksum=sha256:2afd713a904ef05cc8fc77dd9a9bbdbd9090e4358c3cec08460200980757e8d9 https://codeload.github.com/ggml-org/llama.cpp/tar.gz/89a6a4704c2097f393ae644b0d8ede617e588639 /tmp/llama.tar.gz
RUN mkdir /src && tar xzf /tmp/llama.tar.gz -C /src --strip-components=1 \
    && cmake -S /src -B /build -DCMAKE_BUILD_TYPE=Release -DGGML_CUDA=OFF \
      -DGGML_CPU=ON -DGGML_NATIVE=OFF -DGGML_BLAS=OFF -DGGML_RPC=OFF -DGGML_BACKEND_DL=OFF \
      -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF -DLLAMA_BUILD_TOOLS=ON \
      -DLLAMA_BUILD_SERVER=ON -DLLAMA_BUILD_APP=OFF -DLLAMA_BUILD_UI=OFF \
      -DLLAMA_USE_PREBUILT_UI=OFF -DLLAMA_CONNECT=OFF -DLLAMA_OPENSSL=OFF -DLLAMA_SUBPROCESS=OFF \
    && cmake --build /build --target llama-server --parallel 4

FROM runtime-base AS cpu
COPY --from=cpu-build /build/bin/ /engine/
COPY --from=cpu-build /src/LICENSE /engine/LICENSE
COPY spikes/field-confidence/spike3 ./spike3
COPY spikes/field-confidence/trusted-assets.json ./trusted-assets.json
RUN sha256sum /engine/* > /app/engine.sha256 && dpkg-query -W > /app/debian-packages.txt \
    && find /usr/share/tesseract-ocr -type f -exec sha256sum {} \; > /app/ocr-assets.sha256
ENV LD_LIBRARY_PATH=/engine
USER 10001:10001
ENTRYPOINT ["python", "-m", "spike3.worker"]

FROM runtime-base AS gpu
COPY --from=cuda-build /engine-output/ /engine/
COPY --from=cuda-build /src/LICENSE /engine/LICENSE
COPY spikes/field-confidence/spike3 ./spike3
COPY spikes/field-confidence/trusted-assets.json ./trusted-assets.json
RUN sha256sum /engine/* > /app/engine.sha256 && dpkg-query -W > /app/debian-packages.txt \
    && find /usr/share/tesseract-ocr -type f -exec sha256sum {} \; > /app/ocr-assets.sha256
ENV LD_LIBRARY_PATH=/engine:/usr/local/cuda/lib64
USER 10001:10001
ENTRYPOINT ["python", "-m", "spike3.worker"]
