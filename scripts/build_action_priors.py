"""Build conservative per-game action-type priors from controlled run logs."""
from __future__ import annotations

import argparse
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

ACTIONS = [f"ACTION{index}" for index in range(1, 8)]
ACTION_RE = re.compile(
    r"^(?P<game>[a-z0-9]+) - (?P<action>ACTION[1-7]): count \d+, "
    r"levels completed (?P<level>\d+),"
)
SEED_RE = re.compile(r"seed(\d+)")


def parse_log(path: Path):
    sequences = defaultdict(list)
    for line in path.read_text(errors="replace").splitlines():
        match = ACTION_RE.match(line)
        if match:
            sequences[match.group("game")].append(
                (match.group("action"), int(match.group("level")))
            )
    return sequences


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", type=Path, nargs="+")
    parser.add_argument("--window", type=int, default=40)
    parser.add_argument("--minimum-success-seeds", type=int, default=3)
    parser.add_argument("--output", type=Path, default=Path("data/v32_action_priors.json"))
    args = parser.parse_args()

    successful_windows = defaultdict(list)
    failure_counts = defaultdict(Counter)
    successful_seeds = defaultdict(set)
    failure_seeds = defaultdict(set)
    for path in args.logs:
        seed_match = SEED_RE.search(path.name)
        if not seed_match:
            raise ValueError(f"seed missing from filename: {path}")
        seed = int(seed_match.group(1))
        for game, sequence in parse_log(path).items():
            previous_level = 0
            windows = []
            for index, (_, level) in enumerate(sequence):
                if level > previous_level:
                    start = max(0, index - args.window + 1)
                    windows.append([action for action, _ in sequence[start:index + 1]])
                previous_level = max(previous_level, level)
            if windows:
                successful_seeds[game].add(seed)
                successful_windows[game].extend(windows)
            else:
                failure_seeds[game].add(seed)
                failure_counts[game].update(action for action, _ in sequence)

    report = {}
    priors = {}
    for game in sorted(set(successful_seeds) | set(failure_seeds)):
        positive = Counter(action for window in successful_windows[game] for action in window)
        negative = failure_counts[game]
        positive_total = sum(positive.values())
        negative_total = sum(negative.values())
        scores = {}
        for action in ACTIONS:
            positive_rate = (positive[action] + 1) / (positive_total + len(ACTIONS))
            negative_rate = (negative[action] + 1) / (negative_total + len(ACTIONS))
            scores[action] = math.log(positive_rate / negative_rate)
        support = len(successful_seeds[game])
        eligible = support >= args.minimum_success_seeds and negative_total > 0
        report[game] = {
            "eligible": eligible,
            "successful_seeds": sorted(successful_seeds[game]),
            "failure_seeds": sorted(failure_seeds[game]),
            "positive_actions": positive_total,
            "negative_actions": negative_total,
            "log_rate_ratio": {key: round(value, 6) for key, value in scores.items()},
        }
        if eligible:
            priors[game] = {key: round(value, 6) for key, value in scores.items()}

    payload = {
        "window": args.window,
        "minimum_success_seeds": args.minimum_success_seeds,
        "priors": priors,
        "games": report,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    print(f"eligible_games={sorted(priors)}")
    for game, scores in priors.items():
        ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
        print(game, " ".join(f"{action}={score:+.3f}" for action, score in ranked))
    print(f"saved {args.output}")


if __name__ == "__main__":
    main()
