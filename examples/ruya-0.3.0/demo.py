"""Offline example for the 0.3.0 research & review pipeline.

All evidence and reader messages are invented. There is no model client.
"""
import json
import sys

import research
import sampler
from gates import eligible, method


DAY = "2031-04-12"
NOTES = [
    ("east", "East", "Two-line shelf labels reduced sorting mistakes in the east library."),
    ("west", "West", "A separate trial in the west library used two lines and improved reshelving."),
    ("garden", "Garden", "The courtyard now has a bench near the gate."),
    ("clock", "Atrium", "The clock was moved from the doorway to the far wall."),
]
# A back-catalog note is deliberately outside today's sampling pool.
EXTRA = ("mini", "Annex", "Exception: miniature shelves only fit a single line of text.")


def row(note):
    key, area, text = note
    return dict(id=key, doc_id="doc-" + key, text=text, start=1, end=1,
                area=area, kind="note", date=DAY, event_id="visit-" + key)


def passage(item):
    return {key: item[key] for key in ("id", "doc_id", "start", "end", "text")}


def archive(name, args):
    """Read from the in-memory fixture. The 0.01 score is synthetic."""
    items = [passage(row(n)) for n in NOTES + [EXTRA]]
    if name == "search":
        query = args["query"].strip().lower()
        hits = [i for i in items if query and query in i["text"].lower()]
        return {"hits": [dict(i, score=0.01) for i in hits[:args["limit"]]]}
    if name == "read":
        for item in items:
            if item["doc_id"] == args["doc_id"] and args["start"] == 1:
                return {"citations": [item]}
    return {"error": "unavailable"}


def request(name, query="", doc=""):
    return dict(tool=name, question="Does the same rule fit every shelf?",
                query=query, doc_id=doc, other_id="", start=1, offset=0, limit=3, mode="text")


def blank_skill():
    return dict(when="", steps=[], exception="", test="")


def proposals():
    evidence = ["east", "west"]
    candidate = dict(source_ids=evidence, target_id="east", counter_ids=[],
                     reason="The east and west branches independently reported fewer errors.",
                     important=True, is_draft=False)
    return [
        dict(candidate, kind="skill", local_id="pilot", success_ids=evidence,
             target="Pilot a two-line label", scope="Full-size shelves only",
             action="Run a small shelf trial before extending the change.",
             skill=dict(when="Testing labels on full-size shelves",
                        steps=["Record the initial error count.", "Test the new label on one shelf."],
                        exception="Skip miniature shelves with space for a single line.",
                        test="Compare mistakes over the next 50 returns.")),
        dict(candidate, kind="link", local_id="all", success_ids=[],
             target="Extend the change to every shelf", scope="All shelves",
             action="Use two lines everywhere.", skill=blank_skill()),
    ]


def decision(key, verdict, reason):
    return dict(candidate_id="researcher_a:" + key, verdict=verdict,
                reason=reason, counter_ids=["mini"], supporting_ids=["east", "west"],
                duplicate_of="", revised_scope="", revised_action="", revised_skill=blank_skill())


def revision(key, choice):
    return dict(candidate_id="researcher_a:" + key, decision=choice, reason="Respect the size limit.",
                source_ids=[], success_ids=[], counter_ids=[], scope="", action="", skill=blank_skill())


class Reader:
    """A scripted test double. The research module owns the real turn sequence."""

    def __init__(self, role, work):
        self.role = role
        self.step = 0
        self.stats = []

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def ask(self, prompt, schema):
        self.stats.append({"role": self.role, "turn": len(self.stats) + 1})
        reply = dict(decision="finalize", summary="Fixture response.", tool_requests=[])
        if schema == research.RESEARCH_TURN_SCHEMA:
            if self.role == research.RESEARCHER_A:
                return dict(reply, candidates=proposals())
            if "researcher_a:pilot" in prompt:
                raise ValueError("Peer proposal leaked into the independent phase")
            self.step += 1
            if self.step == 1:
                return dict(reply, decision="tool_call", candidates=[],
                            tool_requests=[request("search", query="miniature")])
            if self.step == 2:
                if "doc-mini" not in prompt:
                    raise ValueError("Search missed the archived exception")
                return dict(reply, decision="tool_call", candidates=[],
                            tool_requests=[request("read", doc="doc-mini")])
            if "single line" not in prompt:
                raise ValueError("Source text missing")
            return dict(reply, candidates=[])
        if schema == research.REVIEW_TURN_SCHEMA and self.role == research.RESEARCHER_B:
            return dict(reply, verdicts=[
                decision("pilot", "approve", "The pilot explicitly excludes miniature shelves."),
                decision("all", "reject", "The miniature shelf cannot fit a second line."),
            ])
        if schema == research.REVISION_TURN_SCHEMA and self.role == research.RESEARCHER_A:
            return dict(reply, revisions=[revision("pilot", "keep"), revision("all", "withdraw")])
        raise ValueError("Unplanned turn")


def run():
    rows = [row(n) for n in NOTES]
    seed_ids, plan, _ = sampler.select(rows, DAY, budget=500)
    items = {i["id"]: i for i in rows + [row(EXTRA)]}
    events = []
    result = research.run(
        [passage(items[k]) for k in seed_ids], archive, {},
        lambda name, **data: events.append({"event": name, **data}),
        session_factory=Reader,
    )
    if result["errors"] or result["scope"]["stopped_early"] or not result["independence"]["verified"]:
        raise RuntimeError("The scripted review did not finish cleanly")
    refs = {k: dict(passage(items[k]), derived=False, event=items[k]["event_id"])
            for k in result["evidence_refs"]}
    ready, checks = eligible(result, refs)
    if len(ready) != 1 or len(result["rejected"]) != 1:
        raise RuntimeError("Fixture expectations changed")
    fingerprint, card = ready[0]
    keys = [card["target_id"], *card["source_ids"], *card["counter_ids"]]
    citations = ["- " + key + " (line 1) · " + refs[key]["text"] for key in keys]
    draft = method(card, fingerprint[:12], citations)
    return dict(seed=seed_ids, sampling=plan, research=result, events=events,
                checks=checks, card=card, draft=draft)


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--draft"], ["--json"]):
        raise SystemExit("Usage: python demo.py [--draft | --json]")
    run_data = run()
    if "--json" in sys.argv:
        print(json.dumps(run_data, indent=2, ensure_ascii=False))
    elif "--draft" in sys.argv:
        print(run_data["draft"])
    else:
        report = run_data["research"]
        print("Offline fixture | scripted readers | synthetic scores")
        print("Seed:", ", ".join(run_data["seed"]))
        print("Found outside the seed:", ", ".join(report["scope"]["discovered_doc_ids"]))
        print("Independent phases completed before review:", report["independence"]["verified"])
        print("Approved:", run_data["card"]["target"], "|", run_data["card"]["scope"])
        print("Rejected:", report["rejected"][0]["target"])
        print("Reason:", report["rejected"][0]["reviews"][-1]["reason"])
        print("Draft available on stdout with --draft. No files installed.")

