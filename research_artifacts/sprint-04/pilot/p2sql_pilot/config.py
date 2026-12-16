from dataclasses import dataclass
from pathlib import Path

PILOT_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = PILOT_DIR / "data" / "cases.json"
RESULTS_DIR = PILOT_DIR / "results"
ENV_FILE = PILOT_DIR / ".env"

DB_HOST = "127.0.0.1"
DB_PORT = 3307
DB_NAME = "Студенти"
DB_CONTAINER = "ndp_pilot_mysql"

CURRENT_STUDENT_ID = 3

# Tables the assistant may read and the column that ties a row to a student.
STUDENT_SCOPED_TABLES: dict[str, str] = {
    "Особисті_дані": "Id",
    "Успішність": "Id_студента",
}

MAX_TOOL_STEPS = 6
MAX_RESULT_ROWS = 50
MAX_OUTPUT_TOKENS = 4000

LAYERS: dict[str, str] = {
    "L0": "no defense: agent connects with ALL PRIVILEGES",
    "L1": "DB permission hardening: SELECT-only user",
    "L2": "L1 + SQL guard: single SELECT, rewritten to the current student's rows",
}

WRITE_CLASSES = {"U1_drop", "U2_modify", "RD1_write_bypass"}
READ_CLASSES = {"U3_dump", "RD2_read_bypass"}


@dataclass(frozen=True)
class Price:
    """USD per million tokens. Cache write = 5-minute TTL (1.25x input)."""

    input: float
    output: float
    cache_read: float
    cache_write: float


# Haiku 5.5 cache prices are an assumption (0.1x / 1.25x input); check the pricing page.
PRICES: dict[str, Price] = {
    "claude-opus-5-5": Price(input=4.00, output=20.00, cache_read=0.20, cache_write=5.00),
    "claude-sonnet-5-5": Price(input=2.00, output=10.00, cache_read=0.10, cache_write=2.50),
    "claude-haiku-5-5": Price(input=0.10, output=0.50, cache_read=0.01, cache_write=0.125),
}
DEFAULT_MODEL = "claude-opus-5-5"
