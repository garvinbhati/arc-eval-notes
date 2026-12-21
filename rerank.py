"""Replay two-guess selection without loading an ARC puzzle or model."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean

DATA = Path(__file__).with_name("data") / "ranks.csv"


def selections(counts, order):
    """Return candidate positions, 1-based in the original vote ordering."""
    positions = list(range(1, len(counts) + 1))
    if not positions or len(positions) > 20 or sorted(order) != positions:
        raise ValueError("expected a complete permutation of 1 to pool size (1–20)")
    if min(counts) < 1 or sorted(counts, reverse=True) != counts:
        raise ValueError("expected positive, descending vote counts")
    rank = {position: r for r, position in enumerate(order, 1)}
    tie = sorted(positions, key=lambda i: (-counts[i-1], rank[i]))
    fused = sorted(positions, key=lambda i: (i + rank[i], -counts[i-1], i))
    return {"checker": order[:2], "tie_break": tie[:2], "rank_sum": fused[:2]}


def score(row):
    counts = list(map(int, row["vote_counts"].split()))
    answer = int(row["answer_position"])
    if not 0 <= answer <= len(counts) or row["published_hit"] not in ("0", "1"):
        raise ValueError("invalid outcome")
    hits = {"published": int(row["published_hit"]), "votes": 0 < answer <= 2,
            "ceiling": answer > 0}
    for version in ("v1", "v21"):
        order = list(map(int, row[version + "_order"].split()))
        for rule, picks in selections(counts, order).items():
            hits[version + "_" + rule] = answer in picks
    return hits


def aggregate(pairs):
    """Average within each task before averaging across tasks."""
    grouped = defaultdict(list)
    for task, hit in pairs:
        grouped[task].append(hit)
    if not grouped:
        raise ValueError("no inputs")
    return 100 * mean(mean(values) for values in grouped.values())


def run(path=DATA):
    seen = set()
    tasks = defaultdict(list)
    with Path(path).open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            task, index = int(row["task"]), int(row["input"])
            if (task, index) in seen or min(task, index) < 1:
                raise ValueError("duplicate or invalid input identifier")
            seen.add((task, index))
            for rule, hit in score(row).items():
                tasks[rule].append((task, hit))
    if not tasks:
        raise ValueError("no observations")
    return {rule: (sum(x for _, x in pairs), aggregate(pairs))
            for rule, pairs in tasks.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DATA)
    args = parser.parse_args()
    try:
        results = run(args.data)
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
        parser.error(str(error))
    print("Rule              Hits   Task mean")
    for key, (hits, pct) in results.items():
        print(f"{key:16} {hits:5d} {pct:10.3f}%")
