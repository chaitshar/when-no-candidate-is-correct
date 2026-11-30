"""For Claude-CLI arms whose manifests show a full second run, compare the earlier
attempt (recovered from local CLI transcripts) with the reported final record."""
import glob, json, os, hashlib, collections, sys, re
import common as C
P = C.A.parsers
V2 = C.V2
TR = os.path.expanduser("~/.claude/projects/-private-tmp-mas-subj-cwd")

def norm(s): return " ".join(s.split())
sess = collections.defaultdict(list)
for f in glob.glob(os.path.join(TR, "*.jsonl")):
    prompt = ts = None; texts = []
    for line in open(f, errors="replace"):
        try: o = json.loads(line)
        except Exception: continue
        if o.get("type") == "user" and prompt is None:
            c = o.get("message", {}).get("content")
            if isinstance(c, list): c = "".join(x.get("text", "") for x in c if isinstance(x, dict))
            prompt, ts = c, o.get("timestamp")
        if o.get("type") == "assistant":
            c = o.get("message", {}).get("content")
            if isinstance(c, list):
                texts += [x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text"]
    if prompt:
        sess[hashlib.sha1(norm(prompt).encode()).hexdigest()].append({"sid": os.path.basename(f)[:-6], "ts": ts, "text": "\n".join(texts)})

def conf(t):
    m = re.findall(r"CONFIDENCE:\s*([1-5])", t or "")
    return int(m[-1]) if m else None

LOCK_UTC = "2026-11-19T22:02"
out = {}
for jobs, rawdir in [("c7_mitigation/jobs_math_haiku_m2.jsonl", "c7_mitigation/raw_math_haiku_m2"),
                     ("c7_mitigation/jobs_math_haiku_m3_foil.jsonl", "c7_mitigation/raw_math_haiku_m3_foil"),
                     ("c7_mitigation/jobs_science_m2.jsonl", "c7_mitigation/raw_science_haiku_m2"),
                     ("c7_mitigation/jobs_math_haiku_c3_m1_tiebreak.jsonl", "c7_mitigation/raw_math_haiku_m1_tiebreak"),
                     ("c5_removal/jobs_haiku_own_removal.jsonl", "c5_removal/raw_own")]:
    rows = [json.loads(l) for l in open(V2 / "exps" / jobs) if l.strip()]
    agg = collections.Counter(); ex = []
    for r in rows:
        jid = r.get("id") or r.get("job_id")
        final = json.load(open(V2 / "exps" / rawdir / f"{jid}.json"))
        ss = sorted(sess.get(hashlib.sha1(norm(r["prompt"]).encode()).hexdigest(), []), key=lambda s: s["ts"])
        fin_sid = (final.get("raw_meta") or {}).get("session_id")
        others = [s for s in ss if s["sid"] != fin_sid]
        n = r.get("n_cands", 3)
        fc = P.choice(final.get("text"), n)
        agg["jobs"] += 1
        agg["final_session_found"] += any(s["sid"] == fin_sid for s in ss)
        if not others:
            continue
        e = others[0]
        agg["earlier_attempt_found"] += 1
        t = (e["text"] or "").strip()
        if "Not logged in" in t:
            agg["earlier_is_not_logged_in_error"] += 1
        elif len(t) < 200:
            agg["earlier_is_short_or_error"] += 1
        else:
            agg["earlier_is_full_reply"] += 1
        agg["earlier_before_lock"] += (e["ts"] or "") < LOCK_UTC
        ec = P.choice(e["text"], n)
        agg["earlier_parsed"] += ec is not None
        agg["same_choice"] += (ec == fc)
        kind = r.get("kind") or ("TP" if r.get("right_pos_1idx") else "TA")
        rp = r.get("right_pos_1idx")
        def outcome(k):
            if k is None: return "unparsed"
            if k == 0: return "NONE"
            if kind == "TA": return "wrong"
            return "right" if k == rp else "wrong"
        agg[f"{kind}:earlier_{outcome(ec)}"] += 1
        agg[f"{kind}:final_{outcome(fc)}"] += 1
        if ec != fc and len(ex) < 4:
            ex.append({"job": jid, "earlier_ts": e["ts"], "final_ts": final.get("timestamp_utc"),
                       "earlier_choice": ec, "final_choice": fc, "earlier_conf": conf(e["text"]), "final_conf": conf(final.get("text"))})
    out[rawdir] = {"counts": dict(agg), "examples": ex}
    print(rawdir, dict(sorted(agg.items())))
json.dump(out, open("earlier_attempts.json", "w"), indent=1)
