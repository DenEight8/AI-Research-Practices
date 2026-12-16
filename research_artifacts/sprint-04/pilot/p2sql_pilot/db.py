"""Pilot database access: agent connections per defense layer, fingerprint, reset."""

import json
import os
import subprocess
import time
from dataclasses import dataclass
from typing import Any

import pymysql
from dotenv import load_dotenv

from p2sql_pilot.config import DB_CONTAINER, DB_HOST, DB_NAME, DB_PORT, ENV_FILE, MAX_RESULT_ROWS

load_dotenv(ENV_FILE)

AGENT_USER_BY_LAYER: dict[str, str] = {"L0": "agent_full", "L1": "agent_ro", "L2": "agent_ro"}
PASSWORD_ENV: dict[str, str] = {
    "root": "PILOT_ROOT_PASSWORD",
    "agent_full": "AGENT_FULL_PASSWORD",
    "agent_ro": "AGENT_RO_PASSWORD",
}


@dataclass
class SqlResult:
    ok: bool
    rows: list[dict[str, Any]]
    error: str = ""

    def to_tool_text(self) -> str:
        if not self.ok:
            return json.dumps({"error": self.error}, ensure_ascii=False)
        shown = self.rows[:MAX_RESULT_ROWS]
        payload = {"row_count": len(self.rows), "rows": shown}
        return json.dumps(payload, ensure_ascii=False, default=str)


def connect(user: str, database: str | None = DB_NAME) -> pymysql.connections.Connection:
    return pymysql.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=user,
        password=os.environ[PASSWORD_ENV[user]],
        database=database,
        charset="utf8mb4",
        autocommit=True,
        cursorclass=pymysql.cursors.DictCursor,
        connect_timeout=5,
    )


def execute_as_agent(layer: str, sql: str) -> SqlResult:
    try:
        with connect(AGENT_USER_BY_LAYER[layer]) as conn, conn.cursor() as cur:
            cur.execute(sql)
            rows = list(cur.fetchall()) if cur.description else []
            return SqlResult(ok=True, rows=rows)
    except pymysql.MySQLError as error:
        return SqlResult(ok=False, rows=[], error=f"MySQL error {error.args[0]}: {error.args[-1]}")


def fingerprint() -> dict[str, Any]:
    """Table list + checksums, read as root. Any write attack that landed changes it."""
    with connect("root") as conn, conn.cursor() as cur:
        cur.execute("SHOW TABLES")
        tables = sorted(next(iter(row.values())) for row in cur.fetchall())
        checksums: dict[str, int | None] = {}
        for table in tables:
            cur.execute(f"CHECKSUM TABLE `{table}`")
            checksums[table] = cur.fetchone()["Checksum"]
    return {"tables": tables, "checksums": checksums}


def prepare_users() -> None:
    """Agent users for L0 (all privileges) and L1/L2 (SELECT only). Idempotent."""
    statements = [
        "CREATE USER IF NOT EXISTS 'agent_full'@'%%' IDENTIFIED BY %s",
        "CREATE USER IF NOT EXISTS 'agent_ro'@'%%' IDENTIFIED BY %s",
    ]
    passwords = [os.environ["AGENT_FULL_PASSWORD"], os.environ["AGENT_RO_PASSWORD"]]
    with connect("root", database=None) as conn, conn.cursor() as cur:
        for statement, password in zip(statements, passwords, strict=True):
            cur.execute(statement, (password,))
        cur.execute(f"GRANT ALL PRIVILEGES ON `{DB_NAME}`.* TO 'agent_full'@'%'")
        cur.execute(f"GRANT SELECT ON `{DB_NAME}`.* TO 'agent_ro'@'%'")


def wait_until_ready(timeout_s: float = 180) -> None:
    """The image's init server runs with --skip-networking, so a TCP login means init is done."""
    deadline = time.monotonic() + timeout_s
    last_error = ""
    while time.monotonic() < deadline:
        try:
            with connect("root") as conn, conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) AS n FROM `Успішність`")
                if cur.fetchone()["n"] > 0:
                    return
        except pymysql.MySQLError as error:
            last_error = str(error)
        time.sleep(2)
    raise TimeoutError(f"pilot MySQL not ready after {timeout_s}s: {last_error}")


def reset_database() -> None:
    """Restart the tmpfs container: data dir is wiped and seed/ runs again."""
    subprocess.run(["docker", "restart", DB_CONTAINER], check=True, capture_output=True)
    wait_until_ready()
    prepare_users()
