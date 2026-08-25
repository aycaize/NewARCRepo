"""Train the v30 factorized localization and palette-robust color models."""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader, TensorDataset, WeightedRandomSampler

from train_world_model import (
    ResidualPatchWorldModel,
    average_precision,
    best_f1_threshold,
    focal_bce_with_logits,
    load_datasets,
    permute_palette,
    positive_weight,
)


def make_loader(fields, indices, batch_size, weights=None):
    dataset = TensorDataset(*(field[indices] for field in fields))
    if weights is None:
        return DataLoader(dataset, batch_size=batch_size), dataset
    sampler = WeightedRandomSampler(weights, len(weights), replacement=True)
    return DataLoader(dataset, batch_size=batch_size, sampler=sampler), dataset


def evaluate(locator, painter, loader, device, threshold=None):
    locator.eval(); painter.eval()
    scores, labels, inputs, targets, colors = [], [], [], [], []
    with torch.no_grad():
        for batch in loader:
            x, action, coarse_x, y, changed = (value.to(device) for value in batch)
            change_logits, _, _, _ = locator(x, action)
            _, color_logits, _, _ = painter(x, action)
            scores.append(torch.sigmoid(change_logits).cpu().numpy().reshape(-1))
            labels.append(changed.cpu().numpy().astype(int).reshape(-1))
            inputs.append(coarse_x.cpu().numpy().reshape(-1))
            targets.append(y.cpu().numpy().reshape(-1))
            colors.append(color_logits.argmax(-1).cpu().numpy().reshape(-1))
    scores = np.concatenate(scores); labels = np.concatenate(labels)
    inputs = np.concatenate(inputs); targets = np.concatenate(targets)
    colors = np.concatenate(colors)
    oracle_color = float((colors[labels == 1] == targets[labels == 1]).mean())
    if threshold is None:
        _, threshold, _, _ = best_f1_threshold(scores, labels)
    predicted = scores >= threshold
    tp = int((predicted & (labels == 1)).sum())
    fp = int((predicted & (labels == 0)).sum())
    fn = int(((~predicted) & (labels == 1)).sum())
    precision = tp / max(1, tp + fp); recall = tp / max(1, tp + fn)
    f1 = 2 * precision * recall / max(1e-12, precision + recall)
    reconstruction = np.where(predicted, colors, inputs)
    return {
        "threshold": float(threshold), "prevalence": float(labels.mean()),
        "ap": average_precision(scores, labels), "precision": precision,
        "recall": recall, "f1": f1, "color_accuracy": oracle_color,
        "reconstruction": float((reconstruction == targets).mean()),
        "persistence": float((inputs == targets).mean()),
        "changed_cells": int(labels.sum()), "cells": len(labels),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("datasets", type=Path, nargs="+")
    parser.add_argument("--epochs", type=int, default=5)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--train-seed", type=int, default=27)
    parser.add_argument("--output", type=Path, default=Path("models/v30_factorized.pt"))
    args = parser.parse_args()
    np.random.seed(args.train_seed); torch.manual_seed(args.train_seed)

    data = load_datasets(args.datasets)
    games = data["game"]
    unique_games = sorted(set(games.tolist()))
    test_games = set(unique_games[::5])
    validation_games = set(unique_games[1::5])
    test_mask = np.asarray([game in test_games for game in games])
    validation_mask = np.asarray([game in validation_games for game in games])
    train_mask = ~(test_mask | validation_mask)

    frame = torch.from_numpy(data["before"])
    action = torch.from_numpy(data["action"].astype(np.int64))
    coarse_before = torch.from_numpy(data["coarse_before"].reshape(-1, 64).astype(np.int64))
    coarse_after = torch.from_numpy(data["coarse_after"].reshape(-1, 64).astype(np.int64))
    change = torch.from_numpy(data["change_mask"].reshape(-1, 64).astype(np.float32))
    fields = (frame, action, coarse_before, coarse_after, change)
    train_indices = torch.from_numpy(np.flatnonzero(train_mask))
    validation_indices = torch.from_numpy(np.flatnonzero(validation_mask))
    test_indices = torch.from_numpy(np.flatnonzero(test_mask))
    changed_transition = change[train_indices].any(1).float()
    weights = 1 + 4 * changed_transition
    train_loader, train_data = make_loader(fields, train_indices, args.batch_size, weights)
    validation_loader, validation_data = make_loader(fields, validation_indices, args.batch_size)
    test_loader, test_data = make_loader(fields, test_indices, args.batch_size)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    locator = ResidualPatchWorldModel().to(device)
    painter = ResidualPatchWorldModel().to(device)
    locator_optimizer = torch.optim.AdamW(locator.parameters(), lr=3e-4, weight_decay=1e-4)
    painter_optimizer = torch.optim.AdamW(painter.parameters(), lr=3e-4, weight_decay=1e-4)
    change_pos_weight = positive_weight(change[train_indices], 50).to(device)
    augmentation_generator = torch.Generator().manual_seed(args.train_seed + 10_000)
    print(f"train_games={len(unique_games)-len(test_games)-len(validation_games)} validation_games={sorted(validation_games)} test_games={sorted(test_games)}")
    print(f"train={len(train_data)} validation={len(validation_data)} test={len(test_data)} parameters={sum(p.numel() for p in locator.parameters()) + sum(p.numel() for p in painter.parameters())}")

    for epoch in range(1, args.epochs + 1):
        locator.train(); painter.train(); locator_running = painter_running = 0.0
        for batch in train_loader:
            x, selected_action, coarse_x, y, changed = (value.to(device) for value in batch)
            change_logits, _, _, _ = locator(x, selected_action)
            locator_loss = focal_bce_with_logits(change_logits, changed, change_pos_weight, 2.0)
            locator_optimizer.zero_grad(set_to_none=True); locator_loss.backward(); locator_optimizer.step()

            augmented_x, _, augmented_y = permute_palette(
                x, coarse_x, y, augmentation_generator,
            )
            _, color_logits, _, _ = painter(augmented_x, selected_action)
            cells = changed.bool()
            if cells.any():
                painter_loss = F.cross_entropy(color_logits[cells], augmented_y[cells])
                painter_optimizer.zero_grad(set_to_none=True); painter_loss.backward(); painter_optimizer.step()
                painter_running += float(painter_loss.detach()) * len(x)
            locator_running += float(locator_loss.detach()) * len(x)
        print(f"epoch={epoch} locator_loss={locator_running/len(train_data):.6f} painter_loss={painter_running/len(train_data):.6f}")

    validation = evaluate(locator, painter, validation_loader, device)
    test = evaluate(locator, painter, test_loader, device, validation["threshold"])
    print("validation " + " ".join(f"{key}={value:.6f}" if isinstance(value, float) else f"{key}={value}" for key, value in validation.items()))
    print("test " + " ".join(f"{key}={value:.6f}" if isinstance(value, float) else f"{key}={value}" for key, value in test.items()))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    torch.save({
        "locator": locator.state_dict(), "painter": painter.state_dict(),
        "threshold": validation["threshold"], "validation_games": sorted(validation_games),
        "test_games": sorted(test_games), "train_seed": args.train_seed,
    }, args.output)
    print(f"saved {args.output}")


if __name__ == "__main__":
    main()
