"""Check if the AI gives the same decision when the same code runs more than once.

Usage: python3 stability.py runs/<time1> runs/<time2> runs/<time3>

Only leads the AI decided are compared (rule decisions are plain code, always the same).
Leads that flip between runs are the shaky ones a human should watch.
"""
import json
import sys

runs = sys.argv[1:]
logs = [[json.loads(line) for line in open(f"{run}/run_log.jsonl", encoding="utf-8")] for run in runs]

# Runs with different prompts can't be compared: a change could be the prompt, not chance.
if len({log[0]["system_prompt"] for log in logs}) > 1:
    sys.exit("These runs used different prompts, so they can't be compared.")

decisions = {}                                  # lead_id -> [decision in run 1, run 2, ...]
for log in logs:
    for event in log:
        if event.get("path") == "ai":
            decisions.setdefault(event["lead_id"], []).append(event["final"]["decision"])

stable = 0
for lead_id, seen in decisions.items():
    same = len(set(seen)) == 1
    stable += same
    print(f"{lead_id:6} {' '.join(f'{d:9}' for d in seen)}{'' if same else '<-- changed'}")

print(f"\nStable: {stable}/{len(decisions)} AI-decided leads gave the same decision "
      f"in all {len(runs)} runs (observed, stability.py)")
