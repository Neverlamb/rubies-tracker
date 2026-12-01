#!/usr/bin/env python3
"""Rubies tracker: saves the Pets Universe Rubies leaderboard every hour and posts a picture
with your placement, your rubies per hour over the last 4 h and what you made today.

Data: the site's public API (r=boards), the same data as https://petsuniverse.org/players.
"""
import html
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Stockholm")
API = "https://petsuniverse.org/api/public.php?r=boards"
BOARD = os.environ.get("RUBIES_BOARD", "Rubies")          # board id in the API
ME = os.environ.get("TRACK_USER", "imnotsadece")
WEBHOOK = os.environ.get("DISCORD_WEBHOOK_URL", "")
STATE = os.environ.get("RUBIES_STATE", "data/rubies.json")
# All my accounts (optional): RUBIES_ACCOUNTS = "name1,name2,..." (a secret: this repo is public).
# Each account's rubies and place come from its profile, so accounts far outside the top 50 work too.
ACCOUNTS = [n.strip() for n in os.environ.get("RUBIES_ACCOUNTS", "").split(",") if n.strip()]
# Track a whole clan (optional): RUBIES_CLAN = the clan's name or tag. Every member becomes an account.
CLAN = os.environ.get("RUBIES_CLAN", "").strip()
ACCTS_STATE = os.environ.get("RUBIES_ACCTS_STATE", "data/accounts.json")  # private: kept in the Actions cache
BOT_NAME = os.environ.get("BOT_NAME", "Rubies Tracker")
BOT_AVATAR = os.environ.get("BOT_AVATAR", "https://raw.githubusercontent.com/sadecebar/rubies-tracker/main/assets/avatar.png")
WINDOW_H = 4        # "last 4 hours" rate
KEEP_DAYS = 8
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
SUF = ["", "K", "M", "B", "T", "Qa", "Qi", "Sx", "Sp", "Oc", "No", "Dc"]


# ------------------------------------------------------------------ data
def fetch():
    """-> (board time as unix seconds, [(uid, name, value), ...] in rank order)."""
    req = urllib.request.Request(API, headers={"User-Agent": UA, "Referer": "https://petsuniverse.org/players",
                                               "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.load(r)
    b = next((x for x in d.get("boards") or [] if x.get("id") == BOARD), None)
    if not d.get("ok") or not b or not b.get("rows"):
        raise RuntimeError(f"board {BOARD!r} not in the API answer")
    return int(b.get("at") or time.time()), [(r.get("u"), r.get("n"), float(r.get("v") or 0)) for r in b["rows"]]


def load():
    try:
        with open(STATE, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, ValueError):
        return {"snaps": []}


def save(st):
    os.makedirs(os.path.dirname(STATE) or ".", exist_ok=True)
    cut = time.time() - KEEP_DAYS * 86400
    st["snaps"] = [s for s in st["snaps"] if s["at"] >= cut]
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(st, f, separators=(",", ":"))


def snapshot():
    """Fetch the board and store it (once per board update). Returns the state."""
    st = load()
    at, rows = fetch()
    if not st["snaps"] or st["snaps"][-1]["at"] != at:
        st["snaps"].append({"at": at, "rows": [list(r) for r in rows]})
        save(st)
        print(f"rubies snapshot {datetime.fromtimestamp(at, TZ):%H:%M} ({len(rows)} rows)")
    else:
        print("rubies board not updated since last snapshot")
    if ACCOUNTS or CLAN:
        try:
            snapshot_accounts()
        except Exception as ex:
            print("account snapshot failed:", type(ex).__name__)
    return st


def me_in(snap):
    """(rank, uid, name, value) for ME in a snapshot, or None."""
    for i, (uid, name, v) in enumerate(snap["rows"], 1):
        if (name or "").lower() == ME.lower():
            return i, uid, name, v
    return None


def value_of(snap, uid):
    return next((v for u, n, v in snap["rows"] if u == uid), None)


def closest(snaps, ts, max_off):
    """Snapshot closest to time ts (within max_off seconds), or None."""
    best = min(snaps, key=lambda s: abs(s["at"] - ts), default=None)
    return best if best and abs(best["at"] - ts) <= max_off else None


# ------------------------------------------------------------------ maths
# ------------------------------------------------------------------ all accounts
# (nothing in this part prints account names: the job logs of a public repo are public)
def _get(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers=headers or {"User-Agent": UA,
                                 "Referer": "https://petsuniverse.org/players", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def load_accts():
    try:
        with open(ACCTS_STATE, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, ValueError):
        return {"uids": {}, "snaps": []}


def save_accts(st):
    os.makedirs(os.path.dirname(ACCTS_STATE) or ".", exist_ok=True)
    cut = time.time() - KEEP_DAYS * 86400
    st["snaps"] = [x for x in st["snaps"] if x["t"] >= cut]
    with open(ACCTS_STATE, "w", encoding="utf-8") as f:
        json.dump(st, f, separators=(",", ":"))


def resolve_uids(st):
    need = [n for n in ACCOUNTS if n.lower() not in st["uids"]]
    if need:
        d = _get("https://users.roblox.com/v1/usernames/users", json.dumps({"usernames": need, "excludeBannedUsers": False}).encode(),
                 {"Content-Type": "application/json", "User-Agent": UA})["data"]
        for u in d:
            st["uids"][u["requestedUsername"].lower()] = u["id"]
    return [st["uids"].get(n.lower()) for n in ACCOUNTS]


def clan_members(st):
    """[(name, uid)] of the clan in RUBIES_CLAN. The site sometimes returns an empty member list,
    so the last good list is kept in the (private) account state and used meanwhile."""
    if not CLAN:
        return []
    try:
        q = urllib.parse.quote(CLAN)
        hits = _get("https://petsuniverse.org/api/public.php?r=clans&q=" + q).get("list") or []
        c = next((x for x in hits if x["name"].lower() == CLAN.lower()), None) or \
            next((x for x in hits if x["tag"].lower() == CLAN.lower()), None)
        if c:
            ms = _get("https://petsuniverse.org/api/public.php?r=clan&id=" + c["id"]).get("clan", {}).get("members") or []
            if ms:
                st["clan"] = {"id": c["id"], "name": c["name"], "tag": c["tag"],
                              "members": [[m["u"], m.get("n") or m.get("d") or str(m["u"])] for m in ms]}
            elif not st.get("clan"):
                print("clan found, but the site shows no member list right now")
        else:
            print("clan not found:", CLAN)
    except Exception as ex:
        print("clan lookup failed:", type(ex).__name__)
    return [(n, u) for u, n in (st.get("clan") or {}).get("members", [])]


def account_people(st):
    """Everyone to track: the RUBIES_ACCOUNTS names plus the clan's members, no duplicates."""
    people = [(n, u) for n, u in zip(ACCOUNTS, resolve_uids(st)) if u]
    seen = {u for _, u in people}
    return people + [(n, u) for n, u in clan_members(st) if u not in seen]


def snapshot_accounts():
    """Read every account's rubies + place from its profile and store one snapshot."""
    if not ACCOUNTS and not CLAN:
        return None
    st = load_accts()
    people = account_people(st)
    now = time.time()
    snap, ok = {}, 0
    for n, uid in people:
        if not uid:
            continue
        for attempt in range(3):
            try:
                p = _get(f"https://petsuniverse.org/api/public.php?r=player&id={uid}")["player"]
                v = (p.get("stats") or {}).get("TotalRubies")
                if v is not None:
                    snap[str(uid)] = [int(p.get("at") or now), float(v), (p.get("ranks") or {}).get("RubiesInfo"),
                                      p.get("name") or n]
                    ok += 1
                break
            except Exception:
                time.sleep(2 + attempt * 3)
        time.sleep(0.3)
    if ok:
        st["snaps"].append({"t": now, "a": snap})
        save_accts(st)
    print(f"account snapshot: {ok}/{len(people)} accounts")
    return st


def accounts_report():
    """Per account: rubies, place, rate over the last 4 h, today, per-day pace. Never guesses."""
    st = load_accts()
    snaps = st["snaps"]
    if not snaps:
        return None
    cur = snaps[-1]
    T = cur["t"]
    now_l = datetime.fromtimestamp(T, TZ)
    older = snaps[:-1]
    best = min(older, key=lambda x: abs(x["t"] - (T - WINDOW_H * 3600)), default=None)
    old = best if best and abs(best["t"] - (T - WINDOW_H * 3600)) <= 75 * 60 else None
    if old is None and older and T - older[0]["t"] >= 3600:
        old = older[0]
    midnight = now_l.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
    base = [x for x in snaps if x["t"] <= midnight + 15 * 60]
    start, label = (base[-1], "since 00:00") if base and midnight - base[-1]["t"] <= 75 * 60 else (None, "")
    if start is None:
        todays = [x for x in snaps if x["t"] >= midnight]
        if todays and todays[0] is not cur:
            start = todays[0]
            label = f"since {datetime.fromtimestamp(start['t'], TZ):%H:%M} (tracking started)"
    rows = []
    for uid, (at, v, place, name) in cur["a"].items():
        r = {"uid": int(uid), "name": name, "value": v, "place": place, "rate": None, "moved": None, "today": None, "pace": None}
        if old and uid in old["a"] and at > old["a"][uid][0] + 600:
            oa, ov, op, _ = old["a"][uid]
            r["rate"], r["gain"], r["hours"] = (v - ov) / ((at - oa) / 3600), v - ov, (at - oa) / 3600
            if place and op:
                r["moved"] = op - place
        if start and uid in start["a"] and at > start["a"][uid][0] + 600:
            sa, sv, _, _ = start["a"][uid]
            h = (at - sa) / 3600
            r["today"], r["pace"] = v - sv, (v - sv) / h * 24
        rows.append(r)
    rows.sort(key=lambda r: -r["value"])
    have = [r for r in rows if r["rate"] is not None]
    tot = {"value": sum(r["value"] for r in rows), "n": len(rows),
           "rate": sum(r["rate"] for r in have) if have and len(have) == len(rows) else None,
           "today": sum(r["today"] for r in rows) if all(r["today"] is not None for r in rows) else None,
           "pace": sum(r["pace"] for r in rows) if all(r["pace"] is not None for r in rows) else None,
           "hours": max((r["hours"] for r in have), default=None), "label": label}
    return {"time": now_l.strftime("%a %d %b · %H:%M"), "rows": rows, "tot": tot,
            "clan": (st.get("clan") or {}).get("name") if CLAN else None}


def short(v, signed=False):
    if v is None:
        return "?"
    sign = ("+" if v >= 0 else "-") if signed else ("-" if v < 0 else "")
    a, e = abs(v), 0
    while a >= 1000 and e < len(SUF) - 1:
        a, e = a / 1000, e + 1
    t = f"{a:.2f}" if a < 10 else f"{a:.1f}" if a < 100 else f"{a:.0f}"
    if e and "." in t:
        t = t.rstrip("0").rstrip(".")
    return f"{sign}{t}{SUF[e]}"


def dur(h):
    m = int(round(h * 60))
    if m < 60:
        return f"{m}m"
    return f"{m // 60}h" if m % 60 == 0 else f"{m // 60}h {m % 60:02d}m"


def report(st, now=None):
    """Everything the picture shows. Never guesses: missing history is reported as missing."""
    snaps = st["snaps"]
    cur = snaps[-1]
    at = cur["at"]
    now_l = datetime.fromtimestamp(at, TZ)
    me = me_in(cur)
    out = {"time": now_l.strftime("%a %d %b · %H:%M"), "me": None, "rows": cur["rows"]}
    if not me:
        return out
    rank, uid, name, v = me
    out["me"] = {"rank": rank, "uid": uid, "name": name, "value": v}
    # last 4 hours
    old = closest(snaps[:-1], at - WINDOW_H * 3600, 75 * 60)
    if old is None and snaps[:-1] and at - snaps[0]["at"] >= 3600:  # less history: use the oldest we have
        old = snaps[0]
    if old is not None:
        hrs = (at - old["at"]) / 3600
        ov = value_of(old, uid)
        orank = me_in(old)[0] if me_in(old) else None
        if ov is not None and hrs > 0:
            out["win"] = {"hours": hrs, "gain": v - ov, "rate": (v - ov) / hrs,
                          "moved": (orank - rank) if orank else None}
    # today (since 00:00 Stockholm)
    midnight = now_l.replace(hour=0, minute=0, second=0, microsecond=0)
    base = [s for s in snaps if s["at"] <= midnight.timestamp() + 15 * 60]
    start = base[-1] if base and midnight.timestamp() - base[-1]["at"] <= 75 * 60 else None
    label = "since 00:00"
    if start is None:  # tracker started today: count from the first snapshot of today
        todays = [s for s in snaps if s["at"] >= midnight.timestamp()]
        start = todays[0] if todays and todays[0] is not cur else None
        if start is not None:
            label = f"since {datetime.fromtimestamp(start['at'], TZ):%H:%M} (tracking started)"
    if start is not None and value_of(start, uid) is not None:
        hrs = (at - start["at"]) / 3600
        g = v - value_of(start, uid)
        out["today"] = {"gain": g, "hours": hrs, "rate": g / hrs if hrs > 0 else None, "label": label}
    # hourly gains, last 12 snapshots ~ hours
    pts = [(s["at"], value_of(s, uid)) for s in snaps if s["at"] >= at - 12.5 * 3600]
    pts = [p for p in pts if p[1] is not None]
    out["bars"] = [(datetime.fromtimestamp(b[0], TZ).strftime("%H"), (b[1] - a[1]) / max((b[0] - a[0]) / 3600, 1e-9))
                   for a, b in zip(pts, pts[1:]) if b[0] - a[0] >= 20 * 60]
    # neighbours, with their own 4h rate when known
    rows = cur["rows"]

    def nb(i):
        if not 0 <= i < len(rows):
            return None
        u, n, val = rows[i]
        r = None
        if "win" in out and old is not None and value_of(old, u) is not None:
            r = (val - value_of(old, u)) / out["win"]["hours"]
        return {"rank": i + 1, "uid": u, "name": n, "value": val, "rate": r}
    out["above"], out["below"] = nb(rank - 2), nb(rank)
    return out


# ------------------------------------------------------------------ picture
def headshots(uids):
    uids = [u for u in uids if u]
    if not uids:
        return {}
    try:
        url = ("https://thumbnails.roblox.com/v1/users/avatar-headshot?userIds="
               + ",".join(str(u) for u in uids) + "&size=150x150&format=Png&isCircular=false")
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=15) as r:
            return {t["targetId"]: t.get("imageUrl") for t in json.load(r)["data"]}
    except Exception as ex:
        print("headshots failed:", str(ex)[:100])
        return {}


CSS = """
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@400;600;800&display=block');
*{box-sizing:border-box;margin:0;padding:0}
body{margin:0;background:transparent;font-family:'Outfit','Noto Sans','DejaVu Sans',sans-serif;color:#f4f4f7}
.card{width:600px;border-radius:30px;padding:26px 24px 20px;position:relative;overflow:hidden;
 background:radial-gradient(120% 60% at 50% 0%,rgba(244,63,94,.32) 0%,rgba(0,0,0,0) 60%),linear-gradient(180deg,#1a1216 0%,#0d0a0c 100%);
 border:1.5px solid rgba(244,63,94,.45)}
.card:before{content:"";position:absolute;inset:0;pointer-events:none;background-image:radial-gradient(rgba(255,255,255,.55) 1px,transparent 1.5px);background-size:46px 46px;opacity:.08}
.top{display:flex;justify-content:space-between;align-items:center;position:relative}
.tag{font-size:13px;font-weight:800;letter-spacing:.18em;color:#fb7185;padding:7px 14px;border-radius:99px;background:rgba(244,63,94,.12);border:1px solid rgba(244,63,94,.45)}
.when{font-size:14px;color:#b5a1a8;font-weight:600}
.hero{display:flex;align-items:center;gap:18px;margin:22px 0 18px;position:relative}
.av{width:96px;height:96px;border-radius:50%;object-fit:cover;background:#2a2024;flex:none;
 box-shadow:0 0 0 3px rgba(244,63,94,.6),0 10px 30px rgba(0,0,0,.5)}
.who{flex:1;min-width:0}
.nm{font-size:26px;font-weight:800}
.tot{font-size:40px;font-weight:800;color:#fb7185;line-height:1.1}
.tot small{font-size:16px;color:#b5a1a8;font-weight:600;margin-left:6px}
.rk{text-align:center;flex:none}
.rk .n{font-size:46px;font-weight:800;line-height:1}
.rk .l{font-size:12px;color:#b5a1a8;letter-spacing:.12em;font-weight:700}
.rk .mv{font-size:14px;font-weight:800;margin-top:4px}
.up{color:#3ddc97}.dn{color:#f87171}.eq{color:#8a7a80}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:10px;position:relative}
.tile{background:#ffffff0b;border:1px solid #ffffff12;border-radius:18px;padding:13px 16px}
.tile.main{background:rgba(244,63,94,.12);border-color:rgba(244,63,94,.4)}
.tile .k{font-size:12px;color:#a8969c;font-weight:700;letter-spacing:.08em;text-transform:uppercase}
.tile .v{font-size:26px;font-weight:800;margin-top:3px;white-space:nowrap}
.tile.main .v{color:#fb7185}
.tile .s{font-size:12px;color:#8a7a80;margin-top:1px}
h2{font-size:13px;font-weight:800;letter-spacing:.14em;color:#c9a7b1;text-transform:uppercase;margin:18px 0 8px;position:relative}
.chart{display:flex;align-items:flex-end;gap:6px;height:90px;padding:10px 12px 0;background:#ffffff0a;border:1px solid #ffffff12;border-radius:18px;position:relative}
.col{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;height:100%}
.col i{display:block;width:100%;border-radius:6px 6px 2px 2px;background:linear-gradient(180deg,#fb7185,#be123c);min-height:3px}
.col span{font-size:10px;color:#8a7a80;margin:4px 0 6px}
.nbs{background:#ffffff0a;border:1px solid #ffffff12;border-radius:18px;padding:4px 14px;position:relative}
.nb{display:flex;align-items:center;gap:10px;padding:9px 0;border-top:1px solid #ffffff0d}.nb:first-child{border-top:0}
.nb img,.nb .ph{width:36px;height:36px;border-radius:50%;object-fit:cover;background:#2a2024;flex:none}
.nb .t{flex:1;min-width:0;font-size:15px}.nb .t b{font-weight:800}.nb .t small{display:block;font-size:12px;color:#a8969c}
.nb .r{text-align:right;font-size:14px;font-weight:700;white-space:nowrap}
.note{color:#a8969c;font-size:13px;margin-top:10px;position:relative}
.foot{display:flex;justify-content:space-between;margin-top:14px;font-size:12px;color:#7a6a70;position:relative}
"""


def build_html(r):
    e = lambda x: html.escape(str(x))
    m = r["me"]
    heads = headshots([m["uid"]] + [x["uid"] for x in (r.get("above"), r.get("below")) if x])
    pic = lambda uid, cls="": (f'<img class="{cls}" src="{e(heads[uid])}">' if heads.get(uid)
                               else f'<div class="{cls or "ph"}"></div>')
    win, today = r.get("win"), r.get("today")
    mv = ""
    if win and win.get("moved") is not None:
        d = win["moved"]
        mv = (f'<div class="mv up">▲{d} in {dur(win["hours"])}</div>' if d > 0 else
              f'<div class="mv dn">▼{-d} in {dur(win["hours"])}</div>' if d < 0 else
              f'<div class="mv eq">same place</div>')
    tiles = []
    if win:
        tiles.append(("main", f"Last {dur(win['hours'])}", short(win["gain"], True), "rubies made"))
        tiles.append(("main", "Per hour", short(win["rate"]) + "/h", f"average over {dur(win['hours'])}"))
    else:
        tiles.append(("", f"Last {WINDOW_H}h", "…", "needs a few hours of history"))
        tiles.append(("", "Per hour", "…", "needs a few hours of history"))
    if today:
        tiles.append(("", "Today", short(today["gain"], True), today["label"]))
        rt = today["rate"]
        tiles.append(("", "Per day", (short(rt * 24) + "/day") if rt is not None else "…",
                      f"today's pace · {short(rt)}/h over {dur(today['hours'])}" if rt is not None else ""))
    else:
        tiles.append(("", "Today", "…", "starts after the next check"))
        tiles.append(("", "Per day", "…", "starts after the next check"))
    grid = "".join(f'<div class="tile {c}"><div class="k">{e(k)}</div><div class="v">{e(v)}</div><div class="s">{e(s)}</div></div>'
                   for c, k, v, s in tiles)
    chart = ""
    bars = r.get("bars") or []
    if len(bars) >= 2:
        top = max(max(g for _, g in bars), 1)
        chart = ('<h2>\U0001F4CA Rubies per hour · last 12h</h2><div class="chart">' +
                 "".join(f'<div class="col"><i style="height:{max(3, int(max(g, 0) / top * 62))}px"></i><span>{h}</span></div>'
                         for h, g in bars[-12:]) + "</div>")
    nbs = []
    for lbl, x in (("⬆️ Next up", r.get("above")), ("⬇️ Behind you", r.get("below"))):
        if not x:
            continue
        gap = abs(x["value"] - m["value"])
        rate = f'{short(x["rate"])}/h' if x.get("rate") is not None else "speed: no data yet"
        catch = ""
        if win and x.get("rate") is not None:
            if lbl.startswith("⬆") and win["rate"] > x["rate"]:
                catch = f" · you pass them in ~{dur(gap / (win['rate'] - x['rate']))}"
            elif lbl.endswith("you") and x["rate"] > win["rate"]:
                catch = f" · they pass you in ~{dur(gap / (x['rate'] - win['rate']))}"
        nbs.append(f'<div class="nb">{pic(x["uid"])}<div class="t"><b>#{x["rank"]} {e(x["name"])}</b>'
                   f'<small>{e(lbl)} · {short(gap)} {"ahead" if lbl.startswith(chr(0x2B06)) else "behind"}{e(catch)}</small></div>'
                   f'<div class="r">{e(rate)}</div></div>')
    nb_html = f'<h2>\U0001F465 Around you</h2><div class="nbs">{"".join(nbs)}</div>' if nbs else ""
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body><div class="card">
<div class="top"><div class="tag">RUBIES TRACKER</div><div class="when">{e(r['time'])}</div></div>
<div class="hero">{pic(m['uid'], 'av')}<div class="who"><div class="nm">{e(m['name'])}</div>
<div class="tot">{short(m['value'])}<small>\U0001F48E rubies</small></div></div>
<div class="rk"><div class="l">PLACE</div><div class="n">#{m['rank']}</div>{mv}</div></div>
<div class="grid">{grid}</div>{chart}{nb_html}
<div class="foot"><span>Rubies leaderboard · checked every hour</span><span>Pets Universe · Rubies Tracker</span></div>
</div></body></html>"""


ACC_CSS = """
.card.wide{width:820px}
.sum{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin:20px 0 14px;position:relative}
.sum .tile.main .v{font-size:24px}
.hd,.ar{display:grid;grid-template-columns:44px 1fr 112px 104px 104px 112px;gap:12px;align-items:center;position:relative}
.hd{padding:0 14px;font-size:11px;font-weight:800;letter-spacing:.1em;color:#a8969c;text-transform:uppercase;margin-bottom:2px}
.hd div:nth-child(n+3),.ar .c{text-align:right}
.ar{padding:9px 14px;margin-top:6px;border-radius:16px;background:#ffffff0a;border:1px solid #ffffff12}
.ar.top{background:rgba(244,63,94,.12);border-color:rgba(244,63,94,.45)}
.ar .pic{width:42px;height:42px;border-radius:50%;object-fit:cover;background:#2a2024}
.ar .n{font-size:17px;font-weight:800;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ar .p{font-size:12px;color:#a8969c;margin-top:1px;font-weight:600}
.ar .c{font-size:16px;font-weight:800;white-space:nowrap}
.ar .c small{display:block;font-size:11px;color:#8a7a80;font-weight:600}
.ar .c.dim{color:#7a6a70}
.ar .c.g{color:#fb7185}
"""


def build_html_accounts(r):
    e = lambda x: html.escape(str(x))
    heads = headshots([x["uid"] for x in r["rows"]])
    t = r["tot"]
    def tile(c, k, v, sub=""):
        return f'<div class="tile {c}"><div class="k">{e(k)}</div><div class="v">{e(v)}</div><div class="s">{e(sub)}</div></div>'
    rate_sub = f"over {dur(t['hours'])}" if t.get("hours") else "needs a few hours"
    sums = (tile("main", (f"{r['clan']} · {t['n']} members" if r.get("clan") else f"All {t['n']} accounts"),
                 short(t["value"]), "rubies together") +
            tile("main", "Per hour", (short(t["rate"]) + "/h") if t["rate"] is not None else "…", rate_sub) +
            tile("", "Today", short(t["today"], True) if t["today"] is not None else "…", t["label"] or "after the next check") +
            tile("", "Per day", (short(t["pace"]) + "/day") if t["pace"] is not None else "…", "today's pace x 24"))
    lines = []
    for i, x in enumerate(r["rows"]):
        mv = ""
        if x.get("moved"):
            mv = f' <span class="{"up" if x["moved"] > 0 else "dn"}">{"▲" if x["moved"] > 0 else "▼"}{abs(x["moved"])}</span>'
        place = f"#{x['place']}" if x.get("place") else "–"
        img = f'<img class="pic" src="{e(heads[x["uid"]])}">' if heads.get(x["uid"]) else '<div class="pic"></div>'
        cell = lambda v, sub="", cls="g": (f'<div class="c {cls}">{e(v)}<small>{e(sub)}</small></div>' if v is not None
                                            else '<div class="c dim">…</div>')
        lines.append(f'<div class="ar{" top" if i == 0 else ""}">{img}<div><div class="n">{e(x["name"])}</div>'
                     f'<div class="p">place {e(place)}{mv}</div></div>'
                     f'<div class="c">{e(short(x["value"]))}<small>rubies</small></div>'
                     + cell(short(x["rate"]) + "/h" if x["rate"] is not None else None)
                     + cell(short(x["today"], True) if x["today"] is not None else None, "today", "")
                     + cell(short(x["pace"]) + "/day" if x["pace"] is not None else None) + '</div>')
    note = "" if t["rate"] is not None else '<div class="note">Rates need a few hours of history: they fill in from the next pictures.</div>'
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{CSS}{ACC_CSS}</style></head><body><div class="card wide">
<div class="top"><div class="tag">RUBIES · {'CLAN' if r.get('clan') else 'ALL ACCOUNTS'}</div><div class="when">{e(r['time'])}</div></div>
<div class="sum">{sums}</div>
<div class="hd"><div></div><div>Account</div><div>Rubies</div><div>Per hour</div><div>Today</div><div>Per day</div></div>
{''.join(lines)}{note}
<div class="foot"><span>Per hour = last {dur(t['hours']) if t.get('hours') else str(WINDOW_H) + 'h'} · checked every hour</span><span>Pets Universe · Rubies Tracker</span></div>
</div></body></html>"""


def render(page):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_context(viewport={"width": 900, "height": 1600}, device_scale_factor=2).new_page()
        try:
            pg.set_content(page, wait_until="networkidle", timeout=25000)
            try:  # never wait forever for web fonts
                pg.wait_for_function("document.fonts.status === 'loaded'", timeout=10000)
            except Exception:
                print("fonts slow - drawing with fallback fonts")
            ok = pg.evaluate("() => { const c = document.querySelector('.card');"
                             " return !!c && getComputedStyle(c).borderTopLeftRadius === '30px' }")
            return pg.locator(".card").screenshot(omit_background=True, timeout=10000) if ok else None
        finally:
            b.close()


# ------------------------------------------------------------------ discord
def post(content, png=None, color=0xF43F5E):
    if not WEBHOOK:
        print("[no DISCORD_WEBHOOK_URL - not sent]", content)
        return None
    payload = {"content": content}
    if png:
        payload = {"embeds": [{"color": color, "image": {"url": "attachment://rubies.png"}}]}
        payload.update(username=BOT_NAME, avatar_url=BOT_AVATAR)  # the bot's own name and ruby icon on every post
        bnd = "----ru" + os.urandom(8).hex()
        body = (f"--{bnd}\r\nContent-Disposition: form-data; name=\"payload_json\"\r\n"
                f"Content-Type: application/json\r\n\r\n{json.dumps(payload)}\r\n"
                f"--{bnd}\r\nContent-Disposition: form-data; name=\"files[0]\"; filename=\"rubies.png\"\r\n"
                f"Content-Type: image/png\r\n\r\n").encode() + png + f"\r\n--{bnd}--\r\n".encode()
        ctype = f"multipart/form-data; boundary={bnd}"
    else:
        payload.update(username=BOT_NAME, avatar_url=BOT_AVATAR)
        body, ctype = json.dumps(payload).encode(), "application/json"
    req = urllib.request.Request(WEBHOOK, data=body, headers={"Content-Type": ctype, "User-Agent": "pu-rubies/1.0"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                print("discord status", resp.status)
                return resp.status
        except urllib.error.HTTPError as ex:
            if attempt == 3 or not (ex.code == 429 or ex.code >= 500):
                raise
            time.sleep(3 + attempt * 3)


def send_accounts_report():
    r = accounts_report()
    if not r:
        post("💎 Rubies tracker: no account data yet.")
        return 1
    png = None
    try:
        png = render(build_html_accounts(r))
    except Exception as ex:
        print("rubies card failed:", str(ex)[:150])
    if png:
        post("", png)
    else:  # text fallback
        t = r["tot"]
        nl = chr(10)
        post(f"💎 **Rubies · all {t['n']} accounts** · {short(t['value'])}"
             + (f" · {short(t['rate'])}/h" if t["rate"] is not None else "")
             + (f" · today {short(t['today'], True)}" if t["today"] is not None else "") + nl
             + nl.join(f"#{x['place'] or '-'} {x['name']} · {short(x['value'])}"
                       + (f" · {short(x['rate'])}/h" if x["rate"] is not None else "") for x in r["rows"]))
    return 0


def send_report(st):
    if ACCOUNTS or CLAN:
        return send_accounts_report()
    r = report(st)
    if not r["me"]:
        post(f"\U0001F48E **Rubies tracker:** {ME} isn't in the top {len(r['rows'])} of the Rubies board right now.")
        return 0
    print(json.dumps({k: r.get(k) for k in ("me", "win", "today")}, default=str))
    png = None
    try:
        png = render(build_html(r))
    except Exception as ex:
        print("rubies card failed:", str(ex)[:150])
    if png:
        post("", png)
    else:  # text fallback
        m, w, t = r["me"], r.get("win"), r.get("today")
        post(f"\U0001F48E **Rubies** · #{m['rank']} · {short(m['value'])}"
             + (f"\nLast {dur(w['hours'])}: {short(w['gain'], True)} ({short(w['rate'])}/h)" if w else "")
             + (f"\nToday: {short(t['gain'], True)} {t['label']}" if t else "")
             + (f" · pace {short(t['rate'] * 24)}/day" if t and t.get("rate") is not None else ""))
    return 0


def main():
    return send_report(snapshot())


if __name__ == "__main__":
    sys.exit(main())
