# Can we turn business PDFs into trustworthy data locally?

Presentation material: [third-spike briefing](presentation/confidence.html), [field-confidence architecture](diagrams/08-field-confidence.html), [previous comparison](presentation/comparison.html), [historical baseline briefing](presentation/index.html), and [presenter guide](presentation/README.md). Open the HTML files locally; GitHub displays their source.

**The third spike makes local extraction much more promising. Reliable confidence and automatic approval still need work.** The baseline provides a Docker service and upload page; the newer experiments provide separate batch tools. The third uses a local visual model on an optional GPU and retains a CPU path. No cloud document-processing service is involved.

## What the third spike demonstrates

On the same 24 original PDFs, NuExtract3 recovered **471 of 486 requested values** in its proposed JSON. Eighteen proposed documents were fully correct. The test labels establish those results; the software cannot automatically certify that a new document is complete.

| Source-checked output on those same PDFs | Correct requested values |
|---|---:|
| Original baseline | 77/486 |
| Layout and semantic spike | 153/486 |
| NuExtract3 spike | **272/486** |

The distinction matters: the model often reads a value correctly, but the independent word-and-position checks cannot confidently associate it with one printed location. Those checks withheld 199 correct proposals while removing five wrong ones. They retained 272 correct values out of 280 returned. Improving evidence and table-cell association is now a major opportunity; choosing another OCR engine alone is not the whole solution.

The field-confidence experiment exposed a different limitation. All 426 fictional training proposals and all 213 calibration proposals were correct, leaving no errors for an error classifier to learn. The system correctly declined to produce calibrated confidence. We need representative mistakes from real supplier layouts, with separate calibration and test groups. This result does not mean confidence modeling is impossible; it means the generated training set was too easy.

A second reading was not beneficial: 93 targeted scalar rereads changed five values, making all five wrong. Rereading remains off by default. The [third-spike comparison](spike3-comparison.md) records extraction, exact rows/documents, failures and limits. It preserves the original labels and separates the ten correlated scan/rotation variants. A's median original-document time was about 13.8 seconds on the installed RTX 5080; comparisons with older CPU timings are not controlled speedup claims. Review effort, operational cost and business savings have not been measured.

The recommended next investment is a supervised pilot with authorized supplier documents, better physical evidence association, and a representative error dataset for confidence. Keep human approval and completeness checks. The local runtime audit supports its container boundary; enterprise host security, retention, access control and licensing/distribution review remain separate gates.

## Historical result: what the second spike changed

The layout-aware reader and local extraction model recover more correct values, but still do not produce dependable complete documents. Both approaches were tested against the same frozen requests and answers.

| On the 24 originals | Baseline | New approach |
|---|---:|---:|
| Correct requested values | 77 of 486 | 153 of 486 |
| Correctness among returned values | 33.8% | 67.4% |
| Correct complete item rows | 5 of 58 | 10 of 58 |
| Fully correct tables | 1 of 14 | 0 of 14 |
| Fully correct documents | 0 of 24 | 0 of 24 |

Ten documents improve, six regress and eight tie. Much of the aggregate gain comes from one large invoice. The new approach also recovers more header fields, but the proportion of correct returned headers falls. The separate ten scan/rotation variants improve from 20 to 47 correct values out of 199; they reuse four originals and are not a new supplier holdout.

New processing takes about 142 seconds per original at the median, with a four-CPU, 6 GiB ceiling and ten-minute deadline. Historical baseline timings used a different execution setup, so they are not a controlled speed comparison. Human review effort and business savings have not been measured.

The practical recommendation is to keep both experiments, improve source linking, table selection and packet handling, then test unseen supplier layouts. A classifier may help identify line items versus totals, but that has not been demonstrated. Better OCR alone cannot fix every failure: some pages lose text, while others contain the right words but assign them to the wrong fields.

The [full comparison](spike2-comparison.md) preserves all 34 attempts, including one timeout and two parser-output integration failures. The integration correction is verified separately; its retests do not replace the frozen failures. Every new candidate remains subject to review, with no calibrated field confidence.

## What we tested

Researchers collected 24 public PDFs from 22 publishers, covering invoices, packing lists, bills of lading and other shipping documents. They included regular digital tables, noisy scans, stamps, watermarks, wrapped descriptions, bilingual layouts and long packets. A second researcher checked the expected answers before the software ran.

We also made ten controlled scan, blur, rotation and isolated-page tests. These reuse four source documents; they are not ten additional independent samples. Most public originals are publisher demonstrations, with one actual redacted public packet. Customer documents remain a necessary next test.

## Original baseline evidence

| Question | Answer from this experiment |
|---|---|
| Can it run inside our own environment without cloud document processing? | Yes. CPU processing and Docker operation are working. |
| Does the current method handle varied PDFs accurately? | No. None of the 24 originals produced a complete correct result. |
| How much did it recover? | 77 of 486 requested values; five of 58 complete item rows. |
| Where did it work best? | A regular digital invoice returned all four item rows correctly, although some header fields were missing. |
| Where did it fail? | Stacked labels, wrapped table rows, scans, watermarks and mixed-document packets. |
| Did it publish wrong approved data? | No; it held every document for review. Declining everything does not prove safe automation. |
| Did the local GLiNER2 model help? | It found more header fields, but its best suggestions were still wrong for 36 of 61 fields. |

The important distinction is between reading words and knowing which business field or item row they belong to. Many failures occurred even when the words were readable. Buying a faster GPU would not, by itself, repair those relationships.

GLiNER2 may help propose answers for a reviewer. On the same 61 header fields, it selected 25 correct values versus seven for the simple method. That improvement came with many more wrong answers, and this experiment did not use it to reconstruct tables. It remains an optional component, not a complete document-processing solution.

## Baseline option: caller-defined fields and review candidates

The baseline accepts either a JSON Schema or an example JSON template, including custom names and nested objects within its supported limits. It returns the best available values alongside field scores, alternatives and source evidence. Application developers can set their own thresholds. Missing values and uncertain table completeness remain visible.

These are raw model scores, not measured probabilities. In a replay of the known public examples, a 0.99 cutoff still selected 19 wrong values out of 40. Excluding detected conflicts left one wrong out of 15, at much lower coverage. The new response gives consumers control and better review information; it does not repair the extraction weaknesses or establish an automatic-approval threshold. [Details and examples](best-effort.md).

## Recommended next investment

The repository keeps each experiment in its own project, with separate dependencies, builds and tests. The second approach now runs locally as a batch tool, including typed fields, nested objects and ordered item rows. Its [comparison report](spike2-comparison.md) tracks the same public originals and variants against the preserved baseline. [Experiment catalogue](../spikes/README.md).

The implemented second path uses Docling to preserve document layout and detected table cells, then NuExtract to assign their meaning. Missing tables and uncertain completeness still require review. The [research-backed recommendation](next-spike.md) also proposes a second table reader and a direct-image model; those full challenger comparisons remain open.

First establish which approach improves complete business outputs on the known failures. Then test the chosen configuration on new public layouts reserved in advance, recording errors, CPU cost and every timeout. The plan has explicit proceed, narrow-scope and stop decisions; a newer model or well-formed JSON alone is not success. A practical source-page review/correction workflow remains part of a later supervised pilot.

Then obtain authorized customer documents from several suppliers. Reserve whole supplier layouts for testing, agree tolerances for critical fields before the test, and measure human review time as well as correctness. That evidence should determine whether the remaining automation benefit justifies investment.

The project has demonstrated self-hosting feasibility, not production accuracy, labor savings or return on investment. Security, durable job handling, integration, operational ownership and full distribution/license review also remain before enterprise deployment. The inspected GLiNER2 code/model declarations support the proposed commercial self-hosting direction; the [license assessment](research/gliner2-assessment.md) records the scope and remaining work.

## Keeping sensitive documents local

The privacy review found that the original container could make outbound connections and that an OCR dependency documents default-on telemetry. The protected deployment now disables that telemetry and installs a kernel firewall before document processing starts. It blocks new outbound connections, including DNS, while allowing responses to the local caller. The audit checks source/library paths and exercises fictional documents under native-call and packet monitoring; see the [privacy evidence and boundaries](security/privacy-audit.md).

This is stronger than choosing a local model, but it is not an enterprise security certification. Browser extensions, host telemetry, backups and synchronized download folders need their own controls. Use the protected Docker profile for sensitive testing; unrestricted native Python does not have the same network boundary. Extraction accuracy and the original public benchmark are unchanged by this security work.

## What is available to demonstrate

Start the service with `docker compose up --build -d`, then open `http://localhost:8000`. Load a digital invoice example to show JSON and source evidence; load a scan to show the review outcome. These built-in examples demonstrate the workflow. Present the public benchmark alongside them so the easy demonstration is not mistaken for real-world accuracy.

Supporting material: [full benchmark and per-document results](public-benchmark.md), [architecture](../architecture.md), [recorded decisions](../decisions.md), [remaining work](roadmap.md), and [verification](verification.md).

## Trying the second approach

The second spike is a local batch process that accepts caller-defined JSON Schema, including nested information, numbers and item rows. The [runbook](../spikes/layout-semantic/README.md) explains setup and a fictional invoice test. The baseline web demo remains separate. The [first-build report](spike2-first-build.md) preserves earlier scalar-only experiments; it is not the full comparison. Reliable completeness, unseen supplier testing, confidence calibration and an interactive review service remain unfinished.

## Existing projects can reduce the next experiment's implementation work

A deeper [GitHub catalogue review](research/github-catalog-findings.md) found existing techniques for selecting relevant pages, keeping document context together, reconstructing table rows and checking extracted relationships. These give us specific components to compare before building more custom logic. None was verified as a complete replacement meeting our accuracy, CPU, privacy and dynamic-schema requirements. Some advertised local systems still use hosted decision engines or restricted model weights, so exact-version admission remains part of the work. No new accuracy result is claimed from this research.

Allowing a local GPU makes a stronger visual extraction experiment practical to investigate. [NuExtract3](research/nuextract3-gpu-candidate.md) directly targets requested business fields; [PaddleOCR-VL-1.6](research/paddleocr-vl-1.6-candidate.md) targets reading text and recovering page structure. External evidence makes NuExtract3 worth testing, particularly on shorter documents, but does not establish complete invoice accuracy or trustworthy per-field confidence. The next comparison should determine whether direct visual extraction or a separate reader produces better complete outputs. Hardware requirements and privacy must be verified on that actual deployment.
