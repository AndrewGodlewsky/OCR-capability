# License and artifact inventory

The GLiNER2 repository and selected base-v1 model card declare Apache-2.0, supporting commercial self-hosting subject to its terms. The underlying DeBERTa encoder declares MIT. Code and weights were assessed separately in the [source research](../research/gliner2-assessment.md). The checkpoint is pinned and hashed in [the bundle manifest](../models/gliner2-base-v1.json).

The CPU baseline uses FastAPI (MIT), jsonschema (MIT), pdfplumber (MIT), pypdfium2 (Apache-2.0/BSD-3-Clause wrapper; PDFium has bundled third-party notices), RapidOCR (Apache-2.0), ONNX Runtime (MIT), and ReportLab (BSD-style). These are upstream/package declarations, not a blanket license for the whole Docker image.

- [Resolved Python package metadata](python-packages.json) records versions, license metadata/classifiers and installed notice paths, including the optional model environment. Regenerate with `uv run --project spikes/baseline --extra gliner python scripts/inventory.py`.
- [Bundled OCR hashes](../models/rapidocr.json) identify the three ONNX artifacts supplied by the pinned RapidOCR wheel. The wheel/model declarations and original PaddleOCR provenance need inclusion in a commercial distribution review.
- Model weights are not redistributed by this Git repository. The explicit setup script downloads one pinned snapshot and preserves its model card locally.
- The broad jsonschema format extra was removed because it pulled an unnecessary GPL URI parser. Only the date/time validator required by this contract remains.

Before distributing an appliance, collect full notices/source obligations for the actual Linux image, including Debian packages, PDFium/OpenCV bundled code, OCR weights, fonts and optional PyTorch. Package metadata alone is not a complete SBOM or license audit. Do not claim the entire image is Apache-2.0 or free of copyleft obligations. Preserve applicable license/copyright/NOTICE text and document modifications where required. GPU/CUDA terms are outside this CPU spike.

The project owner has not selected a license for original repository code. No default open-source grant is asserted here. Fictional PDF data was generated within the project; it contains no customer information or borrowed invoice designs.
