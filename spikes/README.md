# Spike catalogue

| Spike | Status | Purpose |
|---|---|---|
| [baseline](baseline/README.md) | Implemented | Native/OCR label and table extraction, optional GLiNER2 proposals, protected local demo |
| [layout-semantic](layout-semantic/README.md) | Planned | Compare preserved document structure plus semantic extraction with direct-image extraction |

Run `python scripts/spikes.py list` from repository root for manifest status. [Build/test commands and adding a spike](../docs/monorepo.md). Independent locks and environments are intentional; there is no shared uv workspace resolver.
