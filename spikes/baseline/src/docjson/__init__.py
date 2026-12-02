"""Self-hosted document extraction spike."""

import os

# Set before importing libraries: native telemetry and HF settings initialize early.
PRIVACY_ENV = {
    "ORT_DISABLE_TELEMETRY": "1",
    "HF_HUB_OFFLINE": "1",
    "TRANSFORMERS_OFFLINE": "1",
    "HF_HUB_DISABLE_TELEMETRY": "1",
    "HF_HUB_DISABLE_IMPLICIT_TOKEN": "1",
    "DO_NOT_TRACK": "1",
    "TORCH_DEVICE_BACKEND_AUTOLOAD": "0",
}
os.environ.update(PRIVACY_ENV)
