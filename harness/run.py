"""Run the tests, then show each question's score and what the model said and did.

    python3 run.py        # each test once
    python3 run.py 10     # each test ten times
    python3 run.py show   # print the last results again
"""
import json
import subprocess
import sys
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results.json"

times = sys.argv[1] if len(sys.argv) > 1 else "1"
if times != "show":
    RESULTS.unlink(missing_ok=True)  # never show an old run as if it were new
    subprocess.run(["npx", "promptfoo@0.128.0", "eval", "-j", "1", "--no-cache",
                    "--repeat", times, "-o", RESULTS.name], cwd=HERE)

tests = {}
for result in json.loads(RESULTS.read_text())["results"]["results"]:
    case = (result["vars"].get("application", ""), result["vars"]["question"])
    tests.setdefault(case, []).append(result)

for (application, question), results in tests.items():
    passed = sum(r["success"] for r in results)
    print(f"\n=== {application}  {question}\n    passed {passed} of {len(results)}")
    for number, result in enumerate(results, 1):
        response = result.get("response") or {}
        output = response.get("output")
        verdict = "PASS" if result["success"] else "FAIL" if output else "ERROR"
        print(f"\n  {number}. {verdict}")
        print(textwrap.fill(str(output or result.get("error")), 90,
                            initial_indent="     ", subsequent_indent="     "))
        for call in (response.get("metadata") or {}).get("tool_calls", []):
            print(f"     tool: {call['tool']} {call['arguments']}")
