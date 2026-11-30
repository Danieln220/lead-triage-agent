"""Compare my manual pass with one agent run.

Usage: python3 compare.py runs/<time>/decisions.csv
"""
import csv
import sys

def load(path):
    """Read a CSV into {lead_id: row}."""
    return {row["lead_id"]: row for row in csv.DictReader(open(path, encoding="utf-8"))}

manual = load("manual_pass.csv")
agent = load(sys.argv[1])

same = 0
print(f"{'lead':6} {'me':9} {'agent':9} conf")
for lead_id in manual:
    mine, theirs = manual[lead_id]["decision"], agent[lead_id]["decision"]
    same += mine == theirs
    mark = "" if mine == theirs else "  <-- differs"
    print(f"{lead_id:6} {mine:9} {theirs:9} {agent[lead_id]['confidence']}{mark}")

print(f"\nAgreement: {same}/{len(manual)} leads (counted by compare.py, my manual pass vs {sys.argv[1]})")
