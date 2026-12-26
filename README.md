<h1 align="center">Casebook</h1>

<p align="center">Retrieve the policy for the right workspace, draft a cited reply and wait for a human decision.</p>

<p align="center"><a href="https://djordje3002.github.io/Casebook/"><strong>Preview the console ↗</strong></a> &nbsp; · &nbsp; Python · SQLite · Hybrid retrieval</p>

**Read-only preview** · [Run locally](#try-the-review-console) to draft, resume and approve cases.

[![Correct drafts on 30 supported tickets and false accepts on ten unsupported tickets](benchmark.svg)](https://djordje3002.github.io/Casebook/)

[Retrieval code](engine.py) · [Evaluation](#evaluation)

## One question, two valid answers

Ask how long to retain audit history. The fictional Amber workspace requires **30 days** and Blue requires **90 days**. Casebook filters policies by workspace before retrieval, then shows the relevant passage to the reviewer.

On **40 synthetic tickets**, the hybrid system drafted 28 of 30 supported answers correctly and accepted none of the 10 unsupported requests. This small, hand-written evaluation measures the prototype only.

## Try the review console

**GitHub Pages shows the interface only.** Drafting, resuming and reviewing cases require the local Python server. With Python 3.9 or newer, run these commands in the repository root. The default workflow uses only the standard library.

```sh
python3 -m unittest -v
python3 app.py
```

Open [the local console](http://127.0.0.1:8765/). Choose **Retention**, then **Draft response**. Check the cited paragraph before approving. Copy the case reference and use **Resume** after reloading to verify persistence.

| Same question, different workspace | Expected answer | Citation |
| --- | --- | --- |
| Amber, the default | 30 days | RET-A v2 §1 |
| Blue, started with `python3 app.py --team blue --port 8766` | 90 days | RET-B v8 §1 |

Use [the second console](http://127.0.0.1:8766/) for Blue and start a fresh case. Both example policies live in [policies.json](policies.json). If a policy changes while a draft is pending, the service marks the draft stale at review time.

### Terminal example

Use a fresh ID for each new ticket. The example below selects policy **RATE-07** and goes from `pending` to `approved`.

```bash
python3 app.py --action submit --id case42 --text "Our API hits 429"
python3 app.py --action read --id case42
python3 app.py --action approve --id case42
python3 evaluate.py
```

## Decision path

[engine.py](engine.py) handles retrieval and state transitions. [app.py](app.py) exposes the same operations through the local server and the command line.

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

This is a single-operator demo with fictional policies. The startup flag chooses the workspace. It has no user authentication, role management, encrypted case store or delivery integration. Use example text only. SQLite stores a request hash, citations, rankings and state and omits the raw ticket. The local database is disposable. The synchronous model call can block the demo server.

[Preview the console ↗](https://djordje3002.github.io/Casebook/) · [Project index](https://github.com/Djordje3002#project-index)
