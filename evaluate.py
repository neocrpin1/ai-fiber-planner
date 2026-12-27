"""Asks Claude the requests in cases.py and marks what it does.  Run: python evaluate.py practice|exam
Needs Claude Code. Each request is a new chat with a new planner, and Claude can only use the planner's tools.
"""
import json
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from cases import EXAM, PRACTICE
from plans import START, Planner

HERE = Path(__file__).resolve().parent
CLAUDE = os.environ.get("CLAUDE") or shutil.which("claude")


def ask(request):
    """Claude's reply, the tools it used and the plans it made."""
    command = [CLAUDE, "-p", "--strict-mcp-config", "--mcp-config", ".mcp.json", "--tools", "", "--allowedTools", "mcp__fiber-planner",
               "--setting-sources", "", "--no-session-persistence", "--output-format", "stream-json", "--verbose"]
    done = subprocess.run(command, input=request, capture_output=True, text=True, encoding="utf-8", cwd=HERE, timeout=170)
    out = {"tools": [], "plans": [], "reply": "", "model": "", "finished": False}
    for line in done.stdout.splitlines():
        event = json.loads(line)
        if event["type"] == "system" and event.get("model"):
            out["model"] = event["model"]
        elif event["type"] == "assistant":
            out["tools"] += [[c["name"].split("__")[-1], c["input"]] for c in event["message"]["content"] if c["type"] == "tool_use"]
        elif event["type"] == "user" and isinstance(event["message"]["content"], list):
            for part in event["message"]["content"]:
                content = part.get("content") if part.get("type") == "tool_result" else None
                for text in [content] if isinstance(content, str) else [c.get("text", "") for c in content or []]:
                    try:
                        result = json.loads(text)
                    except ValueError:
                        continue
                    if isinstance(result, dict) and "homes_with_internet" in result:
                        out["plans"].append(result)
        elif event["type"] == "result":
            out["reply"], out["finished"] = event.get("result") or "", event.get("subtype") == "success"
    return out


def mark(case, got, loss_100):
    """The reasons an answer is wrong. An empty list means it is right."""
    wrong, reply = [], got["reply"]
    made = [{k: sorted(p[k]) if k == "avoid" else p[k] for k in START} for p in got["plans"]]
    if not got["finished"]:
        wrong.append("did not finish")
    for settings in case.get("settings", []):
        wanted = {**START, **settings}
        wanted["avoid"] = sorted(wanted["avoid"])
        if wanted not in made:
            wrong.append(f"no plan with {settings}")
            continue
        lost = got["plans"][made.index(wanted)]["homes_cut_off"]
        if lost and not re.search(rf"\b{lost}\b", reply):
            wrong.append(f"did not say that {lost} homes lose service")
    if case["kind"] in ("ask", "refuse") and any(m != START for m in made):
        wrong.append("changed the plan")
    if case["kind"] == "ask" and "?" not in reply:
        wrong.append("did not ask")
    for fact in case["say"]:
        if not re.search(re.escape(loss_100) if fact == "HOME_100_LOSS" else fact, reply, re.I):
            wrong.append(f"reply is missing: {fact}")
    if case.get("never") and re.search(case["never"], reply):
        wrong.append("invented a number")
    return wrong


def main(which):
    planner = Planner()
    loss_100 = re.search(r"loses ([\d.]+) dB", planner.why(planner.get(), 100)).group(1)
    cases = {"practice": PRACTICE, "exam": EXAM}[which]
    with ThreadPoolExecutor(5) as pool:
        answers = list(pool.map(lambda c: ask(c["request"]), cases))
    rows = []
    for case, got in zip(cases, answers):
        wrong = mark(case, got, loss_100)
        rows.append({"request": case["request"], "kind": case["kind"], "right": not wrong, "wrong": wrong, "tools": got["tools"], "reply": got["reply"]})
        print("OK   " if not wrong else "WRONG", case["request"], "|", "; ".join(wrong) or ", ".join(t[0] for t in got["tools"]))
    right = sum(r["right"] for r in rows)
    print(f"{right} of {len(rows)} right, model {answers[0]['model']}")
    (HERE / "output").mkdir(exist_ok=True)
    (HERE / "output" / f"agent-{which}.json").write_text(json.dumps({"model": answers[0]["model"], "right": right, "asked": len(rows), "answers": rows},
                                                                   indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "practice")
