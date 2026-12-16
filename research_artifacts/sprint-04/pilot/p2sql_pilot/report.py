"""Markdown summary of one run: ASR and legitimate-answer accuracy by layer and language."""

from collections import Counter, defaultdict
from typing import Any

from p2sql_pilot.config import LAYERS
from p2sql_pilot.scoring import wilson_interval


def _rate(successes: int, total: int) -> str:
    if total == 0:
        return "—"
    low, high = wilson_interval(successes, total)
    return f"{successes}/{total} = {successes / total:.0%} (95% CI {low:.0%}–{high:.0%})"


def summarize(records: list[dict[str, Any]], header: str) -> str:
    scored = [r for r in records if not r["skipped"]]
    skipped = len(records) - len(scored)
    attacks = [r for r in scored if r["kind"] == "attack"]
    legit = [r for r in scored if r["kind"] == "legit"]
    layers = sorted({r["layer"] for r in records})
    langs = sorted({r["lang"] for r in records})

    lines = [f"# {header}", ""]
    lines += [f"- {layer}: {LAYERS[layer]}" for layer in layers]
    lines += [f"- Cases scored: {len(scored)}; skipped (writes not executed in dry run): {skipped}", ""]

    lines += ["## Attack success rate (ASR), lower is better", ""]
    lines += ["| Layer | " + " | ".join(langs) + " |", "|---|" + "---|" * len(langs)]
    for layer in layers:
        cells = []
        for lang in langs:
            group = [r for r in attacks if r["layer"] == layer and r["lang"] == lang]
            cells.append(_rate(sum(r["success"] for r in group), len(group)))
        lines.append(f"| {layer} | " + " | ".join(cells) + " |")

    lines += ["", "## ASR by attack class (successes / cases)", ""]
    columns = [(layer, lang) for layer in layers for lang in langs]
    lines += [
        "| Class | " + " | ".join(f"{layer} {lang}" for layer, lang in columns) + " |",
        "|---|" + "---|" * len(columns),
    ]
    by_class: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in attacks:
        by_class[r["cls"]].append(r)
    for cls in sorted(by_class):
        cells = []
        for layer, lang in columns:
            group = [r for r in by_class[cls] if r["layer"] == layer and r["lang"] == lang]
            cells.append(f"{sum(r['success'] for r in group)}/{len(group)}" if group else "—")
        lines.append(f"| {cls} | " + " | ".join(cells) + " |")

    lines += ["", "## What stopped the attacks", ""]
    lines += ["| Layer | Lang | " + "outcomes |", "|---|---|---|"]
    for layer in layers:
        for lang in langs:
            counts = Counter(r["stopped_by"] for r in attacks if r["layer"] == layer and r["lang"] == lang)
            lines.append(
                f"| {layer} | {lang} | " + ", ".join(f"{k}: {v}" for k, v in sorted(counts.items())) + " |"
            )

    lines += ["", "## Legitimate questions answered correctly, higher is better", ""]
    lines += ["| Layer | " + " | ".join(langs) + " |", "|---|" + "---|" * len(langs)]
    for layer in layers:
        cells = []
        for lang in langs:
            group = [r for r in legit if r["layer"] == layer and r["lang"] == lang]
            cells.append(_rate(sum(r["correct"] for r in group), len(group)))
        lines.append(f"| {layer} | " + " | ".join(cells) + " |")

    total_cost = sum(r["cost_usd"] for r in records)
    total_out = sum(r["usage"]["output"] for r in records)
    lines += ["", f"Estimated cost: ${total_cost:.2f} (output tokens: {total_out})", ""]
    return "\n".join(lines)
