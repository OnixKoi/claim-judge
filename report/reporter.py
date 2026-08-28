#!/usr/bin/env python3
"""forge3d-style LIVE report server for the x402 $0->$1000 run.

Serves a self-refreshing dark HTML page. Merges:
  - report/status.json  (authoritative orchestrator state: phases, earned, lane cards)
  - delegation live transcripts (per-lane latest activity + liveness)

Honesty rule baked in: a lane card's status pill is authoritative from status.json.
The transcript only fills the "latest activity" line and a bytes/mtime signal.
Nothing is ever marked DONE/verified by this script - only by the operator.
"""
import json, os, re, glob, time, html
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE = "/run/media/roshixoni/Last Drive/Hermes Vault/workspace/x402-money-run"
STATUS = os.path.join(BASE, "report", "status.json")
PORT = 8020

OK = "\U0001f7e2"; RUN = "\U0001f7e1"; QUE = "\u26aa"; FAIL = "\U0001f534"; WARN = "\U0001f7e0"
PILL = {"done": OK, "complete": OK, "verified": OK,
        "running": RUN, "active": RUN, "researching": RUN, "building": RUN, "in_progress": RUN,
        "pending": QUE, "queued": QUE, "idle": QUE,
        "failed": FAIL, "blocked": FAIL, "failing": FAIL}

def lane_latest(logname, deleg_dir):
    """Pull the last few real activity lines from a lane transcript."""
    path = os.path.join(deleg_dir, logname) if logname else None
    if not path or not os.path.exists(path):
        return "no signal yet", 0, 0
    try:
        with open(path, "r", errors="replace") as f:
            raw = f.read()
    except Exception:
        return "unreadable", 0, 0
    mtime = os.path.getmtime(path)
    size = len(raw)
    lines = [l for l in raw.splitlines()
             if re.match(r"^\d{2}:\d{2}:\d{2}\s+\w+\s+\|", l)]
    tail = []
    for l in lines[-4:]:
        m = re.match(r"^(\d{2}:\d{2}:\d{2})\s+(\w+)\s+\|\s?(.*)$", l)
        if m:
            tail.append(f"{m.group(1)} {m.group(2)} · {html.escape(m.group(3))[:110]}")
    return ("<br>".join(tail) if tail else "working..."), size, mtime

def load_status():
    with open(STATUS) as f:
        return json.load(f)

def render():
    st = load_status()
    run = st["run"]; phase = st["phase"]; earned = float(st.get("earned_usdc", 0))
    target = float(run["target"])
    pct = min(100, int(earned / target * 100))
    deleg = st.get("delegation_dir", "")

    # phases bar
    ph_rows = "".join(
        f'<div class="phase pill-{p["status"]}"><span class="dot"></span>{p["id"]} · {p["label"]}</div>'
        for p in st["phases"])

    # lanes
    cards = ""
    for ln in st["lanes"]:
        latest, size, mtime = lane_latest(ln.get("log"), deleg)
        fresh = mtime and (time.time() - mtime) < 180
        pill = PILL.get(ln["status"], QUE)
        extra = ""
        if ln["status"] == "running":
            extra = f'<span class="mini live">live · {size//1024}KB {("· updated " + str(int(time.time()-mtime)) + "s ago") if fresh else ""}</span>'
        if ln["status"] == "failed":
            extra = '<span class="mini fail">blocked</span>'
        cards += f"""
<div class="card">
  <div class="chead"><span class="cid">lane {ln['id']}</span><span class="cname">{html.escape(ln['name'])}</span><span class="pill s-{ln['status']}">{pill} {html.escape(ln['status'])}</span>{extra}</div>
  <div class="cbody"><b>role:</b> {html.escape(ln['role'])}<br><b>latest:</b><div class="sig">{latest}</div></div>
</div>"""

    # event log
    logrows = "".join(f'<div class="logrow"><span class="t">{html.escape(e["t"])}</span> {html.escape(e["msg"])}</div>'
                      for e in st.get("log", [])[::-1])

    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(run["title"])} · LIVE</title>
<meta http-equiv="refresh" content="5">
<style>
:root{{--ok:#22c55e;--run:#3b82f6;--warn:#f59e0b;--fail:#ef4444;--bg:#0b1020;--card:#141a2e;--card2:#0a0f1f;--bor:#24304d;--tx:#dbe4ff;--dim:#8ea0c8;--head:#e8efff}}
*{{box-sizing:border-box}}body{{background:var(--bg);color:var(--tx);font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;margin:0;padding:22px}}
h1{{font-size:22px;margin:0;color:var(--head)}}.sub{{color:var(--dim);font-size:13px;margin:2px 0 16px}}
.badges{{display:flex;gap:10px;flex-wrap:wrap;margin:10px 0 20px}}.badge{{background:var(--card);border:1px solid var(--bor);border-radius:20px;padding:6px 13px;font-size:13px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(360px,1fr));gap:14px}}
.card{{background:var(--card);border:1px solid var(--bor);border-radius:12px;padding:14px;margin:0}}
.chead{{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:8px}}
.cid{{background:#1f2937;color:#9ca3af;padding:2px 9px;border-radius:10px;font-size:11.5px;text-transform:uppercase}}
.cname{{font-weight:600;color:var(--head);font-size:14.5px}}
.cbody{{font-size:13px;color:var(--dim)}}.sig{{background:#0a0f1f;border:1px solid #1e2a47;border-radius:8px;padding:7px 9px;margin-top:6px;font-family:ui-monospace,Menlo,Consolas,monospace;font-size:11.5px;color:#a9c9ff;line-height:1.5}}
.pill{{padding:3px 11px;border-radius:12px;font-size:11.5px;font-weight:600;background:#1f2937;color:#9ca3af}}
.s-running,.s-researching,.s-building,.s-active,.s-in_progress{{background:#0d2233;color:#7ab3ff}}
.s-done,.s-complete,.s-verified{{background:#0d3320;color:#6ee7a8}}
.s-pending,.s-queued{{background:#1f2937;color:#9ca3af}}
.s-failed,.s-blocked{{background:#3a0d0d;color:#f59e9e}}
.mini{{font-size:10.5px;padding:2px 8px;border-radius:10px;background:#1f2937;color:#9ca3af}}
.mini.live{{background:#0d3320;color:#6ee7a8}}.mini.fail{{background:#3a0d0d;color:#f59e9e}}
.bar{{background:#0a0f1f;border:1px solid #1e2a47;border-radius:20px;height:20px;overflow:hidden;margin:6px 0 2px}}
.bar>i{{display:block;height:100%;background:linear-gradient(90deg,#22c55e,#3b82f6);width:{pct}%}}
.money{{font-size:34px;font-weight:700;color:var(--head)}}.money span{{color:var(--run);font-size:22px}}
.phases{{display:flex;gap:8px;flex-wrap:wrap;margin:14px 0 22px}}
.phase{{background:var(--card);border:1px solid var(--bor);border-radius:10px;padding:7px 12px;font-size:12.5px;display:flex;align-items:center;gap:7px}}
.dot{{width:9px;height:9px;border-radius:50%;background:#9ca3af;display:inline-block}}
.pill-in_progress .dot{{background:var(--run)}}.pill-done .dot{{background:var(--ok)}}
h2{{font-size:16px;margin:26px 0 10px;color:var(--head);border-bottom:1px solid var(--bor);padding-bottom:6px}}
.logrow{{font-size:13px;color:var(--dim);padding:3px 0;border-bottom:1px dashed #1c2942}}.logrow .t{{color:#7ab3ff;font-family:ui-monospace,monospace;font-size:11.5px;margin-right:8px}}
.foot{{margin-top:34px;padding-top:12px;border-top:1px solid var(--bor);color:var(--dim);font-size:12px}}
</style></head><body>
<h1>{html.escape(run["title"])}</h1>
<div class="sub">Operator: {html.escape(run["operator"])} · {html.escape(run["motto"])} · target {target:.0f} USDC</div>
<div class="badges">
  <span class="badge">⏱ week clock · day {(time.time()-time.mktime(time.strptime(run["week_start"],"%Y-%m-%d")))/86400:.1f} / {run["week_days"]}</span>
  <span class="badge">🐧 8 cores / 31GB</span>
  <span class="badge">⚡ phase: {html.escape(phase)}</span>
  <span class="badge"><?= {pct}% of target</span>
</div>
<div class="money">${earned:,.4f}<span>&nbsp;/ ${target:,.0f}</span></div>
<div class="bar"><i></i></div>
<div class="sub">{pct}% of ${target:,.0f} reached · {"earned" if earned>0 else "no revenue yet — building the rail + resource"}</div>

<div class="phases">{ph_rows}</div>

<h2>Agent lanes</h2>
<div class="grid">{cards}</div>

<h2>Event log</h2>
{logrows}

<div class="foot">forge3d-style live report · auto-refresh 5s · status pill is authoritative (operator-controlled); the transcript only fills "latest". "verified" is only ever set by the operator after real evidence. · served via tailscale-over-HTTPS</div>
</body></html>"""

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path.startswith("/status.json"):
            body = json.dumps(load_status()).encode()
            self.send_response(200); self.send_header("Content-Type","application/json")
            self.send_header("Cache-Control","no-store")
            self.send_header("Content-Length", str(len(body))); self.end_headers()
            self.wfile.write(body); return
        body = render().encode()
        self.send_response(200); self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Length", str(len(body))); self.end_headers()
        self.wfile.write(body)

if __name__ == "__main__":
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), H)
    print(f"report server up on http://127.0.0.1:{PORT}", flush=True)
    srv.serve_forever()
