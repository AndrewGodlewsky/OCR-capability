# Azure extraction cost reference — 2026-12-03

For the owner comparing Azure alternatives to the local field-confidence spike. These are public USD list rates retrieved on the session date, not an account quote or a measured Azure benchmark. No subscription was inspected, deployment created, or document uploaded. Pricing-page tables returned dynamic `$-` placeholders, so numerical rates below came directly from Microsoft's unauthenticated Retail Prices API using read-only HTTP. Azure documents that USD API values are retail rates. Region, deployment type, agreement, capacity and ancillary services still matter. [API documentation](https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices)

## Managed document APIs

East US, Document Intelligence S0, normal consumption:

| Operation | USD per 1,000 pages | 10,000-page example |
| --- | ---: | ---: |
| Read, first million pages/month | 1.50 | 15 |
| Read, incremental pages above one million | 0.60 | — |
| Layout / prebuilt invoice | 10.00 | 100 |
| Custom extraction | 30.00 | 300 |
| Custom generative extraction | 30.00 | 300 |
| Classification | 3.00 | 30 |
| Add-on features | 6.00 | 60 |
| Query fields | 10.00 | 100 |

[Exact S0 API query](https://prices.azure.com/api/retail/prices?$filter=armRegionName%20eq%20%27eastus%27%20and%20productName%20eq%20%27Azure%20Document%20Intelligence%27%20and%20skuName%20eq%20%27S0%27). Selected meter IDs: Read `cd926b81-ccc0-5185-bb72-b2c301d4a3ea`; prebuilt `ddaa022c-eaf7-542d-8766-d86879934f9a`; custom `a69cec6a-f33e-50de-8352-02ae0cd5b902`; custom generative `0f77777f-903d-53ee-b00a-9cd7a11a5475`. The Read tier threshold is 1,000 API units of 1K pages. The official pricing page groups Layout and invoices with prebuilt models, bills analyzed pages, and lists optional add-ons separately. These are alternatives, not a mandatory stack of Read + Layout + invoice charges. Repeated analysis and separately requested operations increase usage. [Document Intelligence pricing and billing](https://azure.microsoft.com/en-us/pricing/details/document-intelligence/)

Current Content Understanding pricing is not a simple legacy “standard versus pro” bundle. It separates content extraction, contextualization and the selected Foundry model's input/output/embedding tokens. Its GA API is `2025-11-01`; advanced/agentic contextualization is described under `2026-06-01-preview`. Documents contribute 1,000 contextualization tokens per page for the applicable generative workflow. Extracting content alone does not incur generative charges. Digital office/text files use minimal extraction; image/PDF OCR uses basic; layout processing uses standard. [Current billing explanation](https://learn.microsoft.com/en-us/azure/ai-services/content-understanding/pricing-explainer)

| Content Understanding East US component | Retrieved USD rate |
| --- | ---: |
| Asynchronous minimal extraction | 0.01 / 1,000 pages |
| Asynchronous basic extraction | 1.00 / 1,000 pages |
| Asynchronous standard extraction | 5.00 / 1,000 pages |
| Standard contextualization | 1.00 / million contextualization tokens |
| Advanced contextualization, preview | 3.00 / million contextualization tokens |
| Synchronous minimal / basic / standard, preview | 0.015 / 1.50 / 7.50 per 1,000 pages |

[Exact Content Understanding API query](https://prices.azure.com/api/retail/prices?$filter=armRegionName%20eq%20%27eastus%27%20and%20productName%20eq%20%27Azure%20Content%20Understanding%27). Async minimal/basic/standard meter IDs: `3037859b-c4b4-5fbf-8da0-f167cc2bc255`, `69c79df3-ef2d-5390-83f5-a34cd0850959`, `0e9c914f-d2b1-59ca-9c82-da4370086226`. Standard/advanced contextualization IDs: `5236b16d-94aa-5477-aa78-d2df5473892d`, `c009aaf2-6612-5e32-8814-7df33e52d77c`. The tiny minimal rate is the actual API value, not a typo. It is not the applicable rate for scanned PDFs.

Thus 10,000 image-based pages with asynchronous layout and standard contextualization cost **$60 before model tokens**: $50 extraction + $10 contextualization. Actual `usage` fields, retries, grounding, examples, splitting and extra model calls determine the model portion; this is not a fixed $60 extraction quote.

## Foundry model token examples

These GPT-4.1 examples are comparison rates, not a claim that they are the newest models or the optimal extractor. Rates were returned under the East US Azure OpenAI product. The API meters are per 1K tokens; values below multiply by 1,000 to show per million. Global, Data Zone and regional deployments must not be interchanged when selecting residency or estimating costs.

| Model / deployment meter | Input USD/M | Output USD/M | Cached input USD/M |
| --- | ---: | ---: | ---: |
| GPT-4.1-mini Global | 0.40 | 1.60 | 0.10 |
| GPT-4.1-mini Data Zone or regional | 0.44 | 1.76 | 0.11 |
| GPT-4.1 Global | 2.00 | 8.00 | 0.50 |
| GPT-4.1 Data Zone or regional | 2.20 | 8.80 | 0.55 |

[Exact GPT-4.1 API query](https://prices.azure.com/api/retail/prices?$filter=armRegionName%20eq%20%27eastus%27%20and%20productName%20eq%20%27Azure%20OpenAI%27%20and%20contains(meterName,%20%27gpt%204.1%27)). Use ordinary `Inp`/`Outp`/cached meters, excluding fine-tuning, batch and nano meters. Global mini input/output IDs: `668bbda9-4f08-5014-8f66-98a8b95d512a`, `d044f3ff-779c-53e7-880d-3fcdc607e499`; Global full input/output: `b002db8d-b0c5-5ff8-b1fc-b53d3ad3cf56`, `d7167765-f397-5912-8587-7a6b8a786c14`.

Formula: `input_tokens / 1e6 * input_rate + output_tokens / 1e6 * output_rate`, with cached input separately if actually billed that way. Assume, only for illustration, 10,000 pages each requiring 2,000 total billed input tokens and 500 output tokens, one call, no cache: mini Global costs **$16**, full GPT-4.1 Global **$80**. Add OCR/layout or Content Understanding charges when used. Image resolution, schema, prompts, repeated readings and output length make tokens/page an unmeasured assumption; these are not observed costs for this repository.

## Hosting the existing local pipeline on Azure GPU VMs

These are ordinary Azure VM prices, **not Foundry Managed Compute prices**. The local NuExtract3 model is Qwen3.5-4B based, with Q8 GGUF weights plus a BF16 projector; the existing llama.cpp/OCR/evidence pipeline needs a compatible custom runtime and validation on the target GPU.

| East US Linux pay-as-you-go VM | USD/hour | 100 allocated hours | 730 allocated hours |
| --- | ---: | ---: | ---: |
| Standard_NC4as_T4_v3 | 0.526 | 52.60 | 383.98 |
| Standard_NC24ads_A100_v4 | 3.673 | 367.30 | 2,681.29 |

[T4 retail query](https://prices.azure.com/api/retail/prices?$filter=armRegionName%20eq%20%27eastus%27%20and%20armSkuName%20eq%20%27Standard_NC4as_T4_v3%27%20and%20priceType%20eq%20%27Consumption%27); [A100 retail query](https://prices.azure.com/api/retail/prices?$filter=armRegionName%20eq%20%27eastus%27%20and%20armSkuName%20eq%20%27Standard_NC24ads_A100_v4%27%20and%20priceType%20eq%20%27Consumption%27). Selected ordinary Linux meters exclude Windows, Spot and Low Priority: T4 `b04b4869-b6a3-527b-aec2-650a6fb07224` (effective 2021-11-01); A100 `814993d2-bf2e-546f-b4d7-34949c13c32e` (effective 2022-06-01).

T4 has 16 GiB GPU memory; the selected A100 has one 80 GB GPU. Neither memory capacity nor the price proves this pipeline's speed, CUDA compatibility or safe concurrency. [Microsoft GPU migration reference](https://learn.microsoft.com/en-us/azure/virtual-machines/migration/sizes/n-series-migration), [A100 specifications](https://learn.microsoft.com/en-us/azure/virtual-machines/sizes/gpu-accelerated/nca100v4-series)

Compute-only formula: `allocated GPU hours * hourly rate`; effective page cost: `total bill / completed pages`. Include startup, model loading and idle allocation. Disk, container registry, storage, network/private endpoints, orchestration and monitoring are additional; none are priced here. The cheapest usable GPU and actual pages/hour require a port and benchmark. No such Azure run has occurred.

## PaddleOCR-VL-1.6 through Fireworks on Foundry

The current official catalog lists `FW-PaddleOCR-VL-1.6` under provisioned throughput, with **180 PTUs minimum**, increments of 90, Global and US Data Zone. It is absent from that page's pay-per-token list. [Deployment catalog](https://learn.microsoft.com/en-us/azure/foundry/how-to/fireworks/fireworks-model-catalog)

The Retail API returns **$1/PTU-hour Global** and **$1.10/PTU-hour Data Zone**, ordinary consumption. Therefore the inferred minimum without a commitment is **$180/hour Global** or **$198/hour Data Zone**; 730-hour illustrations are $131,400 and $144,540. This is a capacity deployment, not a low-volume token estimate. Commitment pricing may change the total and was not priced here. [Fireworks retail query](https://prices.azure.com/api/retail/prices?$filter=armRegionName%20eq%20%27eastus%27%20and%20productName%20eq%20%27Azure%20Fireworks%20Models%27), meter IDs `2016c817-6110-581f-96a1-2d3d1a052c9d` and `5b2c140c-9f1b-595f-a82b-fd411ecb9437`.

The listing explicitly says customer data leaves Microsoft's systems for Fireworks and is outside Foundry's data-residency documentation. This is a separate provider decision. [Model listing and terms](https://ai.azure.com/catalog/models/FW-PaddleOCR-VL-1.6?publisher=Fireworks)

## Limits of this research

Foundry advertises a separate Managed Compute offering with A100/H100/H200/MI300 pricing. Its rendered pricing table did not expose numbers, and the attempted East US `Managed A100` Retail API lookup returned no rows. **Its exact tariff remains unverified.** Do not substitute the VM or Fireworks PTU price. [Foundry pricing page](https://azure.microsoft.com/en-us/pricing/details/ai-foundry-models/fireworks/)

Catalog presence and retail meters do not prove subscription quota, capacity, region admission or runtime compatibility. No private document values were used. These research notes do not authorize changing the repository's offline runtime or evidence/publication rules.
