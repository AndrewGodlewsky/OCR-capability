# Repeat the parser transport check

The completed [34-case comparison](spike2-comparison.md) retains its original failures. Current code reserves the parser JSON channel before provider imports. This check repeats only the FedEx original and rotated OVRSEAS bill variant with that correction. It does not measure a new full-corpus aggregate or change any extraction rule.

## Recorded result

Both cases completed with `review_required`; parser output was valid JSON and matched its source PDF hash. The [separate machine-readable report](benchmarks/layout-semantic-transport-v1.json) records exact source/image inventories, unchanged frozen inputs and the full comparison hash. Only `spike2/worker.py` changed among recorded runtime sources.

| Case | Grounded correct / requested | Grounded wrong | Typed proposals correct | Seconds |
|---|---:|---:|---:|---:|
| FedEx original | 1 / 8 | 1 | 5 / 8 | 466.9 |
| Rotated OVRSEAS bill | 0 / 24 | 5 | 1 / 24 | 186.9 |

Neither result is exact. The rotated bill returns no item rows. Fixing the transport makes inference possible; it does not establish useful accuracy on these documents. Approval payloads and calibrated confidence stay null. The exact fictional invoice and both fresh native-call audits passed; [audit receipts](security/spike2-transport-runtime-audit-v1.json) and [verification scope](verification.md#completed-comparison-and-transport-hardening) remain separate from public accuracy.

## Reproduce

Follow the [model/image setup](../spikes/layout-semantic/README.md) and [exact corpus setup](spike2-comparison.md#reproduce). Rebuild both images from the selected checkout. Save the following snippet in an ignored local file and run it from repository root with `uv run --frozen --project spikes/layout-semantic python <file>`. Choose a new output directory. It verifies the complete frozen input set and exact sources in both images, then uses the same deadline, resource limits and scorer as the main benchmark.

```python
from pathlib import Path
from spike2.assets import digest
from spike2.benchmark import load_cases, execute, report_case, verify_image, write
from spike2.cli import image_id

root = Path.cwd()
owned = root / "spikes/layout-semantic"
out = root / "artifacts/spike2/my-transport-retest"
out.mkdir(exist_ok=False)
images = {
    "parser": image_id("docjson-layout-docling:dev"),
    "semantic": image_id("docjson-layout-semantic:dev"),
}
paths = [*sorted((owned / "spike2").rglob("*.py")),
         owned / "uv.lock", owned / "trusted-assets.json"]
expected = {p.relative_to(owned).as_posix(): digest(p) for p in paths}
inventories = {key: verify_image(value, expected, out / (key + "-inventory"))
               for key, value in images.items()}
cases, historical, frozen = load_cases(root)
report = {"experiment": "local-transport-retest", "complete": False,
          "images": images, "sources": inventories, "frozen_files": frozen,
          "cases": []}
for case in cases:
    if case["id"] not in {
        "logistics-fedex-commercial", "logistics-ovrseas-bill--rotated"
    }:
        continue
    result = execute(case, root, root / "models/spike2", images,
                     out / case["id"], "6g")
    report["cases"].append(report_case(
        case, result, historical[case["id"]], out / case["id"]
    ))
    write(out / "report.json", report)
report["complete"] = len(report["cases"]) == 2
write(out / "report.json", report)
```

Also repeat the fictional invoice and [native-call audits](../spikes/layout-semantic/README.md#repeat-the-fictional-native-call-audit) when changing runtime code. The recorded transport verification used a 6 GiB ceiling for both audit workloads. Source/image verification and a passing parser do not establish correct document extraction. A timeout remains a timeout, and dropped upstream table cells remain missing.
