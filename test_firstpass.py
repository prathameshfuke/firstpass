from firstpass import build_request, decide


def answers(kind="bug", conf=0.9, score=1.6, repro=0.1, dup="7", p=0.9):
    return {
        "kind": {"choice": kind, "confidence": conf},
        "severity": {"score": score},
        "has_repro": {"noul": repro},
        "duplicate": {"choice": dup, "probabilities": {dup: p}},
    }


assert decide(answers())[0] == ["bug", "severity: high", "needs-repro", "possible-duplicate"]
assert decide(answers(conf=0.2)) == (["needs-triage"], [])
assert decide(answers(kind="enhancement", dup="none")) == (["enhancement"], [])
assert decide(answers(repro=0.9, p=0.5, score=0.2))[0] == ["bug", "severity: low"]
assert "duplicate" not in build_request({"title": "t", "body": None}, [])["questions"]
q = build_request({"title": "t"}, [{"number": 7, "title": "x"}])["questions"]["duplicate"]
assert list(q["criteria"]) == ["none", "7"]
print("ok")
