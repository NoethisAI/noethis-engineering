# Noethis Engineering

### Specialized intelligence, engineered for measurable quality and operating constraints

Noethis investigates local-first intelligence for risk-sensitive domains. The program evaluates analytical correctness, interpretation, failure behavior, responsiveness, resource use and maintainability as separate engineering concerns. Healthcare is the first research application.

**[Watch the V1 research prototype](https://youtu.be/V-z_uTQPziA)** · [Product vision and business case](https://github.com/NoethisAI/noethis-business)

> This repository contains an independently implemented fictional equipment service and reproducible evaluation. It does not distribute the private healthcare implementation, its model, its research fixtures or its proprietary architecture. The recorded prototype and public example are separate systems.

## V1 verification and performance

Historical observations from the separate private research candidate:

| Metric | Observed result | Scope |
|---|---:|---|
| Python non-database regression | 6,481 passed | 105 skipped, including 34 database-related |
| Frontend regression | 1,753 passed | One opt-in browser check skipped |
| **Combined main-run passes** | **8,234** | Ten Python subtests passed separately; excluded |
| Scripted browser readiness below 1 s | **180/180** | 20 observations on each of nine paths |
| Browser path-level p95 | **48.9–76.8 ms** | Nearest-rank p95 per path |
| Slowest browser observation | 539.9 ms | Same run |
| Local nested read-only API p95 | 1.1–1.2 ms | Three measured paths, 20 observations each; nested, not additive |
| Sampled app-only process-tree RSS | **1.393 GB** | Maximum observed across 185 usable of 194 samples |
| Sampled app-only process-tree footprint | 0.956 GB | Separate counter; not additive with RSS |
| Synthetic session export reconciliation | **61/61** | Later isolated audit exercise across four presentation perspectives |

**Measurement boundaries.** The browser and memory numbers describe one historical synthetic application-only run on a development Mac, with headless-browser observed readiness and fixed answers. No resident language model, model-backed generation, network deployment or concurrent users were measured in this run. The maximum sampled RSS includes the local service, controller and browser process tree and may double-count shared mappings. Counters overlap; excluded samples and gaps leave actual physical peaks unqualified. GB uses decimal units. The three API paths are nested in browser readiness, not extra independent observations.

The later audit correction reproduced 61 synthetic activity rows in its exported CSV and recorded 1,755 frontend passes, one opt-in skip and three relay unit-test passes. Those overlapping regression runs are not added to the headline. Neither the earlier timings nor memory numbers are attributed to this changed build. The activity exercise does not establish authenticated identity, durable access logs or compliance.

These development observations are not model-quality or production-deployment claims and cannot be reproduced from the equipment example below. No independent clinical quality, hallucination-rate, total model-resident memory ceiling or end-to-end generation guarantee is asserted.

## A reproducible public engineering example

The standalone fictional equipment service illustrates conventional request validation, scoped responses, measurement summaries, failure-path testing, chronological evaluation and runtime measurement. It is not a reduced implementation of the healthcare system or an AI model. Run it locally to inspect the actual behavior and reproduce its independent results.

## What the example demonstrates

- Explicit units, input validation, scoped queries and clear response contracts.
- Conventional persistent storage, duplicate detection and deterministic summaries.
- A local measurement workspace, a health endpoint, and actual read-only request checks for valid, scope-mismatched and invalid requests.
- Failure-path tests, separate analytical evaluation and runtime measurement.

```mermaid
flowchart TD
    UI["Local inspection UI"] --> API["Example HTTP service"]
    API --> V["Request validation"]
    V --> DB["Fictional SQLite readings"]
    DB --> S["Descriptive summary"]
    S --> API
    V --> E["Explicit error response"]
    E --> API
```

This diagram describes only the independently implemented example. There is no language generation, real healthcare data, production identity provider, clinical prediction or deployment workflow here. The scope header is caller-supplied example metadata, **not authentication or authorization suitable for production**.

## Reproduce the example

Python 3.12+ using the standard library. Run from this repository's root. Start a fresh, isolated fictional database:

```bash
scratch="$(mktemp -d)"
python3 -B example.py --db "$scratch/example.sqlite" --seed --port 5535
```

Open the clean address `http://127.0.0.1:5535/` (on macOS, `open 'http://127.0.0.1:5535/'`). Select an asset, inspect the summary, and run the three read-only boundary checks. Expected rejections are shown separately from unexpected failures. Stop the server with Ctrl-C. The temporary database is separate from any other service.

In another terminal:

```bash
curl http://127.0.0.1:5535/health
curl -H 'X-Example-Scope: north' 'http://127.0.0.1:5535/api/summary?asset=N-101'
```

| File | Purpose |
|---|---|
| [example.py](example.py) | Loopback HTTP server, validation, SQLite and summary |
| [ui.html](ui.html) | Local browser measurement and boundary-check interface |
| [tests](tests) | Unit and loopback HTTP regression checks |
| [evaluation.py](evaluation.py) | Constructed trend and chronological baseline |
| [benchmark.py](benchmark.py) | In-process SQLite and dispatch measurement |

```bash
python3 -B -m unittest discover -s tests -v
python3 -B evaluation.py
python3 -B benchmark.py
```

## Reproducible example results

| Measure | Local example observation |
|---|---:|
| In-process unit tests | 10 passed |
| Live HTTP tests | 4 passed in local execution; one separate reviewer environment could not bind loopback |
| Chronological split | 24 fit / 8 evaluation points |
| Last-training-value baseline MAE | 2.400000 invented units |
| Ordinary linear fit MAE | 0.194783 invented units |
| Warm in-process summary median | 0.0612 ms |
| Warm in-process summary p95 | 0.0712 ms |
| Warm in-process summary maximum | 0.0798 ms |

[Measurement record](docs/example-benchmark.json): 200 repeated warm observations after 20 warmups on one Darwin arm64 host, Python 3.15.2. The latency path is a direct dispatch with a SQLite summary of three fictional rows, not network, browser, model or production latency. The evaluation uses a deliberately constructed linear trend; its eight evaluation points are not independent evidence of real predictive quality. No memory benchmark is claimed for this example. Measurements will vary by machine and workload.

## Scope and deployment evaluation

The equipment example is standalone; historical healthcare regression counts, model results, browser timings and resource measurements are **not** outputs of this repository. The example has neither an AI model nor an authenticated production access layer.

For actual deployments, evaluation would need independent quality and failure-case criteria, access and data-governance verification, end-to-end latency, memory and resource measurement on intended hardware, and lifecycle and operational checks. A local service is not proof of security, compliance or physical capacity. Local model inference may avoid hosted per-token billing for eligible requests, but token processing and infrastructure costs remain.

We welcome technical critique of validation, measurement methodology, operational feasibility and failure modes.
