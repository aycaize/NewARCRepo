"""Train and game-holdout-evaluate the residual v27 ARC world model."""
from __future__ import annotations

import argparse
from pathlib import Path
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import DataLoader, TensorDataset, WeightedRandomSampler


class ResidualPatchWorldModel(nn.Module):
    def __init__(self, width: int = 64) -> None:
        super().__init__()
        self.color = nn.Embedding(16, 8)
        self.encoder = nn.Sequential(
            nn.Conv2d(8, 32, 4, 2, 1), nn.GELU(),
            nn.Conv2d(32, 48, 4, 2, 1), nn.GELU(),
            nn.Conv2d(48, width, 4, 2, 1), nn.GELU(),
        )
        self.action = nn.Embedding(8, width)
        self.position = nn.Parameter(torch.randn(1, 65, width) * 0.02)
        layer = nn.TransformerEncoderLayer(width, 4, width * 2, batch_first=True, norm_first=True)
        self.transformer = nn.TransformerEncoder(layer, 2)
        self.change = nn.Linear(width, 1)
        self.delta_color = nn.Linear(width, 16)
        self.level = nn.Linear(width, 1)
        self.death = nn.Linear(width, 1)

    def forward(self, frame, action):
        x = self.color(frame.long()).permute(0, 3, 1, 2)
        patches = self.encoder(x).flatten(2).transpose(1, 2)
        tokens = torch.cat([self.action(action).unsqueeze(1), patches], 1)
        tokens = self.transformer(tokens + self.position)
        pooled, patches = tokens[:, 0], tokens[:, 1:]
        return self.change(patches).squeeze(-1), self.delta_color(patches), self.level(pooled).squeeze(1), self.death(pooled).squeeze(1)


def load_datasets(paths):
    loaded = [np.load(path) for path in paths]
    keys = ["game", "before", "coarse_before", "coarse_after", "change_mask", "action", "level_distance", "death_distance"]
    return {key: np.concatenate([data[key] for data in loaded]) for key in keys}


def positive_weight(labels, cap=100.0):
    positives = labels.sum().clamp_min(1)
    return ((labels.numel() - positives) / positives).clamp(1, cap)


def focal_bce_with_logits(logits, targets, pos_weight, gamma):
    unweighted = F.binary_cross_entropy_with_logits(logits, targets, reduction="none")
    weighted = F.binary_cross_entropy_with_logits(
        logits, targets, reduction="none", pos_weight=pos_weight,
    )
    probability_correct = torch.exp(-unweighted)
    return (((1 - probability_correct) ** gamma) * weighted).mean()


def permute_palette(frame, coarse_before, coarse_after, generator):
    """Apply one consistent non-background color permutation per transition."""
    batch = len(frame)
    mappings = torch.arange(16).repeat(batch, 1)
    dominant = torch.mode(coarse_before.cpu(), dim=1).values
    for index, background in enumerate(dominant.tolist()):
        movable = torch.tensor([color for color in range(16) if color != background])
        shuffled = movable[torch.randperm(len(movable), generator=generator)]
        mappings[index, movable] = shuffled
    mappings = mappings.to(frame.device)
    batch_indices = torch.arange(batch, device=frame.device)
    return (
        mappings[batch_indices[:, None, None], frame.long()],
        mappings[batch_indices[:, None], coarse_before.long()],
        mappings[batch_indices[:, None], coarse_after.long()],
    )


def average_precision(scores, labels):
    positives = int(labels.sum())
    if positives == 0:
        return float("nan")
    ranked = labels[np.argsort(-scores)]
    precision = np.cumsum(ranked) / np.arange(1, len(ranked) + 1)
    return float((precision * ranked).sum() / positives)


def best_f1_threshold(scores, labels):
    order = np.argsort(-scores)
    ranked_scores = scores[order]
    ranked_labels = labels[order].astype(bool)
    tp = np.cumsum(ranked_labels)
    predicted = np.arange(1, len(labels) + 1)
    precision = tp / predicted
    recall = tp / max(1, int(ranked_labels.sum()))
    f1 = 2 * precision * recall / np.maximum(1e-12, precision + recall)
    endpoints = np.r_[ranked_scores[:-1] != ranked_scores[1:], True]
    candidates = np.flatnonzero(endpoints)
    best_index = candidates[np.argmax(f1[candidates])]
    return (
        float(f1[best_index]), float(ranked_scores[best_index]),
        float(precision[best_index]), float(recall[best_index]),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("datasets", type=Path, nargs="+")
    parser.add_argument("--epochs", type=int, default=5)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--output", type=Path, default=Path("models/v27_residual_world_model.pt"))
    parser.add_argument("--load", type=Path)
    parser.add_argument("--eval-only", action="store_true")
    parser.add_argument("--focal-gamma", type=float, default=0.0)
    parser.add_argument("--train-seed", type=int, default=27)
    parser.add_argument("--palette-augment", action="store_true")
    args = parser.parse_args()
    np.random.seed(args.train_seed)
    torch.manual_seed(args.train_seed)
    data = load_datasets(args.datasets)
    games = data["game"]
    unique_games = sorted(set(games.tolist()))
    test_games = set(unique_games[::5])
    test_mask = np.asarray([game in test_games for game in games])
    train_mask = ~test_mask

    frame = torch.from_numpy(data["before"])
    action = torch.from_numpy(data["action"].astype(np.int64))
    coarse_before = torch.from_numpy(data["coarse_before"].reshape(-1, 64).astype(np.int64))
    coarse_after = torch.from_numpy(data["coarse_after"].reshape(-1, 64).astype(np.int64))
    change = torch.from_numpy(data["change_mask"].reshape(-1, 64).astype(np.float32))
    level = torch.from_numpy((data["level_distance"] >= 0).astype(np.float32))
    death = torch.from_numpy((data["death_distance"] >= 0).astype(np.float32))
    train_indices = torch.from_numpy(np.flatnonzero(train_mask))
    test_indices = torch.from_numpy(np.flatnonzero(test_mask))
    fields = (frame, action, coarse_before, coarse_after, change, level, death)
    train = TensorDataset(*(field[train_indices] for field in fields))
    test = TensorDataset(*(field[test_indices] for field in fields))
    changed_transition = change[train_indices].any(1).float()
    event_transition = torch.maximum(level[train_indices], death[train_indices])
    weights = 1 + 4 * changed_transition + 4 * event_transition
    loader = DataLoader(train, batch_size=args.batch_size, sampler=WeightedRandomSampler(weights, len(weights), replacement=True))
    test_loader = DataLoader(test, batch_size=args.batch_size)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = ResidualPatchWorldModel().to(device)
    if args.load:
        checkpoint = torch.load(args.load, map_location=device, weights_only=True)
        model.load_state_dict(checkpoint["model"])
    optimizer = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=1e-4)
    augmentation_generator = torch.Generator().manual_seed(args.train_seed + 10_000)
    change_pos_weight = positive_weight(change[train_indices], 50).to(device)
    level_loss = nn.BCEWithLogitsLoss(pos_weight=positive_weight(level[train_indices]).to(device))
    death_loss = nn.BCEWithLogitsLoss(pos_weight=positive_weight(death[train_indices]).to(device))
    print(f"transitions={len(games)} test_games={sorted(test_games)} device={device} parameters={sum(p.numel() for p in model.parameters())}")
    print(f"train_changed={int(changed_transition.sum())}/{len(train)} train_level={int(level[train_indices].sum())} train_death={int(death[train_indices].sum())}")
    epochs = 0 if args.eval_only else args.epochs
    for epoch in range(1, epochs + 1):
        model.train(); running = 0.0
        for batch in loader:
            x, a, coarse_x, y, changed, up, dead = (value.to(device) for value in batch)
            if args.palette_augment:
                x, coarse_x, y = permute_palette(x, coarse_x, y, augmentation_generator)
            change_logits, color_logits, up_logits, dead_logits = model(x, a)
            if args.focal_gamma > 0:
                loss = focal_bce_with_logits(change_logits, changed, change_pos_weight, args.focal_gamma)
            else:
                loss = F.binary_cross_entropy_with_logits(
                    change_logits, changed, pos_weight=change_pos_weight,
                )
            cells = changed.bool()
            if cells.any():
                loss = loss + F.cross_entropy(color_logits[cells], y[cells])
            loss = loss + 0.25 * level_loss(up_logits, up) + 0.25 * death_loss(dead_logits, dead)
            optimizer.zero_grad(set_to_none=True); loss.backward(); optimizer.step()
            running += float(loss.detach()) * len(x)
        print(f"epoch={epoch} train_loss={running/len(train):.6f}")

    model.eval(); tp = fp = fn = correct = persistence = total = color_correct = changed_total = 0
    change_scores, change_labels, coarse_inputs, coarse_targets, color_predictions = [], [], [], [], []
    level_scores, level_labels, death_scores, death_labels = [], [], [], []
    with torch.no_grad():
        for batch in test_loader:
            x, a, coarse_x, y, changed, up, dead = (value.to(device) for value in batch)
            change_logits, color_logits, up_logits, dead_logits = model(x, a)
            predicted_change = torch.sigmoid(change_logits) >= 0.5
            actual_change = changed.bool(); predicted_color = color_logits.argmax(-1)
            reconstructed = torch.where(predicted_change, predicted_color, coarse_x)
            tp += int((predicted_change & actual_change).sum()); fp += int((predicted_change & ~actual_change).sum()); fn += int((~predicted_change & actual_change).sum())
            correct += int((reconstructed == y).sum()); persistence += int((coarse_x == y).sum()); total += y.numel()
            color_correct += int((predicted_color[actual_change] == y[actual_change]).sum()); changed_total += int(actual_change.sum())
            change_scores.append(torch.sigmoid(change_logits).cpu().numpy().reshape(-1))
            change_labels.append(changed.cpu().numpy().astype(int).reshape(-1))
            coarse_inputs.append(coarse_x.cpu().numpy().reshape(-1))
            coarse_targets.append(y.cpu().numpy().reshape(-1))
            color_predictions.append(predicted_color.cpu().numpy().reshape(-1))
            level_scores.extend(torch.sigmoid(up_logits).cpu().tolist()); level_labels.extend(up.cpu().numpy().astype(int).tolist())
            death_scores.extend(torch.sigmoid(dead_logits).cpu().tolist()); death_labels.extend(dead.cpu().numpy().astype(int).tolist())
    precision = tp / max(1, tp + fp); recall = tp / max(1, tp + fn); f1 = 2 * precision * recall / max(1e-12, precision + recall)
    print(f"test_transitions={len(test)} changed_cells={changed_total}/{total}")
    print(f"change_precision={precision:.6f} change_recall={recall:.6f} change_f1={f1:.6f}")
    change_scores = np.concatenate(change_scores); change_labels = np.concatenate(change_labels)
    best_f1, best_threshold, best_precision, best_recall = best_f1_threshold(change_scores, change_labels)
    coarse_inputs = np.concatenate(coarse_inputs); coarse_targets = np.concatenate(coarse_targets)
    color_predictions = np.concatenate(color_predictions)
    best_reconstruction = np.where(change_scores >= best_threshold, color_predictions, coarse_inputs)
    print(f"change_prevalence={change_labels.mean():.6f} change_ap={average_precision(change_scores,change_labels):.6f}")
    print(f"best_threshold={best_threshold:.6f} best_precision={best_precision:.6f} best_recall={best_recall:.6f} best_f1={best_f1:.6f}")
    print(f"best_threshold_reconstruction_accuracy={(best_reconstruction == coarse_targets).mean():.6f}")
    print(f"changed_color_accuracy={color_correct/max(1,changed_total):.6f}")
    print(f"reconstruction_accuracy={correct/total:.6f} persistence_accuracy={persistence/total:.6f}")
    print(f"level_positives={sum(level_labels)} level_ap={average_precision(np.asarray(level_scores),np.asarray(level_labels)):.6f}")
    print(f"death_positives={sum(death_labels)} death_ap={average_precision(np.asarray(death_scores),np.asarray(death_labels)):.6f}")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    torch.save({"model": model.state_dict(), "test_games": sorted(test_games)}, args.output)
    print(f"saved {args.output}")


if __name__ == "__main__":
    main()
