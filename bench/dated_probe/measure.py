"""Offline evidence coverage for #1596. Run from this checkout with Python 3.12."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from v3_package_helpers import isolated_env, run_python

CAP = 4500
MODES = ("cli", "hook")
METRICS = ("combined", "single", "union")


def score(facts, combined, singles):
    return {
        "combined": [int(fact in combined) for fact in facts],
        "single": [int(fact in text) for fact, text in zip(facts, singles)],
        "union": [int(any(fact in text for text in singles)) for fact in facts],
    }


def measure(case):
    item, reverse, repeat = case
    sections, gold = item["sections"], item["gold"]
    assert len(sections) == 6 and len(item["singles"]) == len(gold) == 3
    assert len(set(gold)) == 3 and all(type(i) is int and 0 <= i < 6 for i in gold)
    facts = [sections[i]["fact"] for i in gold]

    def paragraph(s):
        date.fromisoformat(s["day"])
        return f"## {s['day']} · {item['name']} · {s['heading']}\n{s['fact']} {(' ' + s['filler'])*repeat}\n"

    order = sections[::-1] if reverse else sections
    note = "# " + item["name"] + "\n" + "".join(map(paragraph, order))
    assert all(note.count(s["fact"]) == 1 for s in sections)
    with tempfile.TemporaryDirectory() as folder:
        base = Path(folder).resolve()
        vault = base / "vault"
        vault.mkdir()
        (vault / "atlas.md").write_bytes(note.encode())
        env = isolated_env(base / "home")

        def run(*args, payload=None):
            argv = ["--vault", vault, "--state", base / "state", "--json", *args]
            proc = run_python(ROOT / "scripts/beyin_v3.py", argv, base, env, payload)
            proc.check_returncode()
            return json.loads(proc.stdout)

        if run("sync")["status"] != "succeeded":
            raise RuntimeError("Synthetic vault sync failed")

        def retrieve(mode, question):
            if mode == "cli":
                rows = run("context", question, "--no-sync", "--limit", "5", "--budget-chars", "5000")["records"]
            else:
                job = run("hook", "run", "prompt-context", "--harness", "codex", "--budget-ms", "3800",
                          payload={"prompt": question, "session_id": "probe"})
                if job["timed_out"]:
                    raise TimeoutError(item["name"])
                header, _, block = job["context"].partition("\n")
                if header and not header.startswith("V3 source-backed context"):
                    raise ValueError("Unexpected hook output")
                rows = json.loads(block)["records"] if block else []
            return "\n".join(row["text"] for row in rows if row["source"] == "atlas.md")

        out = {"name": item["name"], "reverse": reverse, "chars": len(note), "repeat": repeat}
        for mode in MODES:
            combined = retrieve(mode, item["question"])
            singles = [retrieve(mode, q) for q in item["singles"]]
            # Keep prefixes from the same responses. Never redistribute unused space.
            clipped = [text[:CAP // 3] for text in singles]
            out[mode] = {
                "raw": score(facts, combined, singles),
                "capped": score(facts, combined[:CAP], clipped),
                "chars": {"combined": len(combined), "singles": list(map(len, singles))},
            }
        return out


def summarize(results):
    summary = []
    for repeat in (1, 4):
        for mode in MODES:
            rows = [row[mode] for row in results if row["repeat"] == repeat]
            for window in ("raw", "capped"):
                scores = [row[window] for row in rows]
                summary.append({
                    "repeat": repeat, "mode": mode, "window": window,
                    "cases": len(rows), "facts": 3 * len(rows),
                    "hits": {k: sum(sum(s[k]) for s in scores) for k in METRICS},
                    "complete": {k: sum(all(s[k]) for s in scores) for k in METRICS},
                })
    return summary


if __name__ == "__main__":
    items = json.loads((HERE / "fixtures.json").read_text(encoding="utf-8"))
    assert len(items) == 9
    cases = [(item, reverse, repeat) for item in items for reverse in (False, True) for repeat in (1, 4)]
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(measure, cases))
    print(json.dumps({"summary": summarize(results), "results": results}, indent=2))
