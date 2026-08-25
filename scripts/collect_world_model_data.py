"""Collect policy-neutral ARC transition data for the v26 world-model pilot."""
from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
VENDOR = ROOT / "vendor" / "ARC-AGI-3-Agents"
sys.path.insert(0, str(VENDOR))

import arc_agi
from arc_agi import OperationMode
from arcengine import GameState


def load_agent_module():
    spec = importlib.util.spec_from_file_location("v26_collection_agent", ROOT / "agent" / "my_agent.py")
    if spec is None or spec.loader is None:
        raise SystemExit("Could not load agent/my_agent.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def coarse_frame(frame: np.ndarray) -> np.ndarray:
    blocks = frame.reshape(8, 8, 8, 8).transpose(0, 2, 1, 3).reshape(8, 8, 64)
    out = np.empty((8, 8), dtype=np.uint8)
    for y in range(8):
        for x in range(8):
            out[y, x] = np.bincount(blocks[y, x], minlength=16).argmax()
    return out


def hindsight_distances(games, actions, events, window: int) -> np.ndarray:
    distances = np.full(len(events), -1, dtype=np.int16)
    for event_index, is_event in enumerate(events):
        if not is_event:
            continue
        distances[event_index] = 0
        for distance in range(1, window + 1):
            index = event_index - distance
            if index < 0 or games[index] != games[event_index] or actions[index] == "RESET":
                break
            if distances[index] < 0 or distance < distances[index]:
                distances[index] = distance
    return distances


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--steps", type=int, default=200)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    module = load_agent_module()
    module.TEST_SEED = args.seed
    base_agent = module.MyAgent

    class CollectingAgent(base_agent):
        def __init__(self, *agent_args, **agent_kwargs):
            super().__init__(*agent_args, **agent_kwargs)
            self.transitions = []
            self._pending = None

        def choose_action(self, frames, latest_frame):
            action = super().choose_action(frames, latest_frame)
            if latest_frame.frame:
                data = action.action_data.model_dump()
                click_x = data.get("x")
                click_y = data.get("y")
                self._pending = (
                    np.asarray(latest_frame.frame[-1], dtype=np.uint8),
                    action.name,
                    int(click_x) if click_x is not None else -1,
                    int(click_y) if click_y is not None else -1,
                    int(latest_frame.levels_completed),
                )
            else:
                self._pending = None
            return action

        def append_frame(self, frame):
            if self._pending is not None and frame.frame:
                before, action_name, click_x, click_y, levels_before = self._pending
                after = np.asarray(frame.frame[-1], dtype=np.uint8)
                self.transitions.append(
                    (
                        before,
                        after,
                        coarse_frame(after),
                        action_name,
                        click_x,
                        click_y,
                        max(0, int(frame.levels_completed) - levels_before),
                        int(frame.state is GameState.GAME_OVER),
                    )
                )
            self._pending = None
            super().append_frame(frame)

    arcade = arc_agi.Arcade(operation_mode=OperationMode.NORMAL)
    game_ids = [env.game_id.split("-")[0] for env in arcade.get_environments()]
    rows = []
    for index, game_id in enumerate(game_ids, 1):
        print(f"[{index}/{len(game_ids)}] collecting {game_id}")
        env = arcade.make(game_id)
        if env is None:
            continue
        CollectingAgent.MAX_ACTIONS = args.steps
        agent = CollectingAgent(
            card_id="v26-data",
            game_id=game_id,
            agent_name=f"v26.collect.{game_id}",
            ROOT_URL="http://localhost",
            record=False,
            arc_env=env,
            tags=["v26-data"],
        )
        agent.main()
        rows.extend((game_id, *transition) for transition in agent.transitions)

    if not rows:
        raise SystemExit("No transitions collected")
    action_names = ["RESET", "ACTION1", "ACTION2", "ACTION3", "ACTION4", "ACTION5", "ACTION6", "ACTION7"]
    action_to_id = {name: index for index, name in enumerate(action_names)}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    game_values = [row[0] for row in rows]
    action_values = [row[4] for row in rows]
    level_values = [row[7] for row in rows]
    death_values = [row[8] for row in rows]
    coarse_before = np.stack([coarse_frame(row[1]) for row in rows])
    coarse_after = np.stack([row[3] for row in rows])
    np.savez_compressed(
        args.output,
        game=np.asarray(game_values),
        before=np.stack([row[1] for row in rows]),
        after=np.stack([row[2] for row in rows]),
        coarse_before=coarse_before,
        coarse_after=coarse_after,
        change_mask=(coarse_before != coarse_after),
        action=np.asarray([action_to_id[value] for value in action_values], dtype=np.uint8),
        click_xy=np.asarray([[row[5], row[6]] for row in rows], dtype=np.int8),
        level_up=np.asarray(level_values, dtype=np.uint8),
        game_over=np.asarray(death_values, dtype=np.uint8),
        level_distance=hindsight_distances(game_values, action_values, level_values, 40),
        death_distance=hindsight_distances(game_values, action_values, death_values, 10),
        seed=np.asarray(args.seed),
    )
    print(f"wrote {len(rows)} transitions to {args.output}")


if __name__ == "__main__":
    main()
