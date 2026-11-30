"""Recover earlier attempts of Claude-CLI subject calls from local CLI transcripts
(~/.claude/projects/-private-tmp-mas-subj-cwd) and match them to v2 job prompts."""
import glob, json, os, hashlib, collections
V2 = str(__import__("pathlib").Path(__file__).resolve().parents[1])  # the v2/ folder
TR = os.path.expanduser("~/.claude/projects/-private-tmp-mas-subj-cwd")

def norm(s):
    return " ".join(s.split())

sessions = []
for f in glob.glob(os.path.join(TR, "*.jsonl")):
    prompt = None; ts = None; final = None; err = None
    for line in open(f, errors="replace"):
        try:
            o = json.loads(line)
        except Exception:
            continue
        if o.get("type") == "user" and prompt is None:
            c = o.get("message", {}).get("content")
            if isinstance(c, list):
                c = "".join(x.get("text", "") for x in c if isinstance(x, dict))
            prompt = c; ts = o.get("timestamp")
        if o.get("type") == "assistant":
            c = o.get("message", {}).get("content")
            if isinstance(c, list):
                t = "".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text")
                if t:
                    final = t
            if o.get("isApiErrorMessage") or o.get("error"):
                err = True
    if prompt:
        sessions.append({"sid": os.path.basename(f)[:-6], "ts": ts, "h": hashlib.sha1(norm(prompt).encode()).hexdigest(),
                         "final": final, "err": err})
by_h = collections.defaultdict(list)
for s in sessions:
    by_h[s["h"]].append(s)

report = {}
for jobs in sorted(glob.glob(f"{V2}/exps/*/jobs*.jsonl")):
    exp = os.path.basename(os.path.dirname(jobs))
    rows = [json.loads(l) for l in open(jobs) if l.strip()]
    if not rows or "prompt" not in rows[0]:
        continue
    multi = 0; matched = 0; changed = 0; examples = []
    for r in rows:
        ss = sorted(by_h.get(hashlib.sha1(norm(r["prompt"]).encode()).hexdigest(), []), key=lambda s: s["ts"] or "")
        if ss:
            matched += 1
        if len(ss) > 1:
            multi += 1
            finals = [s["final"] for s in ss]
            if len({(x or "")[-300:] for x in finals}) > 1:
                changed += 1
                if len(examples) < 3:
                    examples.append({"job": r.get("id") or r.get("job_id"), "n_sessions": len(ss),
                                     "first_ts": ss[0]["ts"], "last_ts": ss[-1]["ts"],
                                     "first_tail": (finals[0] or "")[-160:], "last_tail": (finals[-1] or "")[-160:]})
    report[f"{exp}/{os.path.basename(jobs)}"] = {"jobs": len(rows), "with_transcript": matched,
                                                 "with_2plus_sessions": multi, "differing_outputs": changed,
                                                 "examples": examples}
json.dump(report, open("cli_transcripts_report.json", "w"), indent=1)
print("sessions parsed:", len(sessions))
for k, v in report.items():
    if v["with_transcript"]:
        print(k, {x: v[x] for x in ("jobs", "with_transcript", "with_2plus_sessions", "differing_outputs")})
