# Turning documents into usable data, inside our own environment

## The business question

Can we reduce manual entry from invoices, packing lists and shipping documents while keeping the documents on our own infrastructure and making mistakes visible?

This spike demonstrates the complete journey: give it a PDF, specify the fields we want, and inspect structured data alongside the source text. A local web page makes the experiment usable without writing code. A software interface allows another system to call the same capability later.

## What we built

- A self-hosted service packaged for Docker, running on ordinary CPU hardware.
- A local upload page, example documents, downloadable JSON and source evidence.
- Support for digital PDFs and local reading of scanned pages.
- A deliberate distinction between data that passes the spike's checks and data needing human review.
- An optional local GLiNER2 model experiment, with no hosted AI calls.
- Repeatable automated checks, recorded results and a documented next phase.

The first demonstration is intentionally modest. It handles explicit labels and regular item tables. It does not yet understand every supplier's layout or automatically approve financial transactions.

## What we learned

The nine fictional development documents cover three business document families, each as a digital, scanned and mixed PDF. Under the current policy, all three digital documents produced exact accepted results; all six scanned/mixed documents were held for review. The final Windows evaluation recorded no wrong accepted payloads in this small set.

The most useful finding was a failure: an earlier policy accepted two scanned shipping documents containing OCR errors. The OCR scores looked strong. We changed the policy so scanned results require review and kept the failed results in the repository. **A confident score is not proof of a correct business fact.**

GLiNER2 can identify relevant text locally. On the sample invoice, meaningful field names improved its suggestions. Earlier generic prompts also produced convincing wrong matches. The model remains an experiment, with no authority to publish approved data.

These are findings from a small, known set of fictional templates. They do not establish a production accuracy percentage, a labor saving, or a financial return.

## Why self-hosting remains feasible

Documents stay in the local service. Runtime processing requires no cloud subscription or external AI service. CPU operation works; a GPU is an optional future performance experiment. The inspected GLiNER2 code and model declarations support commercial self-hosting under Apache-2.0; final redistribution still needs the full component/license review.

The tradeoff is that we operate the infrastructure and own the quality controls. Self-hosting does not remove the need for security, updates, monitoring, review staff, or suitable hardware.

## Recommended next investment

Run a controlled pilot on authorized real documents from several suppliers. Keep entire supplier layouts out of development and test them separately. Measure how often the system is correct, how often it declines to answer, the cost of wrong accepted values, processing time and human review time.

Only after that evidence should we decide which layout/model improvements are worthwhile and whether enough work can be automated safely. The next phase needs stronger table understanding, a practical review/correction workflow, and production operations before integration with business systems.

## Five-minute demonstration

1. Start the Docker service and open `http://localhost:8000`.
2. Load the digital invoice example, extract it, and show the structured result.
3. Expand source evidence to show where each value came from.
4. Load its scanned counterpart and show why the result is marked for review.
5. Explain that the next decision is a measured real-document pilot, not a production rollout.

Technical detail: [architecture](../architecture.md), [evaluation](evaluation.md), [decisions](../decisions.md), [roadmap](roadmap.md).
