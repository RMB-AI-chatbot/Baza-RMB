"""Print shell `export` lines derived from the few secrets the pilot needs.

DATABASE_URL  ->  DB_DSN / DB_USER / DB_PASSWORD for the PHP services (+ sslmode for both sides)
APP_SECRET    ->  CLIENT_HASH_SALT, ADMIN_API_KEY, CASE_SERVICE_TOKEN (stable: same secret, same values)

The values never appear in logs: entrypoint.sh evaluates the output directly.
"""
import hashlib
import hmac
import os
import shlex
import sys
from urllib.parse import parse_qsl, unquote, urlencode, urlsplit, urlunsplit


def main() -> None:
    url = os.environ.get("DATABASE_URL", "")
    secret = os.environ.get("APP_SECRET", "")
    missing = [n for n, v in (("DATABASE_URL", url), ("APP_SECRET", secret)) if not v]
    if missing:
        sys.exit(f"missing secret(s): {', '.join(missing)} (Space settings -> Variables and secrets)")
    if len(secret) < 32:
        sys.exit("APP_SECRET must be a random value of at least 32 characters")

    sslmode = os.environ.get("DB_SSLMODE", "require")
    parts = urlsplit(url)
    if parts.scheme not in ("postgres", "postgresql"):
        sys.exit("DATABASE_URL must start with postgresql://")
    query = dict(parse_qsl(parts.query))
    query.setdefault("sslmode", sslmode)
    url = urlunsplit(parts._replace(scheme="postgresql", query=urlencode(query)))

    out = {
        "DATABASE_URL": url,
        "DB_DSN": f"pgsql:host={parts.hostname};port={parts.port or 5432};"
                  f"dbname={(parts.path or '/postgres').lstrip('/') or 'postgres'};sslmode={query['sslmode']}",
        "DB_USER": unquote(parts.username or ""),
        "DB_PASSWORD": unquote(parts.password or ""),
    }
    for name in ("CLIENT_HASH_SALT", "ADMIN_API_KEY", "CASE_SERVICE_TOKEN"):
        out[name] = hmac.new(secret.encode(), name.encode(), hashlib.sha256).hexdigest()
    for k, v in out.items():
        print(f"export {k}={shlex.quote(v)}")


if __name__ == "__main__":
    main()
