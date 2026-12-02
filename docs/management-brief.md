# Can we turn business PDFs into trustworthy data locally?

Presentation material: [16-slide HTML briefing](presentation/index.html), [six architecture diagrams](diagrams/index.html), and [presenter guide with evidence sources](presentation/README.md). Open the HTML files locally; GitHub displays their source.

**Local processing works. Reliable extraction across varied business documents needs more work.** The spike provides a working Docker service, upload page and structured JSON output on CPU hardware. The broader benchmark shows that the current extraction method is too limited for unattended invoice or shipping automation.

## What we tested

Researchers collected 24 public PDFs from 22 publishers, covering invoices, packing lists, bills of lading and other shipping documents. They included regular digital tables, noisy scans, stamps, watermarks, wrapped descriptions, bilingual layouts and long packets. A second researcher checked the expected answers before the software ran.

We also made ten controlled scan, blur, rotation and isolated-page tests. These reuse four source documents; they are not ten additional independent samples. Most public originals are publisher demonstrations, with one actual redacted public packet. Customer documents remain a necessary next test.

## What the evidence says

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

## New option: caller-defined fields and review candidates

The spike now accepts either a JSON Schema or an example JSON template, including custom names and nested objects within its supported limits. It returns the best available values alongside field scores, alternatives and source evidence. Application developers can set their own thresholds. Missing values and uncertain table completeness remain visible.

These are raw model scores, not measured probabilities. In a replay of the known public examples, a 0.99 cutoff still selected 19 wrong values out of 40. Excluding detected conflicts left one wrong out of 15, at much lower coverage. The new response gives consumers control and better review information; it does not repair the extraction weaknesses or establish an automatic-approval threshold. [Details and examples](best-effort.md).

## Recommended next investment

The repository now keeps each experiment in its own project, with separate dependencies, builds and tests. This lets us compare alternative approaches while retaining the working baseline and its evidence. The next layout/semantic experiment has a reserved location and plan; it has not been built yet. [Experiment catalogue](../spikes/README.md).

Continue with a bounded second experiment that preserves document layout and complete table rows, then uses a local model to assign their meaning. The [research-backed recommendation](next-spike.md) starts with Docling plus NuExtract, compares a second table reader and a direct-image model, and keeps the existing local security boundary. None of these replacements has been tested in this repository yet.

First establish which approach improves complete business outputs on the known failures. Then test the chosen configuration on new public layouts reserved in advance, recording errors, CPU cost and every timeout. The plan has explicit proceed, narrow-scope and stop decisions; a newer model or well-formed JSON alone is not success. A practical source-page review/correction workflow remains part of a later supervised pilot.

Then obtain authorized customer documents from several suppliers. Reserve whole supplier layouts for testing, agree tolerances for critical fields before the test, and measure human review time as well as correctness. That evidence should determine whether the remaining automation benefit justifies investment.

The project has demonstrated self-hosting feasibility, not production accuracy, labor savings or return on investment. Security, durable job handling, integration, operational ownership and full distribution/license review also remain before enterprise deployment. The inspected GLiNER2 code/model declarations support the proposed commercial self-hosting direction; the [license assessment](research/gliner2-assessment.md) records the scope and remaining work.

## Keeping sensitive documents local

The privacy review found that the original container could make outbound connections and that an OCR dependency documents default-on telemetry. The protected deployment now disables that telemetry and installs a kernel firewall before document processing starts. It blocks new outbound connections, including DNS, while allowing responses to the local caller. The audit checks source/library paths and exercises fictional documents under native-call and packet monitoring; see the [privacy evidence and boundaries](security/privacy-audit.md).

This is stronger than choosing a local model, but it is not an enterprise security certification. Browser extensions, host telemetry, backups and synchronized download folders need their own controls. Use the protected Docker profile for sensitive testing; unrestricted native Python does not have the same network boundary. Extraction accuracy and the original public benchmark are unchanged by this security work.

## What is available to demonstrate

Start the service with `docker compose up --build -d`, then open `http://localhost:8000`. Load a digital invoice example to show JSON and source evidence; load a scan to show the review outcome. These built-in examples demonstrate the workflow. Present the public benchmark alongside them so the easy demonstration is not mistaken for real-world accuracy.

Supporting material: [full benchmark and per-document results](public-benchmark.md), [architecture](../architecture.md), [recorded decisions](../decisions.md), [remaining work](roadmap.md), and [verification](verification.md).

## Next approach: first working build

The second spike now has a local batch path that reads a PDF with a layout-aware parser and asks a small extraction model for caller-named fields. Initial fictional invoice checks recovered requested identifiers, supplier names and currency while leaving an absent purchase order blank. A separate image-model control read two different invoice numbers but added unwanted Markdown around its JSON.

This is early engineering evidence, not a new accuracy benchmark. The initial version handles one page and string fields; complete line items, complex packets, varied supplier evaluation and confidence calibration remain unfinished. One mixed-page test recovered all row text but detected no table, showing why table completeness needs its own gate. The [build report](spike2-first-build.md) records exact measurements, failed attempts and privacy checks. Baseline remains available for comparison.
