"""End-to-end check of a pilot deployment (local container or the Hugging Face Space).

    python scripts/pilot/check_pilot.py https://USER-SPACE.hf.space
    python scripts/pilot/check_pilot.py http://localhost:7860 --origin-ok https://www.rmb.gov.rw

Checks what visitors can reach (and what they must not), chat answers in the three languages with sources,
streaming, CORS for the RMB website, security headers and the staff portal sign-in page. Creates no case and
no staff account; it sends a few chat questions (they are stored like any visitor's conversation).
Exit code 0 = everything passed.
"""
import argparse
import json
import sys
import time

import httpx

sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # answers may contain characters the Windows console lacks
RESULTS: list[tuple[bool, str, str]] = []


def check(ok: bool, name: str, detail: str = "") -> bool:
    RESULTS.append((bool(ok), name, detail))
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"  ({detail})" if detail else ""), flush=True)
    return bool(ok)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("base")
    ap.add_argument("--origin-ok", default="https://www.rmb.gov.rw")
    ap.add_argument("--origin-bad", default="https://evil.example")
    ap.add_argument("--wake-timeout", type=int, default=300, help="seconds to wait for a sleeping Space")
    args = ap.parse_args()
    base = args.base.rstrip("/")
    c = httpx.Client(base_url=base, timeout=120, follow_redirects=False)

    print(f"Checking {base}")
    # --- wake up / health ----------------------------------------------------------------------------
    deadline = time.monotonic() + args.wake_timeout
    while True:
        try:
            r = c.get("/api/v1/health")
            if r.status_code == 200:
                break
        except httpx.HTTPError:
            pass
        if time.monotonic() > deadline:
            check(False, "health", "no 200 within the wake-up time")
            return finish()
        time.sleep(5)
    check(r.json().get("status") == "ok", "health endpoint", r.text[:80])

    # --- public pages and widget ---------------------------------------------------------------------
    r = c.get("/widget/baza-widget.js")
    check(r.status_code == 200 and "javascript" in r.headers.get("content-type", ""), "widget script served",
          r.headers.get("content-type", ""))
    check(r.headers.get("access-control-allow-origin") == "*", "widget script loadable from any website")
    r = c.get("/demo/")
    check(r.status_code == 200 and "Pilot demo" in r.text and "baza-widget.js" in r.text, "demo page")
    r = c.get("/api/v1/widget-config")
    check(r.status_code == 200 and isinstance(r.json(), dict), "widget configuration")

    # --- must NOT be public ----------------------------------------------------------------------------
    for path in ("/api/v1/admin/documents", "/api/v1/admin/settings", "/docs", "/openapi.json", "/api/v1/docs",
                 "/api/v1/openapi.json", "/test.html"):
        r = c.get(path)
        blocked = r.status_code in (401, 403, 404) or (r.status_code in (302, 303) and "/login" in r.headers.get("location", ""))
        check(blocked, f"not public: {path}", str(r.status_code))
    r = c.get("/api/v1/admin/documents", headers={"X-Admin-Key": "guess"})
    check(r.status_code == 404, "staff API unreachable even with a key header", str(r.status_code))
    r = c.get("/api/documents")
    check(r.status_code in (401, 403) or r.headers.get("location", "").endswith("/login"),
          "portal API needs sign-in", str(r.status_code))
    r = c.get("/portal/me")
    check(r.status_code in (401, 403) or r.headers.get("location", "").endswith("/login"),
          "portal account data needs sign-in", str(r.status_code))
    try:
        port = httpx.URL(base).port or (443 if base.startswith("https") else 80)
        host = httpx.URL(base).host
        if host in ("localhost", "127.0.0.1"):
            reachable = True
            try:
                httpx.get(f"http://{host}:8081/health", timeout=3)
            except httpx.HTTPError:
                reachable = False
            check(not reachable, "case service not reachable from outside", "port 8081")
    except Exception as e:  # noqa: BLE001
        check(False, "case service port check", str(e))

    # --- staff portal sign-in page ---------------------------------------------------------------------
    r = c.get("/")
    check(r.status_code in (302, 303) and "/login" in r.headers.get("location", ""), "dashboard redirects to sign-in",
          f"{r.status_code} {r.headers.get('location', '')}")
    r = c.get("/login")
    check(r.status_code == 200 and "csrf" in r.text.lower(), "sign-in page with CSRF protection", str(r.status_code))
    csp = r.headers.get("content-security-policy", "")
    check("default-src" in csp or "script-src" in csp, "sign-in page sends a Content-Security-Policy")
    cookie = r.headers.get("set-cookie", "")
    check("httponly" in cookie.lower() and "secure" in cookie.lower(), "session cookie is HttpOnly and Secure",
          cookie.split(";")[0].split("=")[0] if cookie else "no cookie")
    r = c.get("/assets/app.js")
    check(r.status_code == 200, "portal assets", str(r.status_code))
    r = c.post("/login", data={"email": "nobody@example.com", "password": "wrong-password-123", "csrf": "x"})
    check(r.status_code == 200 and "dashboard" not in r.headers.get("location", ""), "bad sign-in is refused",
          str(r.status_code))

    # --- headers -------------------------------------------------------------------------------------------
    r = c.get("/api/v1/health")
    h = {k.lower(): v for k, v in r.headers.items()}
    check(h.get("x-content-type-options") == "nosniff", "nosniff header")
    check("strict-transport-security" in h, "HSTS header")
    check("server" not in h or not any(ch.isdigit() for ch in h["server"]), "server version hidden",
          h.get("server", "none"))

    # --- CORS for the RMB website --------------------------------------------------------------------------
    pre = {"Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"}
    r = c.options("/api/v1/chat", headers={"Origin": args.origin_ok, **pre})
    check(r.headers.get("access-control-allow-origin") == args.origin_ok, f"CORS allows {args.origin_ok}",
          str(r.status_code))
    for origin in ("https://rmbnew.prod.risa.rw", "https://rmb.gov.rw"):
        r = c.options("/api/v1/chat", headers={"Origin": origin, **pre})
        check(r.headers.get("access-control-allow-origin") == origin, f"CORS allows {origin}")
    r = c.options("/api/v1/chat", headers={"Origin": args.origin_bad, **pre})
    check(r.headers.get("access-control-allow-origin") not in (args.origin_bad, "*"), "CORS refuses other websites")

    # --- chat in three languages ----------------------------------------------------------------------------
    questions = [
        ("en", "What types of mining licences exist in Rwanda?", "licen"),
        ("fr", "Quel est le taux de la taxe sur l'or ?", "0,5"),
        ("rw", "Ni gute nasaba uruhushya rw'ubucukuzi?", "uruhushya"),
    ]
    session = None
    for lang, q, expect in questions:
        t = time.monotonic()
        r = c.post("/api/v1/chat", json={"message": q, "session_id": session} if session else {"message": q},
                   headers={"Origin": args.origin_ok})
        dt = time.monotonic() - t
        if not check(r.status_code == 200, f"chat ({lang}) answered", f"{r.status_code} in {dt:.1f}s"):
            print("     ", r.text[:300])
            continue
        d = r.json()
        session = d.get("session_id") or session
        ans = d.get("answer", "")
        check(d.get("language") == lang, f"chat ({lang}) replies in {lang}", d.get("language", ""))
        check(bool(d.get("sources")), f"chat ({lang}) cites sources", f"{len(d.get('sources', []))} source(s)")
        check(expect.lower() in ans.lower(), f"chat ({lang}) answer content", ans[:90].replace("\n", " "))

    # follow-up question uses the conversation
    r = c.post("/api/v1/chat", json={"message": "And how long is it valid?", "session_id": session})
    check(r.status_code == 200 and r.json().get("session_id") == session, "follow-up keeps the conversation")
    r = c.post("/api/v1/chat", json={"message": "thank you"})
    check(r.status_code == 200 and "welcome" in r.json().get("answer", "").lower(), "small talk (thank you)")

    # streaming (Server-Sent Events, as the widget uses it)
    events = []
    with c.stream("POST", "/api/v1/chat", json={"message": "What is the royalty tax on gold?", "stream": True}) as s:
        ok_type = "text/event-stream" in s.headers.get("content-type", "")
        for line in s.iter_lines():
            if line.startswith("event:"):
                events.append(line.split(":", 1)[1].strip())
    check(ok_type and "final" in events and events.count("delta") > 1, "streamed answer (SSE)",
          f"{events.count('delta')} delta events, final={'final' in events}")

    # validation
    r = c.post("/api/v1/chat", json={"message": ""})
    check(r.status_code == 422, "empty message rejected", str(r.status_code))
    r = c.post("/api/v1/chat", content=b"x" * 70000, headers={"content-type": "application/json"})
    check(r.status_code in (413, 422), "oversized request rejected", str(r.status_code))
    finish()


def finish() -> None:
    failed = [r for r in RESULTS if not r[0]]
    print(f"\n{len(RESULTS) - len(failed)}/{len(RESULTS)} checks passed")
    for _, name, detail in failed:
        print(f"  FAILED: {name} {detail}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    try:
        main()
    except httpx.HTTPError as e:
        check(False, "connection", str(e))
        finish()
    except json.JSONDecodeError as e:
        check(False, "invalid JSON from the server", str(e))
        finish()
