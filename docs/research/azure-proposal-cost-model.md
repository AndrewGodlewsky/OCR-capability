# Azure proposal cost model — 2026-12-03

For the owner budgeting a proposed managed Azure extraction service. This is a planning model, not measured extraction performance or an Azure account quote. All prices are USD public retail; infrastructure queries select East US unless noted. No subscription, private document or deployed service was accessed. The existing [rate reference](azure-foundry-costs-2026-12-03.md) records the Content Understanding rates; this note adds a current model choice and the surrounding application costs.

## Proposed estimating baseline

Use asynchronous Content Understanding (CU) with standard layout and standard contextualization, connected to **GPT-5.2, US Data Zone Standard**, subject to deployment admission and the chosen analyzer's `supportedModels` response. Microsoft recommends GPT-5.2 for CU and documents checking completion/embedding compatibility per analyzer. A general Foundry catalog entry does not mean every CU analyzer accepts that model. Embeddings add usage when labeled examples or in-context learning are used. [CU model deployment documentation](https://learn.microsoft.com/en-us/azure/ai-services/content-understanding/concepts/models-deployments?tabs=studio)

Data Zone Standard routes inference within the Microsoft-defined zone; it does not promise execution only in East US. Global Standard can process in other geographies. The model and deployment combination, quota, supported region and actual analyzer mapping must be checked before accepting the proposal. The public documents support a configurable Foundry deployment; they do not constitute a successful test of this exact CU/Data Zone configuration. [Foundry deployment types](https://learn.microsoft.com/en-us/azure/foundry/foundry-models/concepts/deployment-types), [CU supported models](https://learn.microsoft.com/en-us/azure/ai-services/content-understanding/service-limits)

| Component | Estimating rate |
| --- | ---: |
| CU asynchronous standard/layout extraction | $5 / 1,000 pages |
| CU standard contextualization | $1 / million contextualization tokens; 1,000 tokens/page |
| GPT-5.2 Global Standard input / output | $1.75 / $14 per million tokens |
| GPT-5.2 US Data Zone Standard input / output | $1.925 / $15.40 per million tokens |

CU charges content extraction, contextualization and model usage separately. Read-only/layout-only analysis does not automatically incur generative charges. Generative workflow usage can include several internal calls; use the returned `usage` totals, not just JSON response length. Preview advanced/agentic workflows have different contextualization and potentially higher token consumption and are outside this baseline. [CU billing explanation](https://learn.microsoft.com/en-us/azure/ai-services/content-understanding/pricing-explainer)

Model prices were retrieved from the [East US GPT-5.2 Retail API query](https://prices.azure.com/api/retail/prices?$filter=armRegionName%20eq%20%27eastus%27%20and%20productName%20eq%20%27Azure%20OpenAI%20GPT5%27%20and%20contains(meterName,%20%275.2%27)). Ordinary GPT-5.2 input/output meters exclude Chat, Codex, Pro, batch and priority processing. Global meter IDs: `540bdec7-af60-5276-a0d1-7f88dee0a94d`, `55fbbef2-987a-5f61-a64d-43a072ef9b49`; Data Zone: `dc265c68-f894-5e63-9f48-f3516c8bad71`, `d8f8a7d3-d0d7-591d-b18c-bb8aae3012dc`. Microsoft's [GPT-5.2 launch pricing](https://azure.microsoft.com/en-us/blog/introducing-gpt-5-2-in-microsoft-foundry-the-new-standard-for-enterprise-ai/) independently lists these prices. The existing GPT-4.1 examples are historical comparison inputs, not the selected model for this proposal.

## Variable analysis cost and sensitivity

The following are deliberately broad, **unmeasured planning assumptions**. Tokens are total billed tokens across all calls per original page before the stated additional full-page reprocessing. Output allowance must include every output token billed by the deployment, including reasoning where applicable. Retries, quality rereads and duplicate submissions can increase all applicable meters. The high scenario is not a guaranteed ceiling.

| Scenario | Input tokens/page | Billed output tokens/page | Extra full-page analyses | Cost/page | 10,000 pages/month | 100,000 pages/month | 1,000,000 pages/month |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Low sensitivity | 2,000 | 500 | 2% | $0.017901 | $179.01 | $1,790.10 | $17,901 |
| Planning default | 10,000 | 2,000 | 10% | $0.061655 | $616.55 | $6,165.50 | $61,655 |
| High sensitivity | 20,000 | 5,000 | 20% | $0.145800 | $1,458 | $14,580 | $145,800 |

These totals use US Data Zone model prices plus CU layout/context charges. They exclude platform services, embeddings, human review and engineering. At the default, the cost of 10,000 pages comprises $55 layout, $11 contextualization and $550.55 model tokens after reprocessing. The corresponding Global Standard total is $566.50; its lower cost is not a residency substitute.

Calculator formula, with `P` original pages, `r` additional complete-analysis fraction, `I/O` total billed model input/output tokens per original page and `Ri/Ro` per-million rates:

```text
analysis = P * (1 + r) * (5/1000 + 1000/1000000 + (I*Ri + O*Ro)/1000000)
monthly_cloud = analysis + embedding_usage_cost + fixed_foundation + variable_platform
review_hours = (P / pages_per_document) * review_fraction * minutes_per_review / 60
monthly_operating = monthly_cloud + review_hours * loaded_hourly_review_cost
implementation = engineering_person_weeks * loaded_cost_per_person_week
```

If a reread repeats only model work, price that separately rather than multiplying layout and context. If tokens/page are measured from all submitted attempts, set `r=0` to avoid double counting. Cached input and batch discounts default to zero; do not assume CU asynchronous analysis automatically receives Foundry Batch pricing. Replace these assumptions with usage distributions from a representative pilot, recording schema, page count, analyzer/model versions, deployment type, failure/retry counts and cost per completed document.

## Application platform: verified rates and budgeting allowances

A modest design can use a Container Apps worker/API, Blob Storage for documents/results, **Azure Queue Storage** for work references, Key Vault and Monitor. Blob and Queue are separate storage subresources requiring their own private endpoints. Queue Storage keeps the pilot's broker cost small but application engineering must implement the required idempotency, retry policy, poison-message workflow and audit state. This is a proposed tradeoff, not a claim of Service Bus feature parity. [Storage private endpoints](https://learn.microsoft.com/en-us/azure/storage/common/storage-private-endpoints)

| Component | Retrieved unit rate | Practical interpretation |
| --- | ---: | --- |
| Container Apps active consumption CPU | $0.000024/vCPU-second | 1 active vCPU for 730 hours: $63.07 before free allowance |
| Container Apps active memory | $0.000003/GiB-second | 2 GiB for 730 hours: $15.77 before free allowance |
| Container Apps requests | $0.40/million | Add API/polling requests actually billed |
| Container Apps private endpoint environment fee | $0.10/hour | $73/month at 730 hours, plus Private Link endpoints |
| Private Link standard endpoint (Global meter) | $0.01/endpoint-hour | $7.30 per endpoint-month; 6–8 endpoints: $43.80–58.40 |
| Private Link processed traffic, first tier | $0.01/GB per billed direction | Count transfers, not merely stored GB; other transfer charges may apply |
| Blob v2 Hot LRS, initial tier | $0.0208/GB-month | 100 GB: $2.08; 1 TB at 1,000 GB: $20.80 |
| Blob writes / reads | $0.05 / $0.004 per 10,000 | Transactions, extra copies and retention are workload-dependent |
| Key Vault Standard operations | $0.03/10,000 | 100,000 operations: $0.30; special key/certificate features separate |
| Log Analytics ingestion | $2.30/GB after applicable allowance | Budget $23–115 for 10–50 billable GB; retention/alerts separate |
| Service Bus Standard base | Approximately $10/month | Public endpoint/IP filtering option; **no private endpoints** |
| Service Bus Premium | $0.9275/MU-hour | $677.08/month for one MU; capacity and resilience may need more |
| Optional API Management Standard v2 | $0.9589/hour | Approximately $700/month before additional usage |
| Optional API Management Premium | $3.829/hour | $2,795.17/month for one unit |

Sources: [Container Apps retail meters](https://prices.azure.com/api/retail/prices?$filter=armRegionName%20eq%20%27eastus%27%20and%20productName%20eq%20%27Azure%20Container%20Apps%27), [Private Link retail meters](https://prices.azure.com/api/retail/prices?$filter=productName%20eq%20%27Virtual%20Network%20Private%20Link%27), [Blob v2 Hot LRS retail meters](https://prices.azure.com/api/retail/prices?$filter=armRegionName%20eq%20%27eastus%27%20and%20productName%20eq%20%27General%20Block%20Blob%20v2%27%20and%20skuName%20eq%20%27Hot%20LRS%27), [Key Vault retail meters](https://prices.azure.com/api/retail/prices?$filter=armRegionName%20eq%20%27eastus%27%20and%20productName%20eq%20%27Key%20Vault%27), [Log Analytics retail meters](https://prices.azure.com/api/retail/prices?$filter=armRegionName%20eq%20%27eastus%27%20and%20serviceName%20eq%20%27Log%20Analytics%27), [Service Bus retail meters](https://prices.azure.com/api/retail/prices?$filter=armRegionName%20eq%20%27eastus%27%20and%20productName%20eq%20%27Service%20Bus%27), [API Management retail meters](https://prices.azure.com/api/retail/prices?$filter=armRegionName%20eq%20%27eastus%27%20and%20serviceName%20eq%20%27API%20Management%27).

Container Apps documentation explicitly adds a management charge for private endpoints even on Consumption. The API also contains environment/dedicated management meters; validate applicable billing rather than blindly adding every similarly named meter. The illustration includes one $73 environment fee. [Container Apps billing](https://learn.microsoft.com/en-us/azure/container-apps/billing), [private endpoint requirements](https://learn.microsoft.com/en-us/azure/container-apps/how-to-use-private-endpoint)

Service Bus Premium is required for Private Link; presenting Standard's $10 cost in an all-private architecture is incorrect. Choose Premium when its broker features or isolation justify the baseline cost. One MU is a costing unit, not a throughput guarantee. [Service Bus security and tier requirements](https://learn.microsoft.com/en-us/azure/service-bus-messaging/secure-service-bus)

Functions Flex Consumption is an alternative for event-driven orchestration and supports inbound private endpoints and outbound VNet connectivity. Classic Consumption does not support those private networking options. A Functions alternative needs its own compute, storage and networking estimate; its tariff was not established here. [Functions networking options](https://learn.microsoft.com/en-us/azure/azure-functions/functions-networking-options)

For a small single-environment deployment using Queue Storage, use **$200–500/month as an explicit planning allowance**, including modest compute, endpoint/environment fees, DNS, storage, queue transactions, registry and logs. This is not a verified bill or a universal fixed cost. A more useful calculator separates fixed endpoint/environment charges from compute-seconds, storage GB-month, transactions and logging GB. Retained data, replica count, operational telemetry and throughput must scale with actual demand. At one million pages, do not carry this small-platform allowance unchanged without sizing.

A Service Bus Premium alternative starts around **$900–1,300/month** using the same modest surrounding-platform assumptions and one MU. Both allowance ranges exclude a new corporate network hub, firewall, VPN/ExpressRoute, private DNS resolver appliances, SIEM, databases beyond the selected state design, support plans, backups/DR, additional environments, multiple regions and enterprise identity licensing. These may already be shared costs or may dominate a new deployment. APIM is optional and is excluded from both ranges; reusing an existing enterprise gateway can avoid buying a dedicated instance for this workflow.

## Human review and engineering remain separate

Use documents, not pages, for a document-level review queue. For illustration only: three pages/document, 10% reviewed, three minutes/review and $40/hour yields $666.67 / $6,666.67 / $66,666.67 monthly review labor at 10k / 100k / 1M pages. Sensitivity inputs of 5–30% reviewed, 2–5 minutes/review and $25–60/hour can overwhelm modest cloud-price differences. None of these inputs is a measured straight-through processing rate. Completeness and source evidence remain acceptance gates.

Implementation is a separate one-time estimate covering identity/network setup, schema/analyzer configuration, evidence mapping, workflow/review UI, integration, failure handling, evaluation, deployment and operational handoff. Do not bury it in a per-page API price. Enter staffed person-weeks and the organization's actual loaded rate after the delivery scope is agreed; no vendor tariff or reliable project schedule can be inferred from the retail meters.

All comparisons should report cloud cost, human review, engineering and assumptions independently. This research does not change the repository's existing offline runtime policy or authorize document upload.
