"""firstpass: first-pass GitHub issue triage with Jev. label type and severity, flag duplicates and missing repro steps.

Issue text is untrusted and can sway the model, so this only adds labels and one
fixed-text comment. It never closes or edits anything.
"""
import json
import os
import sys
import urllib.request

SEVERITY = ["low", "medium", "high"]
MIN_CONFIDENCE = 0.7  # tune these two on your own repo's history
MIN_DUPLICATE = 0.8


def call(url, token, body=None):
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode() if body else None,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "firstpass",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        return json.load(res)


def build_request(issue, others):
    questions = {
        "kind": {
            "type": "choice",
            "instructions": "What kind of issue is this?",
            "criteria": {
                "bug": "Reports something broken or behaving incorrectly",
                "enhancement": "Asks for a new feature or an improvement",
                "question": "Asks how to use the project",
                "other": "None of the above, including spam",
            },
        },
        "severity": {
            "type": "score",
            "instructions": "How severe is the reported problem?",
            "criteria": [
                "Cosmetic or minor inconvenience",
                "A feature is broken but a workaround exists",
                "Crash, data loss, security hole, or blocked with no workaround",
            ],
        },
        "has_repro": {
            "type": "noul",
            "instructions": "The issue gives concrete steps or code that reproduce the problem",
        },
    }
    if others:
        # "none" goes first on purpose: Jev leans toward the first option.
        criteria = {"none": "No listed issue reports the same problem"}
        criteria.update({str(o["number"]): o["title"] for o in others})
        questions["duplicate"] = {
            "type": "choice",
            "instructions": "Which existing issue reports the same problem as this one?",
            "criteria": criteria,
        }
    # ponytail: body cut at 8000 chars, duplicates matched on titles only
    state = {"title": issue["title"], "body": (issue.get("body") or "")[:8000]}
    return {"model": "jev-latest", "state": state, "questions": questions}


def decide(answers):
    labels, notes = [], []
    kind = answers["kind"]
    if kind["confidence"] < MIN_CONFIDENCE:
        return ["needs-triage"], notes
    if kind["choice"] != "other":
        labels.append(kind["choice"])
    if kind["choice"] == "bug":
        labels.append(f"severity: {SEVERITY[round(answers['severity']['score'])]}")
        if answers["has_repro"]["noul"] < 0.3:
            labels.append("needs-repro")
            notes.append("Could you add steps or a small code sample that reproduces this?")
    dup = answers.get("duplicate")
    if dup and dup["choice"] != "none" and dup["probabilities"][dup["choice"]] >= MIN_DUPLICATE:
        labels.append("possible-duplicate")
        notes.append(f"This may be a duplicate of #{dup['choice']}.")
    return labels, notes


def main():
    repo = os.environ["GITHUB_REPOSITORY"]
    gh = os.environ["GITHUB_TOKEN"]
    api = f"https://api.github.com/repos/{repo}/issues"
    if len(sys.argv) > 1:  # dry run on an existing issue: python firstpass.py 42
        issue, dry = call(f"{api}/{int(sys.argv[1])}", gh), True
    else:
        with open(os.environ["GITHUB_EVENT_PATH"]) as f:
            issue, dry = json.load(f)["issue"], False

    # ponytail: only the 100 newest open issues; add search if the backlog is bigger
    others = [
        o for o in call(f"{api}?state=open&per_page=100", gh)
        if "pull_request" not in o and o["number"] != issue["number"]
    ]
    res = call("https://api.typesafe.ai/v1/systemone", os.environ["TYPESAFE_API_KEY"],
               build_request(issue, others))
    labels, notes = decide(res["answers"])
    print(json.dumps({"labels": labels, "notes": notes, "usage": res.get("usage")}))
    if dry:
        return
    if labels:
        call(f"{api}/{issue['number']}/labels", gh, {"labels": labels})
    if notes:
        call(f"{api}/{issue['number']}/comments", gh,
             {"body": "\n\n".join(notes) + "\n\n_Automated triage; it can be wrong._"})


if __name__ == "__main__":
    main()
