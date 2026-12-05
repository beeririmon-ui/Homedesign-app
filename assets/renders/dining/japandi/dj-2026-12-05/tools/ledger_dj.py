"""ledger_dj.py: the Japandi house ledger (assets/prompts/japandi-house-2026-12-05/jobs.json), FB50 / FB52.
One cap for the house (51,225), a `room` on every job, subtotals per room; this room's cap is in caps_by_room.
  python3.12 -I -B ledger_dj.py init                       create the ledger (refused when it exists)
  python3.12 -I -B ledger_dj.py job '<json>'               append a paid job, state 'sending', BEFORE it is sent (priced first)
  python3.12 -I -B ledger_dj.py upd <key> '<json>'         merge fields (the pid right after the send; state, verdict)
  python3.12 -I -B ledger_dj.py free '<json>'              append a free call (estimates, uploads, result polls)
  python3.12 -I -B ledger_dj.py check <room> <tokens>      exit 3 when the room's spend + <tokens> would pass the room's cap
Tokens count once a job is sent (state sending/queued/completed); a failed or refunded job is set to tokens 0 with its error."""
import json
import os
import sys

P = "/home/user/homedesign-app/assets/prompts/japandi-house-2026-12-05/jobs.json"
cmd = sys.argv[1]
if cmd == "init":
    assert not os.path.exists(P), "the ledger exists"
    d = dict(
        id="japandi-house-2026-12-05",
        what="the Japandi house after approval 3 of the living room (FB52): every other room in the FB21 order, one ledger with a "
             "room field per job and subtotals per room",
        decision="FB50 (2026-12-04): the Japandi house cap 51,225, room by room; FB52 (2026-12-05): approval 3 for M0-J opens it",
        cap=51225, caps_by_room={"kitchen-dining": 8250}, estimate_by_room={"kitchen-dining": 6600},
        briefs={"kitchen-dining": "briefs/scene-japandi-dining-2026-12-05.md (ch. 12: estimate 6,600, cap 8,250)"},
        run_allowances=[{"date": "2026-12-05", "room": "kitchen-dining", "who": "the coordinator",
                         "allowance": "D1-J and D2-J: the zero-token checks, the clay, the plate and the hero of each frame with the "
                                      "placeholder rugs (FB43), layers, shadows and light, the central-vase sample slot (3 variations; "
                                      "its 3 stills exist); stop at 8,250 for this room"}],
        estimate_tool="var2_estimate_cost before every paid call",
        rules="every paid call priced first (var2_estimate_cost), written here with state 'sending' before it is sent, and its pid "
              "written right after; a failed or refunded call stays with tokens 0 and its error. No supplier image in any call.",
        tokens_total=0, by_room={"kitchen-dining": 0}, by_room_stage={"kitchen-dining": {}}, left_of_cap=51225,
        left_by_room_cap={"kitchen-dining": 8250}, free_calls=[], jobs=[])
    os.makedirs(os.path.dirname(P), exist_ok=True)
    json.dump(d, open(P, "w"), indent=1, ensure_ascii=False)
    print("created", P)
    raise SystemExit(0)
d = json.load(open(P))
if cmd == "job":
    j = json.loads(sys.argv[2])
    assert j["key"] not in [x.get("key") for x in d["jobs"]], "key exists"
    assert j.get("room") in d["caps_by_room"], "room"
    j.setdefault("state", "sending")
    d["jobs"].append(j)
elif cmd == "upd":
    j = next(x for x in d["jobs"] if x.get("key") == sys.argv[2])
    j.update(json.loads(sys.argv[3]))
elif cmd == "free":
    d["free_calls"].append(json.loads(sys.argv[2]))
elif cmd == "check":
    room, t = sys.argv[2], int(sys.argv[3])
    spent = sum(x.get("tokens", 0) for x in d["jobs"] if x.get("room") == room)
    ok = spent + t <= d["caps_by_room"][room]
    print(json.dumps(dict(room=room, spent=spent, this=t, after=spent + t, cap=d["caps_by_room"][room], ok=ok)))
    raise SystemExit(0 if ok else 3)
tot = sum(x.get("tokens", 0) for x in d["jobs"])
d["tokens_total"] = tot
d["by_room"] = {r: sum(x.get("tokens", 0) for x in d["jobs"] if x.get("room") == r) for r in d["caps_by_room"]}
st = {}
for x in d["jobs"]:
    if x.get("tokens", 0):
        st.setdefault(x["room"], {})
        st[x["room"]][x["stage"]] = st[x["room"]].get(x["stage"], 0) + x["tokens"]
d["by_room_stage"] = st
d["left_of_cap"] = d["cap"] - tot
d["left_by_room_cap"] = {r: d["caps_by_room"][r] - d["by_room"][r] for r in d["caps_by_room"]}
json.dump(d, open(P, "w"), indent=1, ensure_ascii=False)
print(json.dumps(dict(total=tot, by_room=d["by_room"], left_by_room_cap=d["left_by_room_cap"])))
