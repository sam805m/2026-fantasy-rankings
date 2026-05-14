import csv


def export_csv(rankings: list[dict], path: str) -> None:
    fields = ["rank", "name", "position", "team", "age", "ppr_points", "trend"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rankings)
