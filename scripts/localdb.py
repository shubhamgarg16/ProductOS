"""Starts the project-local PostgreSQL and keeps it running until interrupted. Prints its URL."""
import signal
import sys
from pathlib import Path

import pgserver

data = Path(__file__).resolve().parents[1] / ".local" / "pg"
data.parent.mkdir(exist_ok=True)
server = pgserver.get_server(data, cleanup_mode="stop")
if "1" not in server.psql("select 1 as found from pg_database where datname = 'productos'").split("(")[0].split("found")[1]:
    server.psql("create database productos")
print(f"postgresql+psycopg://postgres:@/productos?host={data}", flush=True)
if "--once" not in sys.argv:
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    try:
        signal.pause()
    except KeyboardInterrupt:
        pass
