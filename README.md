# Chutes ticket classifier

[![Ticket acceptance](https://github.com/Shang627/TaoShield-Ticket-Demo/actions/workflows/quality.yml/badge.svg)](https://github.com/Shang627/TaoShield-Ticket-Demo/actions/workflows/quality.yml)

A standalone Python app that triages a short customer support message into a category, order ID and urgency flag. Its [workflow](.github/workflows/quality.yml) uses [TaoShield v0.4](https://github.com/Shang627/TaoShield/tree/f406bd8bb3f11634c8dfa424cf53a92f4010fb4d) by exact commit. No local TaoShield checkout or Chutes key is needed for CI.

## Try it without spending credits

Use Python 3.11+ in this directory.

```sh
python -m unittest -v
python app.py "A shipment for TS-1205 arrived with one item missing."
```

The default command prints the exact unsigned request for inspection. To send **one paid inference**, install `python -m pip install -r requirements.txt`, configure `CHUTES_API_KEY` privately in your local environment and run `python app.py --send`. Use synthetic tickets only. Do not commit keys. The app validates the streamed response and prints a JSON result such as `{"category":"delivery","order_id":"TS-1205","urgent":false}`.

## What runs on a pull request

The classifier and the pinned Action both read [chutes.json](chutes.json) and [prompt.txt](prompt.txt). The app sends the model string and prompt to Chutes only on explicit request. The Action looks up live public deployment metadata, re-scores previously recorded Chutes responses, verifies prompt equality and checks every model. Neither CI job calls a paid inference endpoint.

| Acceptance criterion | Policy |
|---|---|
| Common miner concentration | 0% maximum |
| Correct structured classification within 10 seconds | At least 27 of 30 tickets per model |
| P95 end-to-end latency | At most 6,000 ms |
| Mean metered cost per ticket | At most USD 0.0006 |
| Directory estimate per request | At most USD 0.00118 for 1,000 input and 200 output tokens |
| Evidence | Matching deployment and version, no older than 168 hours |

See **Live Chutes ticket acceptance** for the per-model summary and the `live-ticket-acceptance` artifact. Policy rejection returns 1. Missing evidence, stale measurements or a prompt mismatch return 2. Both fail CI. A failed run can be expected when the recorded Chutes versions or measurements expire. Review fresh evidence and pin a new Action commit before using it for release.

## Reproduce the negative case

For the recorded deployments, setting `max_p95_ms` to 5000 in a test branch rejects GLM (5,749 ms) even when miner overlap is zero. Restoring the example's 6,000 ms threshold accepts both measured latencies. For a time-independent replay use the [frozen snapshot and instructions](https://github.com/Shang627/TaoShield/blob/f406bd8bb3f11634c8dfa424cf53a92f4010fb4d/QUALITY.md). The main application always keeps the original 6,000 ms limit.

This repository demonstrates a second consumer codebase maintained by the TaoShield author. The recorded per-model batches ran at different times. They do not measure runtime traffic shares or actual failover.
