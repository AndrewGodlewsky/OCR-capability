# Speaker notes

## 1. From business documents to usable data

Lead with the result: we have a working local CPU service and a way to see where it fails. The current method is not ready for unattended business processing. This is a speaking deck; the linked reports carry the detail.

## 2. The opportunity is simpler data entry.

The customer supplies both the document and the information they want. Templates describe types, not known answers. Dynamic means custom names within the supported subset, not arbitrary JSON Schema. Business benefit is the hypothesis, not an achieved financial result.

## 3. Your document. Your requested data. Local processing.

Explain the service at business level. Strict mode handles PDF plus schema. Best effort adds example templates and single PNG/JPEG input. The caller owns business use and approval; the service does not post to an ERP.

## 4. Reading text is only the first step.

The same canonical text and geometry feed label/table extraction and optional GLiNER2. Native PDF uses pdfplumber; rendered pages use PDFium and RapidOCR. Any raster content triggers OCR, even a logo. GLiNER2 proposes scalar values; it does not reconstruct item tables. Neither route uses hosted inference.

## 5. A usable candidate is different from an approved payload.

Two deliberately different contracts. Strict mode publishes payload only after its implemented checks pass. Best effort always has payload null and exposes unapproved data. Source grounding and schema validation are useful checks, but neither guarantees correct business-role assignment. There is no whole-document confidence probability.

## 6. Keep the requested JSON clean. Put uncertainty beside it.

The invoice example and 0.97 score are illustrative, not a measured result. Field metadata is keyed by JSON Pointer. Missing values can violate the original nonnullable schema; validation issues remain visible. Unscored baseline candidates have unknown confidence. Alternatives and conflicts help a consumer make a policy decision, but cannot guarantee correctness.

## 7. One local service, bounded worker processes.

This diagram is the current deployment, not the future platform. One API parent admits at most two concurrent jobs; each runs in a fresh subprocess. The model profile mounts verified weights read-only and raises memory to 6 GB. A bootstrap installs the kernel output firewall before Python starts, then drops root and all capabilities. API replies and an exact local healthcheck are allowed; other outbound traffic is denied. Temporary job files normally clean up; container tmpfs limits crash retention. Host/browser telemetry and user downloads remain separate. See the privacy audit for measured scope. Native Python does not inherit the container boundary.

## 8. We tested beyond the easy demonstration.

Truth was visually annotated and independently checked before predictions. The originals include 16 standalone documents, five annotated or duplicate-panel examples and three packets. Most are demonstrations; one is an actual public redacted EPA packet. Original benchmark extraction code was frozen at a9b5ee1, with results published at 0247487. These viewed examples are now development/regression data.

## 9. The baseline is too limited for unattended work.

The bar uses all 486 requested values as its denominator; it is field recall, not returned-value precision. Precision was 77/232 returned slots, 33.2%, including extra slots and empty-array placeholders under the report’s scoring rules. Exact tables: 1/14. All 24 went to review. Zero wrong approvals at zero coverage is not a safety claim. These are frozen baseline results, not a fresh evaluation of the new response wrapper.

## 10. Structure, more than speed, is the bottleneck.

The stronger example is ExamplePDF. Controlled scanned versions of that invoice fell to 3/23 values and no exact rows. Across ten controlled derivatives, only 20/199 values were recovered, with no exact rows among 27. The 46-page packet took about 142 seconds on the Windows host and found none of the four requested facts. Timing is environment-specific and not a production SLA.

## 11. GLiNER2 finds more fields — with many wrong answers.

This matched scalar experiment used ten cases: nine originals and the isolated EPA page. The model received the same recognized text and scalar schemas. The chart colors correct values teal and wrong values rust; omitted width represents missing values. Any-correct-in-list was 38/61, which is not success of the top selection. GLiNER2 is an optional proposal component, not the whole document pipeline. The inspected code and model declarations are Apache 2.0; distribution review remains open.

## 12. A high model score is not a probability.

These are results from replaying saved model outputs through the best-effort selection rules on the same observed 61 fields. This is not a new holdout, calibrated confidence, or a fresh end-to-end run of current inference. The runtime now preserves overlap scores and baseline alternatives that old saved raw results cannot fully recover. Do not recommend 0.99 as a production approval threshold. Missing scores are unknown, not zero or one.

## 13. The tradeoff is control versus unfinished quality.

Explain both business and engineering obligations. Local control removes hosted document-processing dependency, but our organization owns model maintenance, capacity, security, review workflow and software distribution obligations. Code/model Apache declarations are encouraging, not a blanket legal approval of the appliance. There is no measured ROI or promised cost saving.

## 14. The enterprise product is a separate investment.

Everything dashed is proposed. The existing extraction core would be retained and improved. These are capabilities, not selected infrastructure products. Durable queues, tenant SSO, correction audit trails and ERP posting are absent from the spike. Avoid treating this picture as a funded implementation commitment.

## 15. Fund the next question, not a production rollout.

Recommend a bounded second experiment, not open-ended product development. No timeline, staffing, budget or ROI has been estimated. Agree target tolerances before evaluating new suppliers. If row reconstruction remains poor, narrow scope to simpler documents or reassess the extraction approach. GPU is optional future acceleration, not the default quality fix.

## 16. A useful demo shows success and uncertainty.

Run docker compose up --build -d for the baseline, then manually open http://127.0.0.1:8000. The model overlay requires downloaded weights and compose.model.yaml. Use fictional built-in examples in a management demo; do not redistribute public PDF samples without permission. The easy examples demonstrate workflow, not real-world accuracy. End with the bounded next-investment recommendation. No browser visual validation was performed by the agent; SVG artwork was rendered offline.
