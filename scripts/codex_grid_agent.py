"""Drive the v37 text-grid harness with a persistent Codex CLI session."""
from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from text_grid_harness import TextGridSession


ACTION_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "action": {
            "type": "string",
            "enum": ["RESET", "ACTION1", "ACTION2", "ACTION3", "ACTION4", "ACTION5", "ACTION6", "ACTION7"],
        },
        "x": {"type": ["integer", "null"], "minimum": 0, "maximum": 63},
        "y": {"type": ["integer", "null"], "minimum": 0, "maximum": 63},
        "hypothesis": {"type": "string"},
        "intent": {"type": "string"},
        "memory_fact": {"type": ["string", "null"]},
    },
    "required": ["action", "x", "y", "hypothesis", "intent", "memory_fact"],
}

SYSTEM_PROMPT = """You are controlling one ARC-AGI-3 interactive environment.
There are no instructions: infer controls, goal, objects, and rules from exact 64x64 text grids and action feedback.
Each hex character is one palette value (0-f); row and column indices are zero-based.
Minimize actions: deliberate before acting, compare transitions, retain falsified hypotheses, and exploit confirmed rules.
Return exactly one action object matching the supplied JSON schema. ACTION6 requires x and y.
Use memory_fact only for a concise observation that should survive context loss. Never edit files or run tools.
"""


def model_prompt(observation: dict[str, Any], first_turn: bool) -> str:
    prefix = SYSTEM_PROMPT if first_turn else "Continue the same game. Choose the next efficient action."
    return f"{prefix}\nOBSERVATION:\n{json.dumps(observation, separators=(',', ':'))}"


def run_codex(
    prompt: str,
    schema_path: Path,
    output_path: Path,
    model: str | None,
    session_id: str | None,
) -> tuple[dict[str, Any], str]:
    if session_id:
        command = ["codex", "exec", "resume", session_id]
    else:
        command = ["codex", "exec", "--sandbox", "read-only"]
    if model:
        command.extend(["--model", model])
    command.extend(["--output-schema", str(schema_path), "--output-last-message", str(output_path), "--json", "-"])
    completed = subprocess.run(command, input=prompt, capture_output=True, text=True)
    if completed.returncode:
        detail = completed.stderr.strip() or completed.stdout.strip()
        raise RuntimeError(f"Codex CLI failed with exit {completed.returncode}: {detail}")
    found_session = session_id
    for line in completed.stdout.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if event.get("type") == "thread.started":
            found_session = event.get("thread_id")
    if not found_session:
        raise RuntimeError("Codex output did not contain a session id")
    return json.loads(output_path.read_text()), found_session


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", required=True)
    parser.add_argument("--max-actions", type=int, default=20)
    parser.add_argument("--model")
    parser.add_argument("--memory", type=Path)
    parser.add_argument("--transcript", type=Path)
    parser.add_argument("--quiet", action="store_true", help="Print one compact status line per turn.")
    args = parser.parse_args()

    memory_path = args.memory or Path("memory/v38") / f"{args.game}.json"
    transcript_path = args.transcript or Path("logs/v38") / f"{args.game}.jsonl"
    transcript_path.parent.mkdir(parents=True, exist_ok=True)
    session = TextGridSession(args.game, memory_path)
    codex_session: str | None = None

    with tempfile.TemporaryDirectory(prefix="arc-v38-") as temp_dir:
        temp = Path(temp_dir)
        schema_path = temp / "action.schema.json"
        output_path = temp / "action.json"
        schema_path.write_text(json.dumps(ACTION_SCHEMA))
        for turn in range(args.max_actions):
            observation = session.observation(include_grid=True)
            decision, codex_session = run_codex(
                model_prompt(observation, first_turn=turn == 0),
                schema_path,
                output_path,
                args.model,
                codex_session,
            )
            fact = str(decision.pop("memory_fact", "") or "").strip()
            decision = {key: value for key, value in decision.items() if value is not None}
            if fact:
                session.memory.add("facts", fact)
            result = session.act(decision, include_grid=False)
            record = {
                "turn": turn + 1,
                "codex_session": codex_session,
                "model": args.model or "codex-cli-default",
                "decision": decision,
                "result": result,
            }
            with transcript_path.open("a") as stream:
                stream.write(json.dumps(record, sort_keys=True) + "\n")
            if args.quiet:
                print(json.dumps({
                    "turn": record["turn"],
                    "action": decision["action"],
                    "levels_completed": result["levels_completed"],
                    "state": result["state"],
                    "changed_cells": result["transition"]["changed_cells"],
                }, sort_keys=True), flush=True)
            else:
                print(json.dumps(record, indent=2, sort_keys=True), flush=True)
            if result["state"] in {"GAME_OVER", "WIN"}:
                break


if __name__ == "__main__":
    main()
