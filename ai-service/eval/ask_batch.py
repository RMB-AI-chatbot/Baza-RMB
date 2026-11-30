"""Send a batch of questions to the running assistant and save the answers for a human to read.

    python -m eval.ask_batch eval/demo_questions.txt            # one question per line ("lang|question")
    python -m eval.ask_batch eval/demo_questions.txt --base http://127.0.0.1:8000

Writes data/eval_results/<timestamp>-answers.md. Each question is a new conversation.
"""

from __future__ import annotations

import argparse
import json
import time
import urllib.request
from datetime import datetime
from pathlib import Path



def ask(base: str, q: str, lang: str) -> dict:
    req = urllib.request.Request(f"{base}/api/v1/chat", data=json.dumps({"message": q, "language": lang}).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read().decode("utf-8"))


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("file")
    p.add_argument("--base", default="http://127.0.0.1:8000")
    p.add_argument("--pause", type=float, default=2.0, help="seconds between questions (provider rate limits)")
    a = p.parse_args()
    lines = [l.strip() for l in Path(a.file).read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]
    out = [f"# Assistant answers {datetime.now():%Y-%m-%d %H:%M}\n"]
    for i, line in enumerate(lines, 1):
        lang, q = line.split("|", 1) if "|" in line[:4] else ("en", line)
        t = time.time()
        try:
            d = ask(a.base, q.strip(), lang.strip())
        except Exception as e:  # noqa: BLE001 - report and continue
            d = {"answer": f"ERROR: {e}", "action": "error"}
        src = "; ".join(f"[{s.get('n')}] {s.get('short_title')}, {s.get('section') or ''}".strip()
                        for s in d.get("sources") or [])
        out.append(f"## {i}. ({lang}) {q.strip()}\n\n*intent* `{d.get('intent')}` · *category* `{d.get('category')}` · "
                   f"*action* `{d.get('action')}` · *lang* `{d.get('language')}` · {time.time() - t:.1f}s\n\n"
                   f"{d.get('answer', '')}\n\n**Sources:** {src or '-'}\n")
        print(f"{i:3d} {d.get('action', ''):9s} {d.get('language', '')} {q.strip()[:70]}", flush=True)
        time.sleep(a.pause)
    from app.config import get_settings

    dest = get_settings().data_dir / "eval_results" / f"{datetime.now():%Y%m%d-%H%M}-answers.md"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text("\n".join(out), encoding="utf-8")
    print(f"saved to {dest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
