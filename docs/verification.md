# Verification and independent review disposition

| Final code check | Observed result |
|---|---|
| Windows Python suite, including optional model | 40 passed; one upstream PyTorch deprecation warning |
| Linux Docker suite, network none, 4 GB / 4 CPU | 39 passed; 1 optional-model skip (weights omitted from baseline image) |
| Real model initialization/inference in separate Linux container, network none | Passed; expected identifier returned |
| Upload UI handler tests in Node, without browser control | 2 passed |
| Ruff lint/format and Git whitespace | Passed |
| Local Markdown links | Passed |
| Real Compose HTTP requests | Native accepted; scanned/mixed review candidates matched invoice truth |
| Browser visual/interaction check | Not performed; owner can follow README walkthrough |

The first GitHub Actions run on `8dc2762` passed lint, formatting, offline container tests and corpus evaluation. Final fixes trigger the same workflow plus UI state tests; remote status is checked at handoff. CI does not download model weights.

The rebuilt live HTTP service also accepted the native invoice and rejected publication when its schema requested only SKU from the wider table. The [post-fix offline Linux evaluation](evaluation-final-linux.json) again recorded 3 exact accepted payloads, 6 review outcomes, 6 exact candidates and no false acceptance across 9 fictional documents (median 2.123 seconds).

## Review findings and fixes

The [fresh review](independent-review.md) found four material false-acceptance paths plus two smaller issues. All were treated as correctness/data-association issues and resolved in one fix pass. No material finding was waived.

| Finding | Fix and regression evidence |
|---|---|
| Colon silently truncates table | Preserve aligned colon-containing rows; uncertain summary boundaries need review. `test_colon_in_description_does_not_drop_rows` failed before and passed after. |
| Unrequested columns contaminate SKU | Unmapped physical headers block publication. `test_unrequested_table_columns_do_not_bleed_into_sku` failed before and passed after. |
| Same span fills multiple parties/arrays | Contested exact spans need review. Separate party-role and duplicate-array tests failed before and passed after. |
| Neighboring label enters string value | Detect apparent inline labels. `test_side_by_side_labels_do_not_become_one_value` failed before and passed after. |
| Tiny nonzero number becomes zero | Decimal/JSON-number round-trip must preserve value. Underflow regression failed before and passed after; regraded as correctness. |
| Changed inputs retain old download | Clear results/downloads on input changes; discard stale in-flight responses. Two Node handler tests failed before and passed after; regraded as data-association risk. |

Reviewer scope exclusions were adjudicated as follows: financial posting, arbitrary supplier accuracy, final license clearance and multi-tenant load remain unproved production gates. This is acceptable for a spike, with the cost that it cannot be represented or deployed as a production approval service. The roadmap/issues retain that work. Remote HEAD/CI are the implementation owner's verification responsibility.

## Limits

Conservative rejection is not general document understanding. Cover pages, headerless tables, subset-column schemas, inline labels, ambiguous roles and unusual numbers may require review. Known synthetic templates do not calibrate unseen documents. Scanned candidates still contain OCR errors. No GPU, real supplier holdout, sustained load, full appliance license/SBOM review, visual browser check or production security certification was performed.


## Public benchmark extension verification (2026-12-02)

- Windows Python suite: **55 passed**, including the real local model test; one existing upstream PyTorch deprecation warning.
- Docker rebuilt with benchmark modules/metadata. Linux suite under `--network none --memory 4g --cpus 4 --pids-limit 128`: **54 passed, one optional-model skip**. Source-download assets are not needed for unit/manifest tests.
- Two Node UI handler tests passed. Ruff lint/format and Git whitespace passed.
- All 24 original inputs and ten controlled variants completed in isolated CPU workers; no worker timeout/failure. All required review. Source, schema, truth and frozen extractor hashes checked.
- Ten-case model comparison completed, with no model worker or token-window failures. Raw source/schema provenance was checked against the frozen catalogue. Model timings exclude prior OCR.
- Three public documents also completed in the restricted offline Docker profile: ExamplePDF native 19/23 values, FileDone scan 0/36, ovrseas B/L 0/24. All require review. This is a limited cross-platform smoke check, not a rerun of all 34 inputs. [Recorded results](benchmarks/offline-smoke.json).
- Independent harness review led to unique run directories, refusal to overwrite reports, verified source hashes before variants, separate variant asset versions, correct raster feature tags, and model input/report provenance checks. Focused regression tests cover these failure boundaries and scalar top-vs-any scoring.
- Production extractor code remains unchanged from `a9b5ee1`; benchmark findings are retained rather than tuned away.

Published evidence: [public report](public-benchmark.md), [baseline](benchmarks/public-baseline.json), [variants](benchmarks/variants-baseline.json), [model comparison](benchmarks/model-comparison.json). Raw recognized text/PDFs are intentionally ignored local files. No browser automation or visual UI check was performed.

A final independent report audit recomputed the published cohort, field, row, model and timing denominators. It found no material report errors; a supporting adjudication note had the wrong case ID for the micro-sign ambiguity, corrected with an explicit editorial record and no label/score changes. Local Markdown links were checked successfully.


## Best-effort extension verification (2026-12-02)

- Windows Python suite: **80 passed**, including actual local model inference and real image OCR; existing PyTorch deprecation warning only.
- Rebuilt offline Docker suite (four CPUs/4 GB): **79 passed, one optional-model skip**.
- **Five Node UI handler tests passed**, including deferred async-load races and unapproved-data download separation. No browser control or manual visual check.
- Real HTTP against the optional CPU model Compose profile: template/PDF, custom nested schema/local model/PDF, and direct PNG each returned best-effort data; original input hashes verified. Legacy strict invoice still matched full truth. [HTTP smoke results](benchmarks/best-effort-http-smoke.json).
- Actual local model best-effort job completed inside `--network none --memory 6g --cpus 4 --pids-limit 128`, returning custom nested invoice fields, raw score metadata and null approved payload.
- The [synthetic example response](benchmarks/best-effort-example.json) records a real CPU model run. The [61-field public replay](benchmarks/best-effort-v1.json) is explicitly descriptive and cannot recover discarded legacy candidates/scores; no calibrated accuracy claim.
- Independent review findings were reproduced and fixed. [Disposition and regression coverage](best-effort-review.md). Direct image OCR eliminates the intermediate-file expansion and killed-child conversion leak.
- Original benchmark source/schema/truth/results remain frozen. Later source changes require the historical revision for original runs or a new experiment; the hash guard remains enforced.

The optional model profile is left running locally on port 8000 with a read-only model mount. Probability calibration, unrestricted JSON Schema, reliable arbitrary tables, production authorization and manual visual UI checks remain unverified/out of scope.
# Management presentation verification — December 2, 2026

Added six architecture views, a 16-slide offline HTML deck, speaker notes and a source ledger. No extraction code, model dependency, frozen corpus or benchmark result changed.

- Ten Node checks passed: five presentation-controller checks and the five existing UI-state checks. Presentation coverage includes navigation boundaries, deep links, notes, edit-mode guards, swipe navigation, denied local-file history, and uniform 16:9 scaling at desktop and phone sizes. These use script/DOM stubs, not browser automation.
- Ruff lint and formatting passed. Local artifact links, unique HTML/SVG IDs, UTF-8 content and embedded font bytes were checked. The generator is deterministic; CI checks regeneration against committed artifacts.
- All 16 slide SVGs were rendered offline with resvg 2.6.2 and visually inspected. Bundled-font text measurements, including weight 600, reported no clipping after label revisions. The diagram skill geometry checker reported zero findings for six individual diagrams and their gallery.
- The diagram skill safety checker does not fully pass these artifacts: it rejects embedded font data URLs, and its conservative character-width heuristic overestimates several labels. Font-stripped scratch copies exposed no other findings; actual font measurements and rendered artwork were used to assess those labels. These exceptions are recorded rather than presented as a clean upstream safety-check result.
- Browser UI appearance, fullscreen/download behavior in a real browser, and printed pagination remain manually unverified. The owner's no-browser-automation preference was honored. Font notices travel inside each self-contained HTML file.

See the [presenter guide](presentation/README.md) for the source map and maintenance commands. Earlier extraction verification remains tied to its original implementation and runs.

## Confidentiality hardening verification (2026-12-02)

- Windows Python suite: **88 passed**, including real local model inference; one upstream PyTorch deprecation warning.
- Rebuilt Linux test image under `--network none`, four CPUs, 4 GB RAM/no container swap, core dumps disabled: **87 passed, one optional-model skip**.
- Offline nine-document synthetic evaluation: three accepted/exact payloads, six exact candidates, zero false acceptances; median 2.193 seconds. This is a development regression check, not a new public holdout benchmark.
- **Ten Node tests passed**; Ruff lint/format passed. No browser UI automation or manual browser verification.
- Instrumented model image: **31 cases passed**, zero traced outbound initiation calls, zero workload firewall drops, 553 captured local API packets and no UDP/non-API initial SYNs. Five deliberate IPv4 probe drops, two failed-closed startup cases, unprivileged firewall modification denied. IPv6 had no route, so that probe is not evidence of the IPv6 rule being exercised. [Versioned evidence](security/runtime-audit.json).
- The ordinary model Compose service was rebuilt and replaced locally. [Deployment smoke evidence](security/deployed-smoke.json) checks current source bytes, health, loopback publication, UID/capabilities, strict/model extraction and blocked TCP probes. A local API token is stored only in ignored `.env`.
- Detailed [application-function](research/privacy-surface-audit.md), [installed-library](research/privacy-dependencies-audit.md) and [boundary/evidence](security/privacy-audit.md) reports distinguish original findings, fixes and unproved limits. Native binaries and the whole host/browser were not exhaustively audited. CI now runs the repeatable baseline network audit without model weights.

Accuracy code/labels and historical public benchmark results were not retuned. Dependency/model/deployment changes require a fresh privacy run; bounded observations are not an absolute guarantee against every future input or host compromise.

The first native-Linux CI audit stopped on an overly specific expected nftables diagnostic: invalid rules failed closed as intended, but nftables emitted `No symbol type information` rather than `syntax error`. The harness now identifies the failing policy/line while retaining the nonzero-exit and no-application-start checks. Synthetic output/trace permissions also explicitly support distinct Linux host/container UIDs. These observer portability changes do not weaken production permissions or the firewall.

## Next-spike research and plan (2026-12-02)

The [recommendation](next-spike.md), four linked primary-source research ledgers, design and task plan are documentation-only. No replacement parser/model packages or weights were installed, no proposed inference was executed, and the running service/dependencies were not changed. Upstream benchmark and CPU claims are explicitly separate from measurements on this machine.

An independent design review identified and resolved missing verifier-cost attribution, absent/ambiguous-fact scoring, failed-job latency denominators, resource/chunk/termination policy, public-versus-private corpus scope, and the distinction between structured-row grouping and image-only page processing. Relative Markdown targets and whitespace checks passed. Existing application test/containment results above apply to their recorded implementation; they are not tests of the proposed candidates. The push workflow rechecks the existing application, presentation and baseline privacy harness on the documentation revision.

## Monorepo migration (2026-12-02)

The existing project moved to `spikes/baseline`; `spikes/layout-semantic` is planned. Independent project locks and manifest-driven CI support additional implementations. This is an organization/build change, not an extraction-quality improvement.

- Native Python: **90 passed**, including actual local GLiNER2 inference. One upstream PyTorch deprecation warning.
- Offline Linux container: **89 passed, one optional-model skip**. Synthetic evaluation retained three accepted/exact payloads, six exact candidates and zero false acceptances across nine development documents.
- **Five repository-runner tests** cover multiple implemented projects, planned exclusion/refusal, malformed manifests, literal child arguments, repository working directory and exit propagation. **Ten Node tests passed**; presentation generation reproduced the existing artifacts. No browser/visual checks.
- The move initially broke native sample lookup; existing API tests failed, then passed after resolving repository examples from the new source location. New benchmark regressions failed before fixing relocated logical hash keys and empty-source rejection.
- Lint initially classified project imports differently after config relocation; explicit first-party module names restored the original grouping without broad source rewrites. Independent review identified sibling lint coupling; baseline targets now exclude sibling projects. Final lint/format and relative documentation links passed. Deployment scripts retain forced LF checkout attributes at their new paths.
- Hash comparison verified unchanged frozen JSON/annotations, PDFs, dependency lock, model trust anchor and deployment rules. Existing root model/artifact/credential files were not relocated or cleaned. The old root virtual environment is inactive; the new independent environment was installed from the unchanged lock.
- Rebuilt the model Compose service. [New deployed smoke evidence](security/monorepo-deployed-smoke.json) verifies checkout source bytes, authentication, healthy local HTTP, strict extraction, real model scores on five fictional fields and unprivileged service capabilities.
- [Fresh real-model privacy audit](security/monorepo-runtime-audit.json) passed: zero observed forbidden network-initiation calls or workload firewall drops, 538 captured local API packets, five deliberate IPv4 probe drops, two fail-closed startup cases, and server/live-worker privilege checks. IPv6 lacked a usable route, so its blocking rule remains unexercised by that probe. This does not audit the entire host/browser.

CI now discovers implemented spikes and gives each its own build/test/evaluation/privacy job. The original public measurements and historical privacy records remain unchanged. The proposed layout/semantic and classifier models have not been implemented by this migration.

The first monorepo CI run passed repository checks but failed in setup-uv's post-job cache save: the discovery-only job installs no dependencies and had no cache directory. Disable caching for that job; implemented-spike jobs retain dependency caching. This was CI orchestration, not a runtime or extraction failure.


## Full-schema second-spike verification (2026-12-02)

The full batch path supports typed/nested fields and ordered physical item rows. This verification replaces neither the historical baseline measurements nor the earlier scalar-only first-build record. The full public comparison is tracked separately in the [comparison report](spike2-comparison.md).

- Corrected v2 adapter: **120 local tests passed**, including four real-container lifecycle/boundary tests; **116 offline Linux unit tests passed**, four integration tests deselected there. The new text-provenance regressions failed before the fix and pass after it.
- Rebuilt parser/model and audit images; exact inventories match the runtime checkout. A fictional native invoice returned **20/20 requested values and 3/3 ordered rows in 89.3 seconds**. This is a development check, not public accuracy evidence.
- Both fresh native-call audits passed: zero forbidden initiations, loopback-only interfaces, deliberate external probes blocked with `ENETUNREACH`, successful unprivileged workloads and confirmed container teardown. [Exact audit receipts](security/spike2-full-runtime-audit.json); [reviewed scope and boundaries](security/spike2-full-privacy.md).
- Five repository-runner tests and ten Node checks passed before reporting additions. Two new reporting regressions subsequently passed: absent precision stays undefined and does not become a misleading zero-percent claim. The seven shared Python checks now run together in CI.
- The interrupted v1 comparison is not valid accuracy evidence: it stopped after eight completed cases because merged text was assigned to incorrect provenance regions/pages. [Interruption receipt](benchmarks/layout-semantic-v1-interruption.json). V2 restarts all 34 unchanged frozen cases.
- The runtime correction is committed as `f7fa5b48978d408ed4f19f2ff7deda37fd48869d`; all three [CI jobs passed](https://github.com/AndrewGodlewsky/OCR-capability/actions/runs/46950182823). Final comparison/reporting changes need their own final revision checks.

No browser UI automation was performed. The second spike is a CLI/batch path, not a deployed interactive service or calibrated classifier. Complete source traces cannot establish every business role, OCR character or row-continuation relationship.

Actual v2 corpus inspection also verifies the provenance repair: Parseur's merged label/invoice-number and total-label/amount items now split into their respective original character spans. In the 46-page EPA parser record, merged items `#/texts/233`, `#/texts/1568` and `#/texts/1577` now retain distinct fragments on pages 2/7, 23/24 and 24/26 respectively. The record retains all 46 pages and reports zero unresolved text-span associations. This checks source assignment, not the correctness of OCR or extracted business facts.

## Completed comparison and transport hardening

The complete [v2 report](benchmarks/layout-semantic-v2.json) contains all 24 originals and ten variants. A fresh reviewer independently recomputed every case across all three scoring views and all nine group/view summaries exactly. All original inputs and historical labels remain unchanged. Its 34 attempts include one timeout and two parser-output failures; no failed attempt was removed or replaced. The [comparison](spike2-comparison.md) records measured strengths and limitations.

Two subprocess protocol regressions failed before the stdout correction and pass afterward. They exercise cached loggers, native writes, child output and shutdown diagnostics. With that sole runtime change, **122 local tests passed**, including four real-container integration tests, and **118 offline Linux unit tests passed** (four integration tests deselected there). All five parser/model/audit/test images rebuilt successfully. Exact source inventories were verified in the four model-bearing images. The fictional native invoice remained exact on 20 values and three rows in 87.4 seconds. Both [fresh native-call audits](security/spike2-transport-runtime-audit-v1.json) passed; neither audit is a full-corpus or whole-host privacy certification.

Eight shared Python tests, both manifest checks, twelve Node tests, owning-spike/report lint and formatting passed. Both slide generators and the comparison-table generator reproduced their artifacts. Changed Markdown links and Python example syntax were checked. All eight new slides were rendered and visually inspected offline; actual bundled-font measurements found no overflow. Embedded font bytes, local links, unique IDs and encoding passed checks. Diagram 07 had no safety/geometry findings on the font-face-sanitized copy; the existing baseline gallery retains its previously documented font-data-URL and conservative text-width checker exceptions. Browser appearance and printing were not checked.

The separate [transport retest](spike2-transport-retest.md) preserves the full comparison and measures only its two affected cases. Current code is not claimed to have a second complete 34-case run after that correction. Final main-branch CI is checked against the pushed revision and reported with the delivery.

The intermediate `387771f` CI run failed shared-report formatting: the root script was formatted with the new spike's default width, while shared tooling is checked with the existing baseline configuration. Reformatting that script under its owning shared configuration resolves the mismatch; all 40 baseline/shared formatting targets and lint pass locally. No extraction or scoring behavior changed.

The completed transport retest produced review-required results for both affected inputs: FedEx 1/8 grounded values in 466.9 seconds, rotated OVRSEAS bill 0/24 in 186.9 seconds. Both parser JSON/source-hash checks passed. The full v2 report SHA-256 remains `7b1bf127e649af6bd9b16d8167ff27e6144e580bd3c61ee325a63a1948d8c4cd`; the separate retest report hash is `22a4252628b3a1a449a58245a5d8899fd968e137a94c9fa631424672368fda4c`.

Final-artifact CI caught nondeterministic ordering among equal-frequency issue counts in the generated Markdown table. A new regression reproduced three different outputs under three Python hash seeds before the fix. Sorting ties by issue name makes all three outputs identical. Eight shared Python tests now pass; numerical metrics and frozen report bytes are unchanged.

## NuExtract3 and field-confidence spike (2026-12-03 UTC)

The third independent project is implemented as a contained batch CLI. The final model experiment uses package source frozen at `4f5d08b`, immutable GPU image `sha256:81dff81fca1b971365b37de489821acb369d10e22c000880fa4924e3d85fe3db`, verified Q8 weights/BF16 projector and the pinned engine. Later reporting/audit-driver changes do not modify that package inventory.

- **116 model jobs completed:** 34 unchanged public cases in A, 48 preassigned fictional cases, and the same 34 public cases in C. No timeout/failure was removed. Original and variant cohorts remain separate. [Results](spike3-comparison.md), [generated comparison](benchmarks/field-confidence-v2-tables.md).
- Saved-output replay reproduced every raw-result hash, per-case score, summary and C correction count exactly, and confirmed the final package inventory. The historical second-spike report hash remains unchanged. [Replay receipt](benchmarks/field-confidence-v2-verification.json).
- **45 owning-spike tests passed locally and in the offline, read-only, unprivileged test container.** An independent whole-change review found three issues; their reproductions failed before fixes and passed afterward. Tests cover unsupported schemas, source ambiguity, output protocol/truncation, array order/limits, failed-case denominators, calibration leakage/one-class data, runtime-bound artifacts and network allowlists.
- **12 shared Python tests and 14 Node checks passed; three spike manifests validated.** Owning-spike/shared lint and formatting passed. CI has a separate model-free foundation job; it does not pretend to provision or benchmark the GPU model.
- CPU portability smoke returned all 17 fictional proposal values correctly in 120.2 seconds with verified Docker-volume weights. It is one case, not a CPU corpus comparison. GPU times are not presented as a matched hardware speedup.
- Final-image GPU native-call audit plus replay exercised actual OCR, model inference, scalar rereading and 17 experimental parameter predictions. Missing-asset failures made no model connection or download. Both logistic fitting stages were separately traced on artificial balanced fixtures; the actual benchmark calibration path was also traced and returned unavailable. [Audit receipts](security/spike3-runtime-audit.json) and [scope](security/spike3-privacy.md).
- The real confidence dataset had no wrong training/calibration proposals. No fitted probabilities, Brier improvement or threshold reliability is claimed. Rereading changed five correct values into wrong values; it remains off by default.
- Exact fictional PDF/schema/truth restoration passed on Windows and inside offline Linux. The original Windows manifest and measured receipts are preserved byte-for-byte; platform-dependent regeneration is not substituted for frozen inputs.
- Eight management slides and diagram 08 were rendered and inspected offline. Actual bundled-font measurements found no overflow; geometry, local links, IDs and encoding checks passed. Upstream diagram safety checking retains its documented font-data-URL and conservative-width exceptions. No browser or print inspection was performed.

GPU, CPU and test images built successfully. Build/download traffic is separate from document execution; audits do not certify the entire PC, driver, local result storage or a future production deployment. Final remote HEAD and CI are checked against the pushed revision at delivery.

The separate CPU native-call audit also passed: actual inference, scalar rereading and 17 experimental parameter predictions observed zero forbidden initiation calls; external IPv4/IPv6 probes were blocked. Its missing-assets case failed before a model connection, and both artificial classifier fitting stages passed with zero forbidden calls. CPU and GPU audit identities and confirmed cleanup are retained in the same receipts.

## Private shipment evaluation admission (2026-12-03)

The new standard-library test module failed before the scorer existed; all five regression tests pass with the implementation. They cover null/missing/numeric/boolean distinctions, strict strings, repeated ordered rows, failed-case denominators, immutable hashes and path containment. All 17 shared Python tests, 14 Node checks, three manifest checks and shared lint/format checks passed.

The private fixture contains 24 hashed files plus its pinned manifest. Local verification copied original inputs without changing them, reproduced every prior per-document/aggregate scalar and row metric exactly with the shared scorer, then restored the backup archive into a separate directory and verified all frozen hashes. This is scoring replay, not new inference. No model source, image, dependency, runtime or historical public benchmark changed. CI tests invented data only; private inputs/results remain ignored. See [the evaluation instructions](../bench/local/README.md).

## Second private shipment evaluation admission (2026-12-03)

The independent `shipment-02-v1` fixture preserves four PDFs and 65 hashed files plus its manifest, including the owner answers, six extraction passes and partitioned schemas. Both new regression tests failed before the case selector and partition-hash checks were implemented, then passed. All 19 shared Python tests, 14 Node checks, three manifest checks and shared lint/format checks passed.

Saved-output replay exactly reproduced every original aggregate, per-document and row metric for proposals and source-checked results, with identical prediction hashes. The backup archive passed its pinned hash and ZIP integrity check, restored to a fresh directory, and passed all 65 file hashes. The first fixture also passed its existing pinned manifest unchanged. No inference was rerun; private documents and answers remain excluded from GitHub and CI.

## Azure proposal and presentation (2026-12-03)

The research delivery adds an offline HTML proposal, local cost calculator, 20-slide management deck and three architecture views. No Azure resources were provisioned and no private inputs were uploaded. Three source-focused reviews checked capability/evaluation, security/setup and pricing; their refinements clarify model-monitoring retention, blob/queue endpoint separation, offline shadow acceptance, holdout reuse, reasoning-token billing and the proposed pilot budget cap.

Calculator regression tests failed before implementation, then passed. All 23 Node checks, 19 shared Python tests, three manifest checks and builder lint/format checks passed. Node executes the actual embedded calculator controls, including invalid-input clearing/reset, and the actual deck controller. Regeneration is deterministic; CI now rebuilds the Azure artifacts. Local links, anchors, IDs, encoding and embedded licensed-font bytes were verified.

All slide artwork and diagrams were rendered and inspected offline; actual-font bounds and diagram geometry passed after shortening labels. The diagram safety checker rejects embedded font data URLs; copies with only font-face rules removed pass, and local checks validate the actual font bytes. This exception is documented in the [presenter guide](azure/README.md). Full browser layout and printing remain unverified under the owner's no-browser-automation preference. No inference performance, Azure accuracy, cloud privacy enforcement or measured workload-cost claim is made.
