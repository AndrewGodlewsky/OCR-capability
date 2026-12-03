# Frozen fictional confidence data

`fictional-v1.json` records 48 generated documents, their requested schemas, exact truth, preassigned group splits and SHA-256 hashes. `fictional-v1-pdfs.zip` contains only those fictional PDFs generated for this repository. It contains no downloaded public PDFs or customer documents.

Restore the exact input bytes from repository root:

```sh
python scripts/materialize_field_confidence.py --out artifacts/spike3/fictional-v1
```

The destination must be new. Every PDF, schema and truth file is checked against the frozen manifest. Extraction never rewrites these labels.

The generator is retained in `spikes/field-confidence/spike3/corpus.py` for new experiments. Repeated generation on the original Windows environment was byte-identical. Cross-platform verification found different bytes for all 24 raster variants on Linux, while the 24 native PDFs matched. Use this archive for exact benchmark replay; regenerated variants constitute different inputs unless their hashes match. This difference does not change the frozen labels or justify replacing the original observations.

Six layout groups belong to training, three to calibration and three to testing, with four related documents per group. These small variations share one generator and do not represent unseen suppliers. The public benchmark is maintained separately in the existing root manifests.
