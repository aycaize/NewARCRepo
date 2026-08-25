"""Interactive text-grid harness for long-horizon ARC-AGI-3 reasoning.

This is deliberately separate from the Kaggle submission agent. It exposes one
game as exact text plus compact transition summaries, and persists hypotheses
outside the model context so an LLM or human operator can resume a session.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, deque
from pathlib import Path
from typing import Any

import arc_agi
from arc_agi import OperationMode
from arcengine import GameAction


def normalize_frame(raw: Any) -> list[list[int]]:
    frames = getattr(raw, "frame", None)
    if frames is None or len(frames) == 0:
        return []
    plane = frames[-1]
    return plane.tolist() if hasattr(plane, "tolist") else plane


def render_grid(grid: list[list[int]]) -> str:
    return "\n".join("".join(f"{int(value):x}" for value in row) for row in grid)


def transition_summary(before: list[list[int]], after: list[list[int]]) -> dict[str, Any]:
    if not before or not after:
        return {"changed_cells": 0, "bbox": None, "changes": {}}
    changed = []
    changes = Counter()
    for y, (old_row, new_row) in enumerate(zip(before, after)):
        for x, (old, new) in enumerate(zip(old_row, new_row)):
            if old != new:
                changed.append((x, y))
                changes[f"{int(old):x}->{int(new):x}"] += 1
    bbox = None
    if changed:
        xs = [point[0] for point in changed]
        ys = [point[1] for point in changed]
        bbox = [min(xs), min(ys), max(xs), max(ys)]
    return {
        "changed_cells": len(changed),
        "bbox": bbox,
        "changes": dict(changes.most_common(12)),
    }


def action_names(raw_actions: Any) -> list[str]:
    names = []
    for raw in raw_actions or []:
        if isinstance(raw, GameAction):
            names.append(raw.name)
            continue
        try:
            wanted = int(raw)
            match = next((action for action in GameAction if action.value == wanted), None)
            names.append(match.name if match else str(raw))
        except (TypeError, ValueError):
            names.append(str(raw))
    return names


class PersistentMemory:
    def __init__(self, path: Path) -> None:
        self.path = path
        if path.exists():
            self.data = json.loads(path.read_text())
        else:
            self.data = {"facts": [], "hypotheses": [], "failed_ideas": []}

    def add(self, section: str, text: str, confidence: float | None = None) -> None:
        entry: dict[str, Any] = {"text": text}
        if confidence is not None:
            entry["confidence"] = confidence
        self.data[section].append(entry)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data, indent=2, sort_keys=True) + "\n")


class TextGridSession:
    def __init__(self, game_id: str, memory_path: Path) -> None:
        arcade = arc_agi.Arcade(operation_mode=OperationMode.NORMAL)
        self.environment = arcade.make(game_id)
        if self.environment is None:
            raise ValueError(f"Could not create game {game_id!r}")
        self.game_id = game_id
        self.memory = PersistentMemory(memory_path)
        self.raw = self.environment.observation_space
        self.grid = normalize_frame(self.raw)
        self.previous_grid: list[list[int]] = []
        self.last_action: str | None = None
        self.action_count = 0
        self.history = deque(maxlen=12)

    def observation(self, include_grid: bool = True) -> dict[str, Any]:
        result = {
            "game_id": self.game_id,
            "state": getattr(self.raw.state, "name", str(self.raw.state)),
            "levels_completed": int(self.raw.levels_completed),
            "win_levels": int(self.raw.win_levels),
            "available_actions": action_names(self.raw.available_actions),
            "action_count": self.action_count,
            "last_action": self.last_action,
            "transition": transition_summary(self.previous_grid, self.grid),
            "recent_transitions": list(self.history),
            "memory": self.memory.data,
        }
        if include_grid:
            result["grid_hex"] = render_grid(self.grid)
        return result

    def act(self, blob: dict[str, Any], include_grid: bool = True) -> dict[str, Any]:
        raw_name = str(blob.get("action", "")).upper()
        action = GameAction.from_name(raw_name)
        data = {}
        if action is GameAction.ACTION6:
            data = {"x": int(blob["x"]), "y": int(blob["y"])}
            if not (0 <= data["x"] <= 63 and 0 <= data["y"] <= 63):
                raise ValueError("ACTION6 coordinates must be in [0,63]")
        before = self.grid
        reasoning = {
            "hypothesis": str(blob.get("hypothesis", ""))[:2000],
            "intent": str(blob.get("intent", ""))[:1000],
        }
        self.raw = self.environment.step(action, data=data, reasoning=reasoning)
        self.previous_grid = before
        self.grid = normalize_frame(self.raw)
        self.last_action = action.name
        self.action_count += 1
        summary = transition_summary(before, self.grid)
        self.history.append({"action": action.name, **summary})
        return self.observation(include_grid=include_grid)


def print_json(value: Any) -> None:
    print(json.dumps(value, indent=2, sort_keys=True), flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", required=True)
    parser.add_argument("--memory", type=Path)
    parser.add_argument(
        "--jsonl", action="store_true",
        help="Read one JSON command per stdin line and emit one JSON response.",
    )
    parser.add_argument(
        "--compact", action="store_true",
        help="Omit the full grid from automatic observations; use 'observe' to request it.",
    )
    args = parser.parse_args()
    memory_path = args.memory or Path("memory/v37") / f"{args.game}.json"
    session = TextGridSession(args.game, memory_path)
    print_json(session.observation(include_grid=not args.compact))
    if not args.jsonl:
        print("Commands: JSON action, note <text>, hypothesis <confidence> <text>, memory, observe, quit", flush=True)
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            if line == "quit":
                break
            if line in ("observe", "memory"):
                print_json(session.observation(include_grid=line == "observe") if line == "observe" else session.memory.data)
                continue
            if line.startswith("note "):
                session.memory.add("facts", line[5:])
                print_json({"ok": True, "memory": session.memory.data})
                continue
            if line.startswith("hypothesis "):
                _, confidence, text = line.split(" ", 2)
                session.memory.add("hypotheses", text, float(confidence))
                print_json({"ok": True, "memory": session.memory.data})
                continue
            print_json(session.act(json.loads(line), include_grid=not args.compact))
        except Exception as error:
            print_json({"error": f"{type(error).__name__}: {error}"})


if __name__ == "__main__":
    main()
