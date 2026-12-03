# Azure proposal speaker notes

[Full proposal](proposal.html) · [Sources and assumptions](proposal.html#sources)

## 1. Documents in. Decisions supported.

The ask is a cloud feasibility pilot, not production approval. The original extraction objectives remain: caller-defined structure, per-field uncertainty, source evidence, preserved rows and fair evaluation. No Azure inference or deployment was performed for this proposal.

## 2. A managed service is a candidate, not proof.

See the frozen local comparison reports. Do not equate cloud availability with improved extraction quality. The two owner-supplied shipments are observed regression groups, not a new holdout. No private values are included in this deck.

## 3. The goals survive the move to Azure.

The local-only document requirement cannot coexist with managed cloud processing. Leadership/security must authorize the new processing boundary before sensitive files are sent. Existing offline spikes remain unchanged.

## 4. A durable workflow, not a chat loop.

The detailed proposal maps these logical stages to Container Apps, private Blob Storage, Queue Storage or Service Bus Premium, Content Understanding and approved Foundry models. Queue messages contain object references. Our application remains responsible for validation and review.

## 5. Use a small set of services on purpose.

API Management, SQL workflow storage, AI Search and agent frameworks are not baseline requirements. Service Bus requires Premium for private endpoints; a Storage Queue pilot needs explicit poison handling and idempotent application state.

## 6. Caller-shaped JSON needs a careful adapter.

CU currently documents 1,000 named fields, including container fields, but does not implement all JSON Schema assertions. Example-JSON input needs a separate conservative conversion. Nulls can make best-effort output fail a non-nullable schema; report that failure rather than manufacturing a value. See proposal sources 3 and 4.

## 7. A confidence score is the start of a policy.

Provider confidence must not be renamed as a validated correctness probability. Missing scores remain null. During the pilot automatic acceptance is disabled. Consumer thresholds become useful only after measuring error versus coverage on independent data.

## 8. Private access is not local processing.

PaaS services are not inside our subnet. Private endpoints are. Validate CU-to-model service connectivity separately, especially when using cross-resource capacity and trusted-service exceptions. Global, Data Zone and regional deployments imply different processing geography. See proposal sources 5, 6, 11, 12 and 13.

## 9. Retention and encryption need precise claims.

Seven-day inputs/results and 30-day content-free logs are proposals, not approved policies. Soft deletion, object versions, backups and legal holds need their own schedules. Model abuse monitoring is not equivalent to training use. Do not generalize Azure-hosted model terms to Fireworks or other externally hosted offers.

## 10. Set up the boundary before the experiment.

Pin API 2025-11-01 for the baseline. GPT-5.2 is a current documented CU recommendation, but the analyzer's supportedModels plus tenant availability control admission. Create and map the exact deployment; do not assume any model/geography combination works. Do not deploy preview features into the baseline silently.

## 11. A restart must not quietly buy another inference.

Asynchronous analysis avoids the documented five-page synchronous processing limit. An HTTP timeout before the operation ID is known can leave uncertain submission state; exactly-once external inference is not guaranteed. Queue retries and model retries need separate accounting.

## 12. Make the next result comparable and useful.

Reuse 24 public originals and ten variants as observed development evidence. Use both private shipment cases only after cloud authorization. Acquire a new supplier-separated corpus; keep calibration independent from test. No reference answers enter inference. Initially review every result. Evaluate acceptance only in offline shadow mode using calibration-frozen thresholds, and reserve fresh final holdouts for materially revised candidates.

## 13. The bill has four parts.

Rates checked through the official Retail Prices API. Content Understanding async standard extraction is $5/1,000 pages, standard contextualization $1/1,000 pages equivalent, and model tokens are billed separately. The chosen Data Zone rate does not prove deployment support. Training, embeddings and extra operations may add costs. Billed output includes reasoning tokens when applicable, not only visible JSON.

## 14. Complexity changes the processing budget.

The owner expects approximately 10,000 pages per month; the larger volumes are growth scenarios. Token and reprocessing estimates remain sensitivity assumptions, not measured cloud results. All use the same GPT-5.2 US Data Zone rates, async CU layout and standard context. At high volume check quotas, service tier pricing and provisioned alternatives. See the proposal calculator and rate-query evidence.

## 15. Reviewer time can dominate the business case.

The calculator defaults describe a future review scenario, not demonstrated automation. The pilot starts with all results reviewed. Platform allowance is an estimate, not a priced bill of materials; new hub networking, firewalls, API gateway and multi-region costs are excluded. Review costs scale by documents, not model retries.

## 16. Deliver in phases with an exit decision.

Assumes two engineers with part-time platform/security and a domain reviewer. Data approvals, procurement, labeling and capacity can extend the calendar. Illustrative total team effort is 500–900 hours; at $100–$150 loaded hourly cost this is $50k–$135k, separate from Azure and review budgets. Fund the first gate before the whole program.

## 17. Keep credible alternatives available.

PaddleOCR through Fireworks is excluded from the proposed Microsoft-only baseline because its terms send data outside Microsoft, and the documented offering has substantial provisioned capacity requirements. These alternatives require independent experiment identities and unchanged scoring.

## 18. The risks have owners and tests.

The proposal does not claim end-to-end CMK coverage or zero retention. Same-resource model deployments simplify the initial setup; cross-resource trusted-service paths require additional review. No production acceptance threshold is chosen without business tolerance and evidence.

## 19. Approve a bounded pilot—not a production claim.

The $2,000 proposal caps the experiment at 10,000 total pages over three weeks using a modest Storage Queue foundation and existing corporate networking. Base processing plus three weeks of a $500/month platform allowance is about $992 before extras. Engineering and reviewer time are separate. This is a proposed cloud-spend gate, not a guaranteed total or approval already given. Azure budget alerts are not hard stops; implement application quotas and manual operational controls. No resources were created for this proposal.

## 20. The proposal is ready to inspect and challenge.

Open proposal.html for the full source list. All fonts and scripts are embedded; the files make no automatic network requests. Source links navigate only when selected. The diagrams and slide artwork were checked offline; browser and print review are documented separately in the README.
