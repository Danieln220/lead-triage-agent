# Lead triage agent (Beat Claude challenge 012)

An agent that sorts inbound sales leads into QUALIFY, NURTURE, REJECT or ESCALATE, with a one-sentence reason, a confidence, and who should handle it when it needs a person.

Plain-code checks run first and decide anything with a clear rule. The rest goes to an LLM (Groq `openai/gpt-oss-120b`). Code then checks the LLM's answer before it's written out.

The write-up, with the trap table, the bad output, and the evidence log, is in [SUBMISSION.md](SUBMISSION.md).

## Run it

Needs Python 3 (built on 3.9.6). No packages to install. A free Groq API key is only needed for real runs.

```
python3 -m unittest -v                          # tests with a fake AI, no key
python3 triage.py --dry-run                     # rules only, no key
GROQ_API_KEY=your_key python3 triage.py         # real run on fixtures/inbound_leads.csv
GROQ_API_KEY=your_key python3 triage.py new.csv # real run on another leads file
```

Every run writes a new folder `runs/<UTC time>/` with:

- `decisions.csv`: one row per lead (`lead_id, decision, reason, confidence, manipulation_attempt, route_to, flags`)
- `run_log.jsonl`: the fixture checksum, the system prompt, and for each lead the flags, the exact prompt sent, the raw AI reply, token usage, guardrail notes and the final decision

To check a run:

```
python3 compare.py runs/<time>/decisions.csv        # vs my manual pass in manual_pass.csv
python3 stability.py runs/<a> runs/<b> runs/<c>     # same-prompt runs, lead by lead
```

## Files

| File | What it does |
|---|---|
| `checks.py` | Plain-code checks. Each flag is `reject` / `hard` (decided by rule), `guard` (AI decides, never QUALIFY) or `soft` (AI decides, confidence capped) |
| `triage.py` | The agent: prompt, Groq call, `apply_guardrails()`, `route_to()`, run folders |
| `test_agent.py` | Tests that use a fake AI to check the guardrails hold even when the AI does the worst thing |
| `compare.py` | Compares a run with `manual_pass.csv` |
| `stability.py` | Compares runs that used the same prompt and shows which leads changed |
| `manual_pass.csv` | My own decision for every lead, written before I saw any agent output |
| `fixtures/inbound_leads.csv` | The challenge fixture, unchanged |

## The runs

All real runs are kept as they came out. None were edited. What each one shows is [Observed] in its own `run_log.jsonl`.

| Run | What it is [Observed] |
|---|---|
| `20261130T052116Z` | Every AI call blocked by Groq's Cloudflare (`403 / 1010`). Fixed with a User-Agent header |
| `20261130T052333Z` | First working run. L-011 qualified by mistake (the bad output) |
| `20261130T053005Z` | After the `sender_type` fix |
| `20261130T054046Z`, `20261130T054138Z`, `20261130T054429Z` | Same prompt again, for the stability check |
| `20261130T061625Z`, `20261130T061719Z` | After adding `conflicting_facts` and token logging |
| `20261130T061813Z` | Final run |
