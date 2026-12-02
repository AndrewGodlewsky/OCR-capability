# Layout/semantic handoff

The first scalar-only batch increment runs; the full comparison is incomplete. Read [README](README.md), [measured progress](../../docs/spike2-first-build.md), then the [design](../../docs/superpowers/specs/2026-12-02-layout-semantic-spike-design.md) and [plan](../../docs/superpowers/plans/2026-12-02-layout-semantic-spike.md). Keep the manifest planned until all registration gates pass. Foundation CI is separate.

Preserve baseline and frozen labels. Root bench/evals are baseline adapters, not backend interfaces. Use a separately versioned scorer/experiment. Runtime stays local; approval payloads and calibrated confidence remain null.

`cli.py` owns sequential offline containers/shared deadline; `container_runtime.py` owns cleanup/resources. `assets.py` verifies the independent manifest before engine imports/document access. `provision.py` is setup-only. `schema.py` is a documented vendored snapshot. `semantic.py` deliberately accepts only top-level strings. A unique text match is not business-role verification. `vision_smoke.py` tests image use only, not the planned grounded Qwen arm.

Keep the fixed container hostname mapped locally: Debian Tesseract's version check reaches libcurl/LDAP and otherwise attempts DNS for its own hostname. Preserve the native-call audit regression. The no-network namespace enforces containment; flags/hostname mapping do not replace it. Keep the helper endpoint unpublished and the Docker socket outside containers. No interactive-service privacy certification exists for this spike.
