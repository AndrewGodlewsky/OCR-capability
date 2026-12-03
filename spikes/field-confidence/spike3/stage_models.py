"""Explicit setup: copy verified public weights to a new local Docker volume."""

import argparse
import subprocess
import uuid
from pathlib import Path

from .assets import verify_assets
from .cli import image_id
from .container_runtime import docker_environment, model_volume_mount


def stage(source, volume):
    model_volume_mount(volume)
    source = Path(source).resolve(strict=True)
    if "," in str(source):
        raise ValueError("invalid source path")
    verify_assets(Path(__file__).resolve().parents[1] / "trusted-assets.json", source)
    env = docker_environment()
    if (
        subprocess.run(
            ["docker", "volume", "inspect", volume], capture_output=True, env=env
        ).returncode
        == 0
    ):
        raise ValueError("volume already exists; preserve it and choose a new name")
    subprocess.run(["docker", "volume", "create", volume], check=True, env=env, capture_output=True)
    name = "docjson-spike3-stage-" + uuid.uuid4().hex
    script = "from pathlib import Path;import shutil,os;from spike3.assets import verify_assets;files=verify_assets('/app/trusted-assets.json','/source');[(shutil.copyfile(Path('/source')/n,Path('/models')/n),os.chmod(Path('/models')/n,0o444)) for n in files];print(verify_assets('/app/trusted-assets.json','/models'))"
    try:
        subprocess.run(
            [
                "docker",
                "create",
                "--name",
                name,
                "--pull",
                "never",
                "--network",
                "none",
                "--read-only",
                "--cap-drop",
                "ALL",
                "--security-opt",
                "no-new-privileges:true",
                "--user",
                "0:0",
                "--mount",
                f"type=bind,src={source},dst=/source,readonly",
                "--mount",
                f"type=volume,src={volume},dst=/models",
                "--entrypoint",
                "python",
                image_id("docjson-confidence:dev"),
                "-c",
                script,
            ],
            check=True,
            capture_output=True,
            env=env,
        )
        subprocess.run(["docker", "start", "-a", name], check=True, timeout=300, env=env)
    finally:
        subprocess.run(["docker", "rm", "-f", name], check=True, capture_output=True, env=env)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path("models/spike3"))
    parser.add_argument("--volume", required=True)
    args = parser.parse_args()
    stage(args.source, args.volume)
