# Azure Foundry alternative for the field-confidence spike

Research checked December 3, 2026. The owner asked whether the latest local spike could instead use Azure Foundry, which components are available, and what they cost. This is a feasibility assessment, not a deployment or authorization to upload private evaluation documents. The existing local-only runtime and its frozen results remain unchanged. See the [pricing research](azure-foundry-costs-2026-12-03.md) for rates and assumptions.

The workflow can run on Azure, but an exact managed-service replacement for every component is not established. There are two distinct choices: host our existing pipeline on Azure compute, or build a new experiment around Azure's managed document and model services. The latter changes the extraction algorithm and needs a new benchmark identity.

## What the latest spike actually runs

Verified against the [runbook](../../spikes/field-confidence/README.md), [document reader](../../spikes/field-confidence/spike3/document.py), [confidence implementation](../../spikes/field-confidence/spike3/confidence.py), and [Dockerfile](../../spikes/field-confidence/Dockerfile):

| Component | Current implementation | Azure path |
|---|---|---|
| Schema-driven extraction | NuExtract3 Q8 weights, BF16 vision projector, pinned llama.cpp engine | No confirmed public managed Foundry listing for this exact model; bring a custom container to Azure compute, or replace the model |
| PDF text and page images | pdfplumber and pypdfium2 | Ordinary container code; no model catalog listing needed |
| Independent OCR evidence | Tesseract English OCR | Keep it in the container, or evaluate Document Intelligence Read/Layout or Content Understanding |
| Evidence, types, missing fields and row order | Our Python validation code | Keep as application code; no model catalog listing needed |
| Field correctness estimator | scikit-learn logistic regression plus a calibration stage | Run as CPU application code; no production-calibrated artifact was established in the completed experiment |
| Optional scalar rereading | Another call to the same NuExtract3 model | Additional model usage, not a separate model; disabled in the latest shipment tests |

PaddleOCR-VL-1.6 was researched but was not the OCR engine in these shipment tests. GLiNER2 belongs to the earlier baseline, not this latest extraction pipeline. These distinctions prevent pricing a system we did not actually benchmark.

## Exact-model availability and custom hosting

Public searches of the Foundry catalog, Microsoft documentation, and exact NuExtract3/Azure references did not establish a deployable managed NuExtract3 offer or a per-token Azure price. This is an unconfirmed catalog status, not proof that every authenticated subscription or future catalog lacks the model. The account-specific catalog and compatible deployment template would need confirmation. Hugging Face publication alone does not establish Foundry availability. [Microsoft's Hugging Face deployment guidance](https://learn.microsoft.com/en-us/azure/foundry/foundry-models/how-to/hugging-face-models).

Azure Machine Learning supports custom-container online endpoints, providing a credible hosting route for our own model server and supporting code. That is Azure hosting, not a claim that NuExtract3 is a managed Foundry serverless model. Our current batch worker needs an endpoint/job wrapper and a GPU build for the selected accelerator: the existing GPU binary targets RTX 5080 compute capability 12.0. A T4/A100 deployment is not a byte-for-byte relocation. Rebuild, pin, audit and evaluate it separately; do not carry over a runtime-bound confidence artifact. [Custom containers](https://learn.microsoft.com/en-us/azure/machine-learning/how-to-deploy-custom-container?view=azureml-api-2), [network isolation](https://learn.microsoft.com/en-us/azure/machine-learning/concept-secure-online-endpoint?view=azureml-api-2).

There is a confirmed public **FW-PaddleOCR-VL-1.6** Foundry listing, published by Fireworks. Its terms explicitly say customer data is sent outside Microsoft systems to Fireworks and is not processed under Foundry's data residency documentation. Treat it as an external-provider option, not an Azure-only processing boundary. [Official model card and terms](https://ai.azure.com/catalog/models/FW-PaddleOCR-VL-1.6?publisher=Fireworks).

## Managed alternative worth benchmarking

Azure Content Understanding is the closest documented match to the requested product behavior: document input, a caller-defined field schema, structured extraction, field confidence and source locations. Enable `estimateFieldSourceAndConfidence` at the analyzer level or `estimateSourceAndConfidence` on fields; choose extraction methods deliberately. Its field schema is not arbitrary JSON Schema, so retain a schema adapter and independent validation against the caller's original schema. [Document capabilities](https://learn.microsoft.com/en-us/azure/ai-services/content-understanding/document/overview), [analyzer contract](https://learn.microsoft.com/en-us/azure/ai-services/content-understanding/concepts/analyzer-reference).

Current documented limits permit 1,000 named fields, counting container fields as well as children. This is potentially useful for the larger schemas that required multiple passes in our spike, but compatibility must be checked against the full schema and pinned API version. Do not infer that every current adaptation disappears. [Service limits](https://learn.microsoft.com/en-us/azure/ai-services/content-understanding/service-limits).

A second comparison arm could use Document Intelligence Layout plus a Foundry vision/structured-output model such as GPT-4.1-mini or GPT-4.1, retaining our evidence and validation code. Microsoft lists both with image inputs and structured outputs. This is a replacement model, not hosted NuExtract3, and structured output constrains shape rather than factual accuracy. [Model capabilities](https://learn.microsoft.com/en-us/azure/machine-learning/concept-models-featured?view=azureml-api-2).

Recommendation: benchmark Content Understanding first if Azure processing becomes acceptable. Measure raw accuracy, ordered complete rows, missing facts, confidence-versus-error curves, latency and actual billed usage. Keep supplier groups separated and use both saved shipments as observed regression cases, not new holdouts. Azure confidence is useful evidence but its thresholds still need validation on our documents. Microsoft likewise says confidence thresholds should be determined experimentally. [Confidence guidance](https://learn.microsoft.com/en-us/azure/ai-services/content-understanding/concepts/best-practices).

No agent service is necessary for a bounded document-to-JSON pipeline. If agent orchestration is added, model calls, tools, hosted runtime and dependent storage/monitoring can each accrue charges; one agent is not one fixed price. Prefer a direct bounded service call unless iterative orchestration demonstrates value. [Foundry billing](https://learn.microsoft.com/en-us/azure/foundry/concepts/billing-concepts).

## Sensitive-data boundary

Cloud processing necessarily changes the earlier requirement that documents never leave the local computer. Private endpoints restrict access and routing; they do not make processing local. Content Understanding supports private endpoints, and its documentation says input documents, intermediates and results are retained in Microsoft-managed storage for up to 24 hours, with an earlier Delete Result operation available. [Private networking](https://learn.microsoft.com/en-us/azure/ai-services/content-understanding/concepts/secure-communications), [data handling](https://learn.microsoft.com/en-us/azure/foundry/responsible-ai/content-understanding/data-privacy).

For models sold by Azure, Microsoft documents that prompts and completions are not made available to upstream model providers or used to train foundation models without permission. Deployment geography, abuse monitoring and optional stored state still matter: Global, DataZone and standard deployments have different processing-location rules. These protections must not be generalized to a Fireworks partner offer. [Models sold by Azure data terms](https://learn.microsoft.com/en-us/azure/foundry/responsible-ai/openai/data-privacy).

No resources were provisioned and no private PDFs, schemas, answers or predictions were sent to an external service during this research. Remaining deployment questions are the organization's permitted processing boundary, region, subscription availability/quota, expected monthly pages and concurrency. Published unit prices are planning inputs; measured tokens and latency on the selected Azure deployment are needed for a workload quote.
