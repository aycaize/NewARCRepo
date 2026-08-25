# ARC-AGI-3 v3 — reward tracking + explore/exploit baseline
from __future__ import annotations

import hashlib
import random
import time
from collections import defaultdict
from typing import Any

from arcengine import FrameData, GameAction, GameState
from agents.agent import Agent

TEST_SEED: int | None = None

CLICK_GRID_DIVISIONS = 8
STUCK_WINDOW = 4
EXPLOIT_PROB = 0.3
LEVEL_UP_REWARD = 1.0
DEATH_PENALTY = -0.5
DEATH_PENALTY_WINDOW = 5
CREDIT_DECAY = 0.85
MAX_TRACE_LEN = 200

RESET_NOVELTY_STEPS = 5

SIMPLE_TYPES = ["ACTION1", "ACTION2", "ACTION3", "ACTION4", "ACTION5", "ACTION7"]
ALL_TYPES = SIMPLE_TYPES + ["ACTION6"]

_SIMPLE_ACTION_BY_NAME = {
    "ACTION1": GameAction.ACTION1,
    "ACTION2": GameAction.ACTION2,
    "ACTION3": GameAction.ACTION3,
    "ACTION4": GameAction.ACTION4,
    "ACTION5": GameAction.ACTION5,
    "ACTION7": GameAction.ACTION7,
}

def _fingerprint(latest_frame: FrameData) -> str:
    return str(latest_frame.frame)

def _immutable_pixel_value(value: Any) -> Any:
    if isinstance(value, list):
        return tuple(_immutable_pixel_value(item) for item in value)
    return value

def _coarse_fingerprint(latest_frame: FrameData) -> tuple[tuple[Any, ...], ...]:
    frame = latest_frame.frame[-1]
    coarse_rows = []

    for block_y in range(8):
        coarse_row = []
        for block_x in range(8):
            counts = defaultdict(int)
            first_seen = []

            for y in range(block_y * 8, (block_y + 1) * 8):
                for x in range(block_x * 8, (block_x + 1) * 8):
                    value = _immutable_pixel_value(frame[y][x])
                    if counts[value] == 0:
                        first_seen.append(value)
                    counts[value] += 1

            dominant = max(first_seen, key=counts.__getitem__)
            coarse_row.append(dominant)

        coarse_rows.append(tuple(coarse_row))

    return tuple(coarse_rows)

def _component_click_candidates(latest_frame: FrameData) -> list[tuple[str, int, int]]:
    frame = latest_frame.frame[-1]
    height = len(frame)
    width = len(frame[0]) if height else 0
    if height == 0 or width == 0:
        return []

    color_counts = defaultdict(int)
    color_order = []
    grid = []
    for row in frame:
        immutable_row = []
        for raw_value in row:
            value = _immutable_pixel_value(raw_value)
            immutable_row.append(value)
            if color_counts[value] == 0:
                color_order.append(value)
            color_counts[value] += 1
        grid.append(immutable_row)

    background = max(color_order, key=color_counts.__getitem__)
    visited = set()
    targets = set()

    for start_y in range(height):
        for start_x in range(width):
            if (start_x, start_y) in visited or grid[start_y][start_x] == background:
                continue

            color = grid[start_y][start_x]
            stack = [(start_x, start_y)]
            visited.add((start_x, start_y))
            component = []

            while stack:
                x, y = stack.pop()
                component.append((x, y))
                for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                    if not (0 <= nx < width and 0 <= ny < height):
                        continue
                    if (nx, ny) in visited or grid[ny][nx] != color:
                        continue
                    visited.add((nx, ny))
                    stack.append((nx, ny))

            mean_x = sum(point[0] for point in component) / len(component)
            mean_y = sum(point[1] for point in component) / len(component)
            target_x, target_y = min(
                component,
                key=lambda point: (
                    (point[0] - mean_x) ** 2 + (point[1] - mean_y) ** 2,
                    point[1],
                    point[0],
                ),
            )
            targets.add((target_x, target_y))

    return [
        (f"ACTION6_{x}_{y}", x, y)
        for x, y in sorted(targets, key=lambda point: (point[1], point[0]))
    ]

def _stable_game_offset(game_id: str) -> int:
    digest = hashlib.sha256(game_id.encode("utf-8")).digest()
    return int.from_bytes(digest[:4], "big")

class MyAgent(Agent):
    MAX_ACTIONS = 200

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)

        if TEST_SEED is None:
            seed = int(time.time() * 1_000_000) + hash(self.game_id) % 1_000_000
        else:
            seed = (int(TEST_SEED) + _stable_game_offset(str(self.game_id))) & 0xFFFFFFFF

        self.rng = random.Random(seed)
        self._seed = seed

        self.type_visit_counts = defaultdict(int)
        self.type_value = defaultdict(float)
        self.click_visit_counts = defaultdict(int)
        self.click_value = defaultdict(float)
        self.dead_actions = set()

        self.recent_states = []
        self._last_state_fp = None
        self._last_key = None
        self.episode_trace = []
        self._last_levels_completed = 0

        # v3.9 reset-novelty policy state.
        self.current_life_type_counts = defaultdict(int)
        self.previous_life_type_counts: dict[str, int] | None = None
        self.life_action_index = 0
        self.consecutive_failed_lives = 0

        # Telemetry only; these values never feed action selection.
        self.current_life_exact_states: set[str] = set()
        self.current_life_coarse_states: set[tuple[tuple[Any, ...], ...]] = set()
        self.current_life_telemetry_actions = 0

    @property
    def name(self) -> str:
        mode = f"seed{TEST_SEED}" if TEST_SEED is not None else "random"
        return f"{super().name}.v3.reward_explore.{mode}.explore{self.MAX_ACTIONS}.exploit{EXPLOIT_PROB}"

    def is_done(self, frames: list[FrameData], latest_frame: FrameData) -> bool:
        return latest_frame.state is GameState.WIN

    def _credit_assign(self, trace, reward: float) -> None:
        discount = 1.0
        for state_fp, type_key, click_key in reversed(trace):
            credited = reward * discount
            self.type_value[(state_fp, type_key)] += credited
            if click_key is not None:
                self.click_value[(state_fp, click_key)] += credited
            discount *= CREDIT_DECAY
            if discount < 0.01:
                break

    def _finish_failed_life(self) -> None:
        actions = self.current_life_telemetry_actions
        exact_unique_states = len(self.current_life_exact_states)
        coarse_unique_states = len(self.current_life_coarse_states)
        exact_diversity = (exact_unique_states / actions) if actions > 0 else 0.0
        coarse_diversity = (coarse_unique_states / actions) if actions > 0 else 0.0

        print(
            f"[LIFE] game={self.game_id} result=GAME_OVER "
            f"failed_life={self.consecutive_failed_lives + 1} "
            f"actions={actions} exact_unique_states={exact_unique_states} "
            f"coarse_unique_states={coarse_unique_states} "
            f"exact_diversity={exact_diversity:.6f} "
            f"coarse_diversity={coarse_diversity:.6f} "
            f"levels={self._last_levels_completed}"
        )

        self.previous_life_type_counts = {
            action_type: self.current_life_type_counts[action_type]
            for action_type in ALL_TYPES
        }
        self.current_life_type_counts = defaultdict(int)
        self.current_life_exact_states = set()
        self.current_life_coarse_states = set()
        self.current_life_telemetry_actions = 0
        self.life_action_index = 0
        self.consecutive_failed_lives += 1

    def _reset_initial_life(self) -> None:
        self.current_life_type_counts = defaultdict(int)
        self.current_life_exact_states = set()
        self.current_life_coarse_states = set()
        self.current_life_telemetry_actions = 0
        self.life_action_index = 0
        self.consecutive_failed_lives = 0

    def _record_telemetry_state(self, latest_frame: FrameData) -> None:
        # This frame is the result of the previous non-RESET action. The first
        # post-RESET frame has no corresponding telemetry action and is skipped.
        if self.current_life_telemetry_actions == 0:
            return

        self.current_life_exact_states.add(_fingerprint(latest_frame))
        self.current_life_coarse_states.add(_coarse_fingerprint(latest_frame))

    def _log_level_telemetry(self, latest_frame: FrameData) -> None:
        actions = self.current_life_telemetry_actions
        exact_unique_states = len(self.current_life_exact_states)
        coarse_unique_states = len(self.current_life_coarse_states)
        exact_diversity = (exact_unique_states / actions) if actions > 0 else 0.0
        coarse_diversity = (coarse_unique_states / actions) if actions > 0 else 0.0

        print(
            f"[LEVEL] game={self.game_id} "
            f"from={self._last_levels_completed} "
            f"to={latest_frame.levels_completed} "
            f"actions={actions} exact_unique_states={exact_unique_states} "
            f"coarse_unique_states={coarse_unique_states} "
            f"exact_diversity={exact_diversity:.6f} "
            f"coarse_diversity={coarse_diversity:.6f} "
            f"levels={latest_frame.levels_completed}"
        )

    def _novelty_tie_break(self, candidates: list[str]) -> str:
        if len(candidates) == 1:
            return candidates[0]

        # v3.9: preserve v3 behavior unless the game has already failed
        # in two consecutive lives.
        if self.consecutive_failed_lives < 2:
            return self.rng.choice(candidates)

        if self.previous_life_type_counts is None:
            return self.rng.choice(candidates)

        # v3.9: novelty lasts for only five non-RESET actions.
        if self.life_action_index >= RESET_NOVELTY_STEPS:
            return self.rng.choice(candidates)

        min_previous_count = min(
            self.previous_life_type_counts.get(candidate, 0)
            for candidate in candidates
        )

        best = [
            candidate
            for candidate in candidates
            if self.previous_life_type_counts.get(candidate, 0) == min_previous_count
        ]
        return self.rng.choice(best)

    def choose_action(self, frames: list[FrameData], latest_frame: FrameData) -> GameAction:
        if latest_frame.state in (GameState.NOT_PLAYED, GameState.GAME_OVER):
            if latest_frame.state is GameState.GAME_OVER:
                self._record_telemetry_state(latest_frame)
                if self.episode_trace:
                    self._credit_assign(
                        self.episode_trace[-DEATH_PENALTY_WINDOW:],
                        DEATH_PENALTY,
                    )
                self._finish_failed_life()
            else:
                self._reset_initial_life()

            self.episode_trace = []
            self._last_levels_completed = 0
            self.recent_states.clear()
            self._last_state_fp = None
            self._last_key = None
            return GameAction.RESET

        state_fp = _fingerprint(latest_frame)

        # Telemetry only; no influence on action selection.
        self._record_telemetry_state(latest_frame)

        if self._last_state_fp is not None and self._last_key is not None:
            if state_fp == self._last_state_fp:
                self.dead_actions.add((self._last_state_fp, self._last_key))

        if latest_frame.levels_completed > self._last_levels_completed:
            self._log_level_telemetry(latest_frame)

            self._credit_assign(self.episode_trace, LEVEL_UP_REWARD)
            self._last_levels_completed = latest_frame.levels_completed

            # Exact v3.9 behavior: success breaks the failure streak.
            self.consecutive_failed_lives = 0

        self.recent_states.append(state_fp)
        if len(self.recent_states) > STUCK_WINDOW:
            self.recent_states.pop(0)

        stuck = (
            len(self.recent_states) == STUCK_WINDOW
            and len(set(self.recent_states)) == 1
        )

        type_candidates = []
        for type_key in ALL_TYPES:
            if (state_fp, type_key) in self.dead_actions and not stuck:
                continue
            type_candidates.append(
                (
                    type_key,
                    self.type_visit_counts[(state_fp, type_key)],
                    self.type_value[(state_fp, type_key)],
                )
            )

        if not type_candidates:
            type_candidates = [
                (
                    type_key,
                    self.type_visit_counts[(state_fp, type_key)],
                    self.type_value[(state_fp, type_key)],
                )
                for type_key in ALL_TYPES
            ]

        chosen_type = self._select_v3(type_candidates)
        self.type_visit_counts[(state_fp, chosen_type)] += 1

        self.current_life_type_counts[chosen_type] += 1
        current_life_step = self.life_action_index
        self.life_action_index += 1
        self.current_life_telemetry_actions += 1

        if chosen_type in _SIMPLE_ACTION_BY_NAME:
            self._last_state_fp = state_fp
            self._last_key = chosen_type

            self.episode_trace.append((state_fp, chosen_type, None))
            if len(self.episode_trace) > MAX_TRACE_LEN:
                self.episode_trace.pop(0)

            action = _SIMPLE_ACTION_BY_NAME[chosen_type]
            prev_count = (
                self.previous_life_type_counts.get(chosen_type, 0)
                if self.previous_life_type_counts is not None
                else None
            )
            action.reasoning = (
                f"v3 reward/explore; test_seed={TEST_SEED}; "
                f"life_step={current_life_step}; failed_lives={self.consecutive_failed_lives}; type={chosen_type}; "
                f"prev_life_count={prev_count}; "
                f"state_visits={self.type_visit_counts[(state_fp, chosen_type)]}; "
                f"value={self.type_value[(state_fp, chosen_type)]:.2f}"
            )
            return action

        cell = 64 // CLICK_GRID_DIVISIONS
        bucket_candidates = [
            (
                f"ACTION6_{gx}_{gy}",
                self.click_visit_counts[(state_fp, f"ACTION6_{gx}_{gy}")],
                self.click_value[(state_fp, f"ACTION6_{gx}_{gy}")],
                min(63, gx * cell + cell // 2),
                min(63, gy * cell + cell // 2),
            )
            for gx in range(CLICK_GRID_DIVISIONS)
            for gy in range(CLICK_GRID_DIVISIONS)
        ]

        chosen_key = self._select_v3(
            [(item[0], item[1], item[2]) for item in bucket_candidates]
        )

        x, y = next(
            (item[3], item[4])
            for item in bucket_candidates
            if item[0] == chosen_key
        )

        self.click_visit_counts[(state_fp, chosen_key)] += 1
        self._last_state_fp = state_fp
        self._last_key = chosen_key

        self.episode_trace.append((state_fp, "ACTION6", chosen_key))
        if len(self.episode_trace) > MAX_TRACE_LEN:
            self.episode_trace.pop(0)

        action = GameAction.ACTION6
        action.set_data({"x": x, "y": y})

        prev_count = (
            self.previous_life_type_counts.get("ACTION6", 0)
            if self.previous_life_type_counts is not None
            else None
        )
        action.reasoning = {
            "why": "v3 8x8 ACTION6 grid",
            "test_seed": TEST_SEED,
            "life_step": current_life_step,
            "consecutive_failed_lives": self.consecutive_failed_lives,
            "previous_life_action6_count": prev_count,
            "bucket": chosen_key,
            "visits": self.click_visit_counts[(state_fp, chosen_key)],
            "value": round(self.click_value[(state_fp, chosen_key)], 2),
        }
        return action

    def _select_type(self, candidates) -> str:
        if self.rng.random() < EXPLOIT_PROB:
            max_value = max(candidate[2] for candidate in candidates)
            if max_value > 0:
                best = [candidate[0] for candidate in candidates if candidate[2] == max_value]
                return self._novelty_tie_break(best)

        min_count = min(candidate[1] for candidate in candidates)
        best = [candidate[0] for candidate in candidates if candidate[1] == min_count]
        return self._novelty_tie_break(best)

    def _select_v3(self, candidates) -> str:
        if self.rng.random() < EXPLOIT_PROB:
            max_value = max(candidate[2] for candidate in candidates)
            if max_value > 0:
                best = [candidate[0] for candidate in candidates if candidate[2] == max_value]
                return self.rng.choice(best)

        min_count = min(candidate[1] for candidate in candidates)
        best = [candidate[0] for candidate in candidates if candidate[1] == min_count]
        return self.rng.choice(best)
