#!/usr/bin/env python3
"""Telemetry-only, game-ID-free retrieval analysis for Duck ARC3 runs."""

from __future__ import annotations

import argparse
import json
import math
import statistics
from collections import Counter, deque
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


SUCCESS_HORIZON = 20
FAILURE_HORIZON = 5


@dataclass
class MemoryRecord:
    record_id: int
    game: str
    action_num: int
    level: int
    action_family: str
    change_bucket: str
    changed_cells: int
    component_delta: str
    dominant_transition: str
    change_location: str
    board_changed: bool
    immediate_outcome: str
    success_context: bool = False
    failure_context: bool = False

    def memory_text(self) -> str:
        effect = (
            f"{self.change_bucket} board change ({self.changed_cells} cells), "
            f"component count {self.component_delta}, dominant transition "
            f"{self.dominant_transition}"
        )
        label = self.immediate_outcome
        if self.success_context:
            label += ", observed shortly before a level-up"
        if self.failure_context:
            label += ", observed shortly before game-over"
        return f"{self.action_family} produced {effect}; result: {label}."


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--artifacts-dir",
        type=Path,
        default=Path("logs/v42/kaggle-output-v2/artifacts"),
    )
    parser.add_argument("--output-dir", type=Path, default=Path("logs/v43"))
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument(
        "--success-corpus",
        type=Path,
        help="Optionally export the compact success-only corpus used by v44.",
    )
    return parser.parse_args()


def action_family(event: dict[str, Any]) -> str:
    name = str(event.get("action_name", "UNKNOWN"))
    display = str(event.get("action_display", ""))
    if name == "ACTION6" or display.startswith("MOUSE"):
        return "MOUSE"
    directions = {
        "ACTION1": "UP",
        "ACTION2": "DOWN",
        "ACTION3": "LEFT",
        "ACTION4": "RIGHT",
    }
    return directions.get(name, name)


def components(board: list[list[int]]) -> int:
    height = len(board)
    width = len(board[0]) if height else 0
    seen: set[tuple[int, int]] = set()
    count = 0
    for row in range(height):
        for col in range(width):
            if (row, col) in seen:
                continue
            count += 1
            color = board[row][col]
            queue = [(row, col)]
            seen.add((row, col))
            while queue:
                current_row, current_col = queue.pop()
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
                    if board[next_row][next_col] != color:
                        continue
                    seen.add((next_row, next_col))
                    queue.append((next_row, next_col))
    return count


def bucket_change(changed: int) -> str:
    if changed == 0:
        return "none"
    if changed <= 4:
        return "tiny"
    if changed <= 32:
        return "small"
    if changed <= 256:
        return "medium"
    return "large"


def bucket_delta(delta: int) -> str:
    if delta <= -4:
        return "strong_decrease"
    if delta < 0:
        return "decrease"
    if delta == 0:
        return "stable"
    if delta < 4:
        return "increase"
    return "strong_increase"


def transition_features(
    before: list[list[int]], after: list[list[int]]
) -> tuple[int, str]:
    transitions: Counter[tuple[int, int]] = Counter()
    changed = 0
    for before_row, after_row in zip(before, after):
        for source, target in zip(before_row, after_row):
            if source != target:
                changed += 1
                transitions[(source, target)] += 1
    if not transitions:
        return changed, "none"
    (source, target), _ = transitions.most_common(1)[0]
    return changed, f"{source}->{target}"


def location_class(before: list[list[int]], after: list[list[int]], edge_frac: float = 0.2) -> str:
    height = len(before)
    width = len(before[0]) if height else 0
    changed_rows: list[int] = []
    changed_cols: list[int] = []
    for r, (before_row, after_row) in enumerate(zip(before, after)):
        for c, (source, target) in enumerate(zip(before_row, after_row)):
            if source != target:
                changed_rows.append(r)
                changed_cols.append(c)
    if not changed_rows:
        return "none"
    center_r = (min(changed_rows) + max(changed_rows)) / 2
    center_c = (min(changed_cols) + max(changed_cols)) / 2
    near_top_bottom = center_r < height * edge_frac or center_r > height * (1 - edge_frac)
    near_left_right = center_c < width * edge_frac or center_c > width * (1 - edge_frac)
    if near_top_bottom and near_left_right:
        return "corner"
    if near_top_bottom or near_left_right:
        return "edge"
    return "center"


def load_records(artifacts_dir: Path) -> list[MemoryRecord]:
    records: list[MemoryRecord] = []
    by_game: dict[str, list[MemoryRecord]] = {}
    next_id = 0
    for path in sorted(artifacts_dir.glob("*_events.jsonl")):
        game = path.name.removesuffix("_p0_events.jsonl")
        events = [json.loads(line) for line in path.read_text().splitlines() if line]
        previous_board = None
        previous_components = None
        game_records: list[MemoryRecord] = []
        for event in events:
            board = event.get("board")
            if board is None:
                continue
            if previous_board is None:
                previous_board = board
                previous_components = components(board)
                continue
            if event.get("type") != "action":
                continue
            current_components = components(board)
            changed, dominant = transition_features(previous_board, board)
            location = location_class(previous_board, board)
            if event.get("level_completed"):
                outcome = "level_up"
            elif event.get("game_over"):
                outcome = "game_over"
            elif not event.get("board_changed", changed > 0):
                outcome = "no_effect"
            else:
                outcome = "productive_change"
            record = MemoryRecord(
                record_id=next_id,
                game=game,
                action_num=int(event.get("action_num", 0)),
                level=int(event.get("level", 0)),
                action_family=action_family(event),
                change_bucket=bucket_change(changed),
                changed_cells=changed,
                component_delta=bucket_delta(current_components - int(previous_components)),
                dominant_transition=dominant,
                change_location=location,
                board_changed=bool(event.get("board_changed", changed > 0)),
                immediate_outcome=outcome,
            )
            records.append(record)
            game_records.append(record)
            next_id += 1
            previous_board = board
            previous_components = current_components
        by_game[game] = game_records

    for game_records in by_game.values():
        recent: deque[MemoryRecord] = deque(maxlen=SUCCESS_HORIZON)
        for record in game_records:
            recent.append(record)
            if record.immediate_outcome == "level_up":
                for candidate in recent:
                    candidate.success_context = True
        recent = deque(maxlen=FAILURE_HORIZON)
        for record in game_records:
            recent.append(record)
            if record.immediate_outcome == "game_over":
                for candidate in recent:
                    candidate.failure_context = True
    return records


def similarity(query: MemoryRecord, candidate: MemoryRecord) -> float:
    score = 0.0
    score += 3.0 * (query.action_family == candidate.action_family)
    score += 2.0 * (query.change_bucket == candidate.change_bucket)
    score += 1.5 * (query.component_delta == candidate.component_delta)
    score += 1.0 * (query.dominant_transition == candidate.dominant_transition)
    score += 1.0 * (query.change_location == candidate.change_location)
    score += 0.5 * (query.board_changed == candidate.board_changed)
    if query.changed_cells or candidate.changed_cells:
        scale = max(query.changed_cells, candidate.changed_cells, 1)
        score += 1.0 - abs(query.changed_cells - candidate.changed_cells) / scale
    return score


def quantiles(values: list[float]) -> dict[str, float]:
    ordered = sorted(values)
    if not ordered:
        return {key: 0.0 for key in ("min", "q1", "median", "q3", "max", "mean")}
    quartiles = statistics.quantiles(ordered, n=4, method="inclusive")
    return {
        "min": ordered[0],
        "q1": quartiles[0],
        "median": statistics.median(ordered),
        "q3": quartiles[2],
        "max": ordered[-1],
        "mean": statistics.mean(ordered),
    }


def analyze(records: list[MemoryRecord], top_k: int) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    retrieved_rows: list[dict[str, Any]] = []
    success_rates: list[float] = []
    failure_rates: list[float] = []
    similarities: list[float] = []
    for query in records:
        candidates = [candidate for candidate in records if candidate.game != query.game]
        ranked = sorted(
            candidates,
            key=lambda candidate: (-similarity(query, candidate), candidate.record_id),
        )[:top_k]
        if not ranked:
            continue
        scores = [similarity(query, candidate) for candidate in ranked]
        success_rate = sum(candidate.success_context for candidate in ranked) / len(ranked)
        failure_rate = sum(candidate.failure_context for candidate in ranked) / len(ranked)
        if query.success_context:
            success_rates.append(success_rate)
        if query.failure_context:
            failure_rates.append(failure_rate)
        similarities.extend(scores)
        retrieved_rows.append(
            {
                "query_id": query.record_id,
                "query_game": query.game,
                "query_success_context": query.success_context,
                "query_failure_context": query.failure_context,
                "retrieved": [
                    {
                        "record_id": candidate.record_id,
                        "source_game": candidate.game,
                        "score": score,
                        "text": candidate.memory_text(),
                        "success_context": candidate.success_context,
                        "failure_context": candidate.failure_context,
                    }
                    for candidate, score in zip(ranked, scores)
                ],
            }
        )

    success_prevalence = sum(record.success_context for record in records) / len(records)
    failure_prevalence = sum(record.failure_context for record in records) / len(records)
    success_retrieval = statistics.mean(success_rates) if success_rates else 0.0
    failure_retrieval = statistics.mean(failure_rates) if failure_rates else 0.0
    unique_source_counts = [
        len({item["source_game"] for item in row["retrieved"]})
        for row in retrieved_rows
    ]
    estimated_tokens = [
        math.ceil(sum(len(item["text"].split()) for item in row["retrieved"]) / 0.75)
        for row in retrieved_rows
    ]
    metrics = {
        "records": len(records),
        "games": len({record.game for record in records}),
        "top_k": top_k,
        "cross_game_retrieval_rate": 1.0,
        "mean_unique_source_games_at_k": statistics.mean(unique_source_counts),
        "success_context_queries": sum(record.success_context for record in records),
        "success_context_prevalence": success_prevalence,
        "success_context_retrieval_rate_at_k": success_retrieval,
        "success_context_lift": success_retrieval / success_prevalence if success_prevalence else 0.0,
        "failure_context_queries": sum(record.failure_context for record in records),
        "failure_context_prevalence": failure_prevalence,
        "failure_context_retrieval_rate_at_k": failure_retrieval,
        "failure_context_lift": failure_retrieval / failure_prevalence if failure_prevalence else 0.0,
        "similarity_distribution": quantiles(similarities),
        "estimated_retrieval_tokens_distribution": quantiles(estimated_tokens),
    }
    return metrics, retrieved_rows


def write_report(output_dir: Path, metrics: dict[str, Any]) -> None:
    lines = [
        "# v43 — Telemetry-only episodic RAG retrieval",
        "",
        "Policy was not changed. Every query retrieves only from other games, and game ID is not a similarity feature.",
        "",
        f"- Records: {metrics['records']}",
        f"- Games: {metrics['games']}",
        f"- top-k: {metrics['top_k']}",
        f"- Cross-game retrieval: {metrics['cross_game_retrieval_rate']:.1%}",
        f"- Mean distinct source games@k: {metrics['mean_unique_source_games_at_k']:.3f}",
        "",
        "## Outcome enrichment",
        "",
        f"- Success-context prevalence: {metrics['success_context_prevalence']:.3%}",
        f"- Success-context retrieval@k: {metrics['success_context_retrieval_rate_at_k']:.3%}",
        f"- Success lift: {metrics['success_context_lift']:.3f}x",
        f"- Failure-context prevalence: {metrics['failure_context_prevalence']:.3%}",
        f"- Failure-context retrieval@k: {metrics['failure_context_retrieval_rate_at_k']:.3%}",
        f"- Failure lift: {metrics['failure_context_lift']:.3f}x",
        "",
        "## Prompt budget estimate",
        "",
        f"- Median retrieval tokens: {metrics['estimated_retrieval_tokens_distribution']['median']:.1f}",
        f"- Q1–Q3: {metrics['estimated_retrieval_tokens_distribution']['q1']:.1f}–{metrics['estimated_retrieval_tokens_distribution']['q3']:.1f}",
        f"- Min–max: {metrics['estimated_retrieval_tokens_distribution']['min']:.1f}–{metrics['estimated_retrieval_tokens_distribution']['max']:.1f}",
    ]
    (output_dir / "report.md").write_text("\n".join(lines) + "\n")


def main() -> None:
    args = parse_args()
    if args.top_k < 1:
        raise ValueError("--top-k must be positive")
    records = load_records(args.artifacts_dir)
    if not records:
        raise RuntimeError(f"No action records found under {args.artifacts_dir}")
    metrics, retrievals = analyze(records, args.top_k)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "memory_records.jsonl").write_text(
        "".join(json.dumps(asdict(record), sort_keys=True) + "\n" for record in records)
    )
    (args.output_dir / "retrievals.jsonl").write_text(
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in retrievals)
    )
    (args.output_dir / "metrics.json").write_text(
        json.dumps(metrics, indent=2, sort_keys=True) + "\n"
    )
    write_report(args.output_dir, metrics)
    if args.success_corpus is not None:
        success_records = [
            {
                "record_id": record.record_id,
                "source_game": record.game,
                "action_family": record.action_family,
                "change_bucket": record.change_bucket,
                "changed_cells": record.changed_cells,
                "component_delta": record.component_delta,
                "dominant_transition": record.dominant_transition,
                "change_location": record.change_location,
                "board_changed": record.board_changed,
                "immediate_outcome": record.immediate_outcome,
            }
            for record in records
            if record.success_context and not record.failure_context
        ]
        args.success_corpus.parent.mkdir(parents=True, exist_ok=True)
        args.success_corpus.write_text(
            json.dumps(success_records, separators=(",", ":")) + "\n",
            encoding="utf-8",
        )
    print(json.dumps(metrics, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
