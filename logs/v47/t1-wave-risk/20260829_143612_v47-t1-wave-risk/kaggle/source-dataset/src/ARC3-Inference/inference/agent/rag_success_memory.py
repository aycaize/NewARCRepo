"""Small, deterministic success-memory retriever for the v44 prompt experiment."""
from __future__ import annotations

import json
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Any, Sequence

from inference.agent.runtime_state import Frame, HistoryEntry


_CORPUS_PATH = Path(__file__).with_name("rag_success_memory.json")
_TOP_K = 3
_COLOR_CHARS = "WwgGcBMPRbSYOrNp"


def _components(grid: Sequence[Sequence[int]]) -> int:
    height = len(grid)
    width = len(grid[0]) if height else 0
    seen: set[tuple[int, int]] = set()
    count = 0
    for row in range(height):
        for col in range(width):
            if (row, col) in seen:
                continue
            count += 1
            color = grid[row][col]
            stack = [(row, col)]
            seen.add((row, col))
            while stack:
                current_row, current_col = stack.pop()
                for next_row, next_col in (
                    (current_row - 1, current_col),
                    (current_row + 1, current_col),
                    (current_row, current_col - 1),
                    (current_row, current_col + 1),
                ):
                    if not (0 <= next_row < height and 0 <= next_col < width):
                        continue
                    if (next_row, next_col) in seen:
                        continue
                    if grid[next_row][next_col] != color:
                        continue
                    seen.add((next_row, next_col))
                    stack.append((next_row, next_col))
    return count


def _change_bucket(changed: int) -> str:
    if changed == 0:
        return "none"
    if changed <= 4:
        return "tiny"
    if changed <= 32:
        return "small"
    if changed <= 256:
        return "medium"
    return "large"


def _delta_bucket(delta: int) -> str:
    if delta <= -4:
        return "strong_decrease"
    if delta < 0:
        return "decrease"
    if delta == 0:
        return "stable"
    if delta < 4:
        return "increase"
    return "strong_increase"


def _action_family(action: str) -> str:
    normalized = action.strip().upper()
    if normalized.startswith("MOUSE") or normalized == "ACTION6":
        return "MOUSE"
    aliases = {
        "ACTION1": "UP",
        "ACTION2": "DOWN",
        "ACTION3": "LEFT",
        "ACTION4": "RIGHT",
    }
    return aliases.get(normalized, normalized.split("(", 1)[0] or "UNKNOWN")


def _transition(before: Frame, after: Frame, action: str) -> dict[str, Any]:
    transitions: Counter[tuple[int, int]] = Counter()
    changed = 0
    for before_row, after_row in zip(before.grid, after.grid):
        for source, target in zip(before_row, after_row):
            if source != target:
                changed += 1
                transitions[(source, target)] += 1
    dominant = "none"
    if transitions:
        (source, target), _ = transitions.most_common(1)[0]
        dominant = f"{source}->{target}"
    return {
        "action_family": _action_family(action),
        "change_bucket": _change_bucket(changed),
        "changed_cells": changed,
        "component_delta": _delta_bucket(_components(after.grid) - _components(before.grid)),
        "dominant_transition": dominant,
        "board_changed": changed > 0,
    }


def _similarity(query: dict[str, Any], candidate: dict[str, Any]) -> float:
    score = 0.0
    score += 3.0 * (query["action_family"] == candidate["action_family"])
    score += 2.0 * (query["change_bucket"] == candidate["change_bucket"])
    score += 1.5 * (query["component_delta"] == candidate["component_delta"])
    score += 1.0 * (query["dominant_transition"] == candidate["dominant_transition"])
    score += 0.5 * (query["board_changed"] == candidate["board_changed"])
    if query["changed_cells"] or candidate["changed_cells"]:
        scale = max(query["changed_cells"], candidate["changed_cells"], 1)
        score += 1.0 - abs(query["changed_cells"] - candidate["changed_cells"]) / scale
    return score


@lru_cache(maxsize=1)
def _corpus() -> tuple[dict[str, Any], ...]:
    if not _CORPUS_PATH.exists():
        return ()
    payload = json.loads(_CORPUS_PATH.read_text(encoding="utf-8"))
    return tuple(item for item in payload if isinstance(item, dict))


def _effect_text(record: dict[str, Any]) -> str:
    outcome = str(record.get("immediate_outcome", "productive_change")).replace("_", " ")
    transition = str(record.get("dominant_transition", "none"))
    if "->" in transition:
        source, target = transition.split("->", 1)
        try:
            transition = f"{_COLOR_CHARS[int(source)]}->{_COLOR_CHARS[int(target)]}"
        except (ValueError, IndexError):
            transition = "a dominant color transition"
    return (
        f"{record['action_family']} was followed by a {record['change_bucket']} board change "
        f"({record['changed_cells']} cells), with component count "
        f"{str(record['component_delta']).replace('_', ' ')} and dominant color change "
        f"{transition}; immediate result: {outcome}."
    )


def success_memory_prompt_lines(
    history_entries: Sequence[HistoryEntry],
    *,
    excluded_game: str | None = None,
) -> list[str]:
    """Return three game-ID-free analogies for the latest observed transition."""
    if len(history_entries) < 2:
        return []
    before = history_entries[-2].frame
    latest = history_entries[-1]
    query = _transition(before, latest.frame, latest.action)
    candidates = [
        record
        for record in _corpus()
        if excluded_game is None or record.get("source_game") != excluded_game
    ]
    ranked = sorted(
        candidates,
        key=lambda record: (-_similarity(query, record), int(record.get("record_id", 0))),
    )[:_TOP_K]
    if not ranked:
        return []
    return [
        "Cross-game success analogies for the latest observed transition:",
        *[f"- {_effect_text(record)}" for record in ranked],
        "- These are analogies, not rules. Verify them against the current grid and discard any contradiction.",
    ]
