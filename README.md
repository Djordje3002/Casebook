# Casebook

A local support assistant that retrieves scoped policies, drafts answers with exact citations and waits for a reviewer. A policy edit invalidates an outstanding approval. Python and SQLite run the full workflow offline.

![Benchmark comparing correct support drafts](benchmark.svg)

## Try the review console

Use Python 3.9+ with no additional packages.

```bash
python3 app.py
```

Open [the local console](http://127.0.0.1:8765). Submit the retention example. The Amber workspace returns a 30-day policy. Copy the case reference, reload, resume the case and approve it. Start the server with `--team blue` to try the same question under the 90-day policy. Use separate ports when running both.

For a terminal demo, use a fresh case ID for each request.

```bash
python3 app.py --action submit --id case42 --text "Our API hits 429"
python3 app.py --action read --id case42
python3 app.py --action approve --id case42
python3 evaluate.py
python3 -m unittest -v
```

## Decision path

1. Filter the catalog by workspace and retirement status **before** fitting the index. Shared documents are visible to both workspaces.
2. Score policy text with BM25. Independently match the request to labeled example tickets using TF-IDF word and character trigram cosine similarity. Fuse the bounded lexical score and nearest-example similarity with weights 0.45 and 0.55.
3. Escalate below a score of 0.28 or a winning margin of 0.085. These are heuristic scores, not probabilities.
4. Optionally require a second vote from a local model. Only a matching policy ID may proceed. The model cannot write the answer or approve a case.
5. Copy policy steps verbatim and attach document ID, revision and paragraph. Persist the result and an event in one SQLite transaction. A duplicate request key returns the stored outcome. A conflicting request is rejected.
6. Recompute the policy fingerprint on review. Only pending cases can transition to approved, rejected or stale. Nothing is sent externally.

## Evaluation

The 40 hand-written tickets in [evaluate.py](evaluate.py) are separate from the examples in [policies.json](policies.json). Both rankers use the same rejection thresholds. See [all per-ticket results](metrics.json).

| Retrieval | Top 1 on 30 supported | Correct drafts | False accepts on 10 unsupported | Supported tickets escalated |
|---|---:|---:|---:|---:|
| BM25 | 30 | 27 | 2 | 3 |
| Hybrid | 30 | 28 | 0 | 2 |

Top-1 ranking was tied. The difference came from the rejection policy. The hybrid path escalated a misspelled invoice request and a short 2FA request. The dataset is small, synthetic and authored alongside the system. Real deployment requires independently labeled traffic and threshold calibration by workspace.

## Optional local model

With an existing Ollama installation and a downloaded model, pass its local name to `python3 app.py --model MODEL_NAME`. The adapter sends the ticket and up to three scoped titles to the loopback endpoint. Unavailable or disagreeing selectors force escalation. Tests use a stand-in selector. The benchmark runs without a language model.

## Scope

This is a single-operator demo with fictional policies. The startup flag chooses the workspace. It has no user authentication, role management, encrypted case store or delivery integration. Use example text only. SQLite stores a request hash, citations, rankings and state rather than the raw ticket. The local database is disposable. The synchronous model call can block the demo server.
