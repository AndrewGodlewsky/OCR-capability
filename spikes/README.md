# Spike catalogue

| Spike | Status | Purpose |
|---|---|---|
| [baseline](baseline/README.md) | Implemented | Native/OCR label and table extraction, optional GLiNER2 proposals, protected local demo |
| [layout-semantic](layout-semantic/README.md) | Full-schema batch implemented; uniform registration pending | Local Docling/NuExtract typed fields and physical rows; [comparison](../docs/spike2-comparison.md) |
| [field-confidence](field-confidence/README.md) | Batch experiment implemented; uniform registration pending | NuExtract3 GPU/CPU extraction, source checks, experimental field confidence and scalar rereading |

Run `python scripts/spikes.py list` from repository root for manifest status. [Build/test commands and adding a spike](../docs/monorepo.md). Independent locks and environments are intentional; there is no shared uv workspace resolver.
