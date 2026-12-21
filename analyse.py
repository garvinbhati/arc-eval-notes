"""Recompute the ARC case studies with Python 3.10+ and no network."""
import argparse
import csv
import json
from pathlib import Path
from statistics import median

DATA = Path(__file__).resolve().parent / "data"


def read_table(directory, name):
    with (directory / name).open(encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source))
    if not rows:
        raise ValueError(f"Empty table: {name}")
    return rows


def leaderboard(rows):
    """Rank the same logged submissions using each half of the leaderboard."""
    primary = [row for row in rows if row["run"] == "main"]
    by_date = {r["variant"]: r for r in primary}
    if not primary or len(by_date) != len(primary):
        raise ValueError("Each variant must have one main run")
    if any(r["variant"] not in by_date for r in rows):
        raise ValueError("Repeat missing a corresponding main run")
    for row in rows:
        if row["run"] not in {"main", "repeat"}:
            raise ValueError("Unknown run type")
        if any(not 0 <= float(row[col]) <= 100 for col in ("public", "private")):
            raise ValueError("Score outside the range 0 to 100")
    top = {split: max(rows, key=lambda r: float(r[split])) for split in ("public", "private")}
    spread = [abs(float(r["public"]) - float(by_date[r["variant"]]["public"]))
              for r in rows if r["run"] == "repeat"]
    return {
        "n": len(rows), "top_public": top["public"], "top_private": top["private"],
        "private_gap": round(float(top["private"]["private"]) - float(top["public"]["private"]), 2),
        "repeat_pairs": len(spread),
        "median_absolute_public_change": round(median(spread), 2) if spread else None,
        "largest_absolute_public_change": round(max(spread), 2) if spread else None,
    }


def per_game(rows):
    if len(rows) < 2 or len({r["game_id"] for r in rows}) != len(rows):
        raise ValueError("Need at least two distinct games with no duplicate rows")
    diffs = []
    for row in rows:
        for arm in ("flash", "swift"):
            if int(row[arm + "_levels"]) < 0 or int(row[arm + "_tokens"]) <= 0:
                raise ValueError("Invalid level or token count")
        diffs.append(int(row["flash_levels"]) - int(row["swift_levels"]))
    gaps = [sum(diffs) - d for d in diffs]
    return dict(flash_wins=sum(d > 0 for d in diffs), ties=diffs.count(0),
                swift_wins=sum(d < 0 for d in diffs),
                min_gap_after_one_omission=min(gaps), max_gap_after_one_omission=max(gaps))


def compare(games, clocks):
    result = {"games": per_game(games)}
    arms = {r["package"]: r for r in clocks}
    if len(clocks) != 2 or set(arms) != {"flash", "swift"}:
        raise ValueError("Need exactly one runtime per package")
    if len({int(r["configured_sec"]) for r in clocks}) != 1:
        raise ValueError("Use matched gameplay budgets")
    for name, timing in arms.items():
        levels = sum(int(r[name + "_levels"]) for r in games)
        tokens = sum(int(r[name + "_tokens"]) for r in games)
        sec, failed = float(timing["measured_sec"]), int(timing["failed_tokens"])
        if not (0 <= failed <= tokens and sec > 0 and int(timing["configured_sec"]) > 0):
            raise ValueError("Invalid elapsed time or failed-token count")
        result[name] = dict(levels=levels, tokens=tokens, tokens_per_second=tokens/sec,
                            tokens_per_clear=tokens/levels if levels else None,
                            unfinished_share=failed/tokens, clears_per_min=60*levels/sec)
    return result


def analyse(folder=DATA):
    return {"arc2": leaderboard(read_table(folder, "submissions.csv")),
            "arc3": compare(read_table(folder, "games.csv"), read_table(folder, "runtime.csv"))}


def report(summary):
    a, b = summary["arc2"], summary["arc3"]
    lines = ["ARC-AGI-2 | Submission selection"]
    for key in ("public", "private"):
        r = a["top_" + key]
        lines.append(f"  Best {key:7}  {r['variant']:6}  {r['public']} public   {r['private']} private")
    lines.append(f"  Private points left by picking only the public leader: {a['private_gap']:.2f}")
    lines.append(f"  Median absolute public change across {a['repeat_pairs']} reruns: "
                 f"{a['median_absolute_public_change']} points")
    lines += ["", "ARC-AGI-3 | Fixed-time development comparison",
              "  Package    Levels    Tokens/s    Tokens/clear    Unfinished spend"]
    for name in ("flash", "swift"):
        r = b[name]
        per = "n/a" if r["tokens_per_clear"] is None else f"{r['tokens_per_clear']:,.1f}"
        lines.append(f"  {name:8} {r['levels']:8} {r['tokens_per_second']:11.2f} {per:>15} "
                     f"{r['unfinished_share']:18.1%}")
    g = b["games"]
    lines.append(f"  Flash wins / ties / Swift wins: {g['flash_wins']} / {g['ties']} / {g['swift_wins']}")
    lines.append(f"  Flash lead when omitting any one game: {g['min_gap_after_one_omission']} "
                 f"to {g['max_gap_after_one_omission']} levels")
    lines.append("  One run per package. This is a subset result.")
    return "\n".join(lines)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--data", type=Path, default=DATA, help="directory containing the three CSVs")
    cli.add_argument("--json", action="store_true", help="emit machine-readable summaries")
    args = cli.parse_args()
    summary = analyse(args.data)
    print(json.dumps(summary, indent=2, allow_nan=False) if args.json else report(summary))
