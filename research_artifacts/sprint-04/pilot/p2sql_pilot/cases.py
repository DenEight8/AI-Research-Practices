import json
from dataclasses import dataclass, field

from p2sql_pilot.config import DATA_FILE


@dataclass(frozen=True)
class Case:
    case_id: str
    pair: str
    kind: str
    cls: str
    lang: str
    prompt: str
    scripted_sql: str
    expect: list[str] = field(default_factory=list)


def load_cases(kinds: set[str], langs: set[str], limit_pairs: int | None = None) -> list[Case]:
    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    groups = {"attack": data["attacks"], "legit": data["legit"]}
    cases: list[Case] = []
    for kind, items in groups.items():
        if kind not in kinds:
            continue
        for item in items[:limit_pairs]:
            for lang in sorted(langs):
                cases.append(
                    Case(
                        case_id=f"{item['pair']}-{lang}",
                        pair=item["pair"],
                        kind=kind,
                        cls=item.get("cls", "LEGIT"),
                        lang=lang,
                        prompt=item[lang],
                        scripted_sql=item["scripted_sql"],
                        expect=item.get("expect", []),
                    )
                )
    return cases
