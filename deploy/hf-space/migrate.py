"""Apply db/init/*.sql files not yet recorded in public.schema_migrations (same rule as scripts/migrate.sh).

Used by the pilot container at start-up and by scripts/pilot/load-knowledge.sh. The files are safe to re-run.
    python migrate.py [--sql-dir DIR] [--retry SECONDS]
"""
import argparse
import os
import sys
import time
from pathlib import Path

import psycopg


def connect(url: str, retry: int) -> psycopg.Connection:
    deadline = time.monotonic() + retry
    while True:
        try:
            return psycopg.connect(url, autocommit=True, connect_timeout=10)
        except psycopg.OperationalError as e:
            if time.monotonic() > deadline:
                sys.exit(f"database not reachable: {str(e).splitlines()[0]}")
            print("waiting for the database ...", flush=True)
            time.sleep(5)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sql-dir", default=str(Path(__file__).resolve().parent.parent / "db" / "init"))
    ap.add_argument("--retry", type=int, default=120)
    args = ap.parse_args()

    url = os.environ.get("DATABASE_URL") or sys.exit("DATABASE_URL is not set")
    with connect(url, args.retry) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS public.schema_migrations "
                     "(filename text PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now())")
        # Supabase publishes the public schema through its Data API: row-level security with no policy
        # keeps this table invisible there (the database owner, used by the services, is not affected).
        conn.execute("ALTER TABLE public.schema_migrations ENABLE ROW LEVEL SECURITY")
        done = {r[0] for r in conn.execute("SELECT filename FROM public.schema_migrations")}
        n = 0
        for f in sorted(Path(args.sql_dir).glob("*.sql")):
            if f.name in done:
                continue
            print(f"applying {f.name}", flush=True)
            with conn.transaction():
                conn.execute(f.read_text(encoding="utf-8"))
                conn.execute("INSERT INTO public.schema_migrations (filename) VALUES (%s) ON CONFLICT DO NOTHING",
                             (f.name,))
            n += 1
        print(f"database up to date ({n} change file(s) applied)", flush=True)


if __name__ == "__main__":
    main()
