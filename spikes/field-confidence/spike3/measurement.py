"""Sample whole-visible-device VRAM; other host GPU activity can contribute."""

import subprocess
import threading
from contextlib import contextmanager


def parse_vram(text):
    lines = text.strip().splitlines()
    return (
        sum(int(line.strip()) for line in lines)
        if lines and all(line.strip().isdigit() for line in lines)
        else None
    )


@contextmanager
def sample_vram(enabled):
    stop = threading.Event()
    measurement = {
        "gpu_peak_used_mib": None,
        "gpu_samples": 0,
        "gpu_scope": "whole visible devices sampled every second; includes other host workloads",
    }

    def sample():
        while not stop.is_set():
            try:
                output = subprocess.check_output(
                    ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                    text=True,
                    stderr=subprocess.DEVNULL,
                    timeout=3,
                )
                value = parse_vram(output)
                if value is not None:
                    measurement["gpu_samples"] += 1
                    measurement["gpu_peak_used_mib"] = max(
                        measurement["gpu_peak_used_mib"] or 0, value
                    )
            except (OSError, subprocess.SubprocessError):
                pass
            stop.wait(1)

    thread = threading.Thread(target=sample, daemon=True)
    if enabled:
        thread.start()
    try:
        yield measurement
    finally:
        stop.set()
        if enabled:
            thread.join(timeout=4)
