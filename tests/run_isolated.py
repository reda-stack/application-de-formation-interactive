"""Lance pytest avec une instance PostgreSQL jetable, sans connexion au service local."""
import os
import secrets
import socket
import subprocess as sp
import sys
import tempfile
import time
from pathlib import Path
import psycopg

ROOT = Path(__file__).resolve().parents[1]
BIN = Path(os.getenv("PG_BIN", "C:/Program Files/PostgreSQL/19/bin"))


def run(tmp):
    data = tmp / "cluster"
    key = tmp / "initial"
    password = secrets.token_hex(24)
    key.write_text(password, encoding="ascii")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    sp.run([BIN/"initdb.exe","-D",data,"-U","test_owner","--no-locale","-E","UTF8",
            "-A","scram-sha-256","--pwfile",key,"--no-sync"],check=True,stdout=sp.DEVNULL)
    key.unlink()
    with (tmp/"server.log").open("wb") as f:
        server = sp.Popen([BIN/"postgres.exe","-D",data,"-h","127.0.0.1","-p",str(port),"-F"],
                          stdin=sp.DEVNULL, stdout=f,stderr=f)
    try:
        for _ in range(80):
            if server.poll() is not None:
                raise RuntimeError((tmp/"server.log").read_text(errors="replace"))
            if sp.run([BIN/"pg_isready.exe","-q","-h","127.0.0.1","-p",str(port),"-d","postgres","-U","test_owner"]).returncode == 0:
                break
            time.sleep(.2)
        cfg = dict(user="test_owner", host="127.0.0.1", port=port, password=password,autocommit=True)
        with psycopg.connect(dbname="postgres",**cfg) as conn:
            conn.execute("CREATE DATABASE formation_test")
        app_pwd = secrets.token_hex(24)
        with psycopg.connect(dbname="formation_test",**cfg) as conn:
            for filename in ["02_schema.sql","03_demo.sql","droits.sql"]:
                content = (ROOT/"data"/filename).read_text(encoding="utf-8").replace("formation_db","formation_test")
                content = content.replace("/* AUTHENTIFICATION */","PASSWORD '"+app_pwd+"'")
                conn.execute(content)
        url = f"postgresql+psycopg://formation_app:{app_pwd}@127.0.0.1:{port}/formation_test"
        return sp.call([sys.executable,"-X","utf8","-m","pytest","-q","--tb=short","-p","no:cacheprovider","--basetemp",str(tmp/"pytest"),"tests"],cwd=ROOT,
                       env=dict(os.environ,TEST_DATABASE_URL=url,DATABASE_URL=url,SECRET_KEY=secrets.token_hex(32)))
    finally:
        if server.poll() is None:
            sp.run([BIN/"pg_ctl.exe","-D",data,"-m","fast","-w","stop"],check=True)
            server.wait(timeout=15)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=ROOT/"instance") as d:
        sys.exit(run(Path(d)))

