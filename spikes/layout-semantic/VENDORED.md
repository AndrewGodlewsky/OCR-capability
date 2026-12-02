# Schema admission snapshot

`spike2/schema.py` is an unchanged snapshot of `spikes/baseline/src/docjson/schema.py`
at `f6bc735e68fa80b5584ec8635c9f25a89af625be`, owned by this repository.
It preserves bounded JSON Schema admission and never resolves references.
There are no runtime imports from the baseline environment.

The full batch mapper uses this bounded contract: explicit root object, no external
references, depth at most five, at most 100 scalar definitions, and flat-object
arrays with `maxItems` between one and 1,000. Objects require
`additionalProperties: false`. Example JSON templates are not an input to this mapper.
The earlier `semantic.py` scalar-only diagnostic remains for historical reproducibility.

`spike2/legacy_metrics.py` is an unchanged snapshot of root `bench/metrics.py` at
`6287ce66e508afb678372ae87b9799fde2cdeaac`, SHA-256
`b069bbe8c7ee00c146d56e40c73b77cf37ef152657314479c298868322c83d2c`.
It verifies historical observations and supplies strict ordered-row equality.
`comparison.py` defines the separately named `nonnull-ordered-v1` scoring view:
nulls are abstentions and empty containers are not returned scalar predictions.
Both approaches use that same definition in the new comparison. Historical reports
are unchanged. There are no runtime imports from baseline-private modules.
