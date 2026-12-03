"""Reproduce real-model and classifier native-call audits using fictional data only."""

import argparse
import json
from pathlib import Path

from spike3.benchmark import inventory, verify_image
from spike3.cli import image_id
from spike3.container_runtime import run_container
from spike3.corpus import generate_corpus, write
from spike3.provenance import confidence_signature
from spike3.verification import FEATURES


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--models", type=Path, default=Path("models/spike3"))
    parser.add_argument("--model-volume")
    parser.add_argument("--cpu", action="store_true")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    project = Path(__file__).resolve().parent
    image = image_id("docjson-confidence-cpu:dev" if args.cpu else "docjson-confidence:dev")
    sources = inventory(project)
    runtime = verify_image(image, sources, out / "inventory")
    generate_corpus(out / "fictional")
    case = out / "fictional/fictional-00-0"
    assets = json.loads((project / "trusted-assets.json").read_text())
    artifact = {
        "status": "experimental",
        "signature": confidence_signature(sources, assets, not args.cpu, True, image, runtime),
        "domain": "fictional-v1",
        "features": FEATURES,
        "coefficient": [0] * len(FEATURES),
        "intercept": 0,
        "calibration_coefficient": 1,
        "calibration_intercept": 0,
        "purpose": "Artificial 0.5-score audit fixture; not fitted accuracy evidence",
    }
    write(out / "fixture.json", artifact)
    mounts = [
        (case / "document.pdf", "/input.pdf"),
        (case / "schema.json", "/schema.json"),
        (out / "fixture.json", "/confidence.json"),
    ]
    if not args.model_volume:
        mounts.append((args.models.resolve(), "/models"))
    job = {
        "gpu": not args.cpu,
        "reread": True,
        "confidence": True,
        "domain": "fictional-v1",
        "runtime_image": image,
    }
    script = """import contextlib,io,json
from pathlib import Path
from spike3.audit import main
buffer=io.StringIO()
with contextlib.redirect_stdout(buffer): main()
report=json.loads(buffer.getvalue())
workload=json.loads(Path('/tmp/workload.json').read_text())
report['experimental_scored_fields']=sum(f.get('experimental_probability')==0.5 for f in workload['fields'].values())
report['reread_calls']=len(workload['rereads'])
assert report['experimental_scored_fields']==17
print(json.dumps(report))
"""
    run = run_container(
        image,
        mounts,
        json.dumps(job),
        out / "inference",
        memory="10g",
        gpu=not args.cpu,
        model_volume=args.model_volume,
        entrypoint="python",
        command=["-c", script],
    )
    if run["status"] != "completed":
        raise RuntimeError("real inference audit failed; inspect retained output")
    report = {
        "image": image,
        "runtime": runtime,
        "inference": {
            "run": run,
            "observation": json.loads((out / "inference/stdout.json").read_text()),
        },
    }
    empty = out / "missing-assets"
    empty.mkdir()
    run = run_container(
        image,
        [
            (empty, "/models"),
            (case / "document.pdf", "/input.pdf"),
            (case / "schema.json", "/schema.json"),
        ],
        "{}",
        out / "missing",
        memory="4g",
        entrypoint="python",
        command=["-m", "spike3.audit"],
    )
    observation = json.loads((out / "missing/stdout.json").read_text())
    if (
        run["status"] != "failed"
        or observation["workload_exit_code"] != 1
        or observation["forbidden_initiation_calls"]
        or observation["loopback_model_connects"]
    ):
        raise RuntimeError("missing-assets negative audit did not fail as expected")
    report["missing_assets"] = {"run": run, "observation": observation}
    fit_script = """import json
from spike3.confidence import fit_confidence,predict_confidence
from spike3.verification import FEATURES
def rows(prefix):
 return [{'group':prefix+str(i%3),'correct':i%2,'features':{name:float(i%2) if name=='native_match' else 0. for name in FEATURES}} for i in range(60)]
artifact=fit_confidence(rows('train'),rows('calibration'),'audit-fixture')
assert artifact['status']=='experimental'
assert predict_confidence(artifact,rows('test')[0]['features'],'audit-fixture','fictional-v1') is not None
print(json.dumps({'status':'passed','scope':'Artificial balanced fixtures exercise model fitting/calibration; not accuracy evidence'}))
"""
    script = """import json,subprocess,sys
from pathlib import Path
from spike3.audit import forbidden_calls
code=Path('/fit.py').read_text()
result=subprocess.run(['strace','-f','-e','trace=network','-s','200','-o','/tmp/fit.trace',sys.executable,'-c',code],capture_output=True,text=True)
calls=forbidden_calls(Path('/tmp/fit.trace').read_text())
assert result.returncode==0, result.stderr
assert not calls, calls
print(json.dumps({'workload_exit_code':result.returncode,'forbidden_initiation_calls':len(calls),'fixture':json.loads(result.stdout)}))
"""
    (out / "fit.py").write_text(fit_script, encoding="utf-8")
    run = run_container(
        image,
        [(out / "fit.py", "/fit.py")],
        "",
        out / "fit",
        timeout=60,
        memory="4g",
        entrypoint="python",
        command=["-c", script],
    )
    if run["status"] != "completed":
        raise RuntimeError("classifier fitting audit failed")
    report["classifier_fit"] = {
        "run": run,
        "observation": json.loads((out / "fit/stdout.json").read_text()),
    }
    write(out / "report.json", report)
    print(f"Audits passed: {out / 'report.json'}")


if __name__ == "__main__":
    main()
