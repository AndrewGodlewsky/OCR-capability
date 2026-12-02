# Schema admission snapshot

`spike2/schema.py` is an unchanged snapshot of `spikes/baseline/src/docjson/schema.py`
at `f6bc735e68fa80b5584ec8635c9f25a89af625be`, owned by this repository.
It preserves bounded JSON Schema admission and never resolves references.
There are no runtime imports from the baseline environment.

The first semantic diagnostic deliberately accepts only up to 25 top-level string
fields after general admission. Numbers, arrays, nested fields, example templates
and chunking remain future implementation; unsupported requests fail explicitly.
This is narrower than the planned full spike and cannot support its feasibility claims.
