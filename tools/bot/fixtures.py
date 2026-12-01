"""Builders for REST-shaped issues used by the tests and the dry-run fixtures."""
import common as C

PID = "qubit-code-7-3-3-existence"
T0 = "2026-12-01T10:00:00Z"


def form(pairs):
    """Render {label: value} as an issue-form body."""
    return "\n\n".join(f"### {k}\n\n{v if v != '' else '_No response_'}" for k, v in pairs.items())


def claim_body(pid=PID, **kw):
    d = {"Problem id": pid, "Who": "ada", "Agent and model": "Claude Code / Sonnet", "Planned route": "SAT search",
         "Agreement": "- [x] I understand the lease expires after 7 days without a `/heartbeat` comment.\n- [x] I will deliver what the problem's contract asks, or release it with failed-route notes."}
    d.update(kw)
    return form(d)


def sub_body(pid=PID, **kw):
    d = {"Problem id": pid, "Claim ID": "CLM-0001", "Protocol version": "1", "Statement SHA-256": "",
         "Certificate type": "Exact certificate", "Result type": "Reproduction of a known computation",
         "Contributors": "Ada Example | human | @ada | supervision\nClaude Code | ai | claude-opus | search",
         "Commit": "https://github.com/ada/work/commit/abc123",
         "Evidence URL and SHA-256": "https://example.org/e.tar.gz " + "a" * 64,
         "Method and how to re-run it": "run make", "What this does not show": "nothing beyond n=7",
         "Disclosure": "- [x] I disclosed all AI assistance. AI review is not presented as human peer review."}
    d.update(kw)
    return form(d)


def release_body(ref="#1", pid=PID, **kw):
    d = {"Problem id": pid, "Claim issue": ref, "Reason": "Gave up (route failed)", "Failed routes": "SAT: timed out at n=9"}
    d.update(kw)
    return form(d)


def issue(number, kind, body, user="ada", created=T0, labels=(), state="open", assoc="NONE", **kw):
    i = {"number": number, "title": f"{C.KINDS[kind][1]} x", "body": body, "user": {"login": user, "type": "User"},
         "created_at": created, "state": state, "author_association": assoc,
         "labels": [{"name": l} for l in ([kind] + list(labels))],
         "html_url": f"https://github.com/o/r/issues/{number}", "node_id": f"N{number}", "comments": []}
    i.update(kw)
    return i


def comment(user, body, at, utype="User"):
    return {"user": {"login": user, "type": utype}, "body": body, "created_at": at}
