"""Merge Member 4's validated genres into the track-level dataset.

Run Member 3's enrich.py first so outputs/spotify_enriched.csv exists, then:

    python member4/consolidate.py

Adds four columns to every original row (original columns are unchanged):
  artist_genres_final   standardised genres as a JSON list ("" when still missing)
  genre_final_source    original | member3 | member4_revised | member4 | ""
  genre_validation      Member 4 verdict for enriched rows, "original" for original rows
  genre_note            reason for the verdict or for a remaining gap

Rules
- Rows with an original genre keep it, standardised (spelling and list format only).
- Rows Member 3 filled take Member 4's final genres for that artist (accepted, revised,
  or blank when rejected).
- Rows of unresolved artists take Member 4's track-corroborated fill when one exists.
- Rows Member 3 marked identity-unconfirmed, and rows without an artist name, stay blank.

Also writes an artist-level table and a tag frequency table for the clustering teams.
"""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from standardise import parse_original, to_json

ADDED = ["artist_genres_final", "genre_final_source", "genre_validation", "genre_note"]


def load(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        return reader.fieldnames, list(reader)


def consolidate(enriched_path, review_path, output_path, summary_path):
    fields, rows = load(enriched_path)
    if set(ADDED) & set(fields):
        raise ValueError("Input already contains Member 4 columns; use Member 3's enriched output.")
    _, review_rows = load(review_path)
    review = {r["artist_key"]: r for r in review_rows}

    out = []
    for row in rows:
        status = row["genre_status"]
        key = row["artist_research_key"]
        rev = review.get(key)
        final, source, verdict, note = [], "", "", ""
        if status == "original":
            final, source, verdict = parse_original(row["artist_genres"]), "original", "original"
        elif status == "member3_supported":
            if rev is None:
                raise ValueError(f"No Member 4 review for artist key {key}")
            final = json.loads(rev["final_genres_json"] or "[]")
            source, verdict, note = rev["final_source"], rev["verdict"], rev["review_note"]
        elif status == "member3_unresolved" and rev and rev["verdict"] == "member4_fill":
            final = json.loads(rev["final_genres_json"])
            source, verdict, note = rev["final_source"], rev["verdict"], rev["review_note"]
        elif status == "member3_identity_unconfirmed":
            verdict = "identity_unconfirmed"
            note = "Same artist name as a researched group, but no shared album or artist metrics."
        elif status == "no_artist_identity":
            verdict, note = "no_artist_identity", "Row has no artist name."
        else:
            verdict = rev["verdict"] if rev else status
            note = rev["review_note"] if rev else ""
        out.append(dict(row, artist_genres_final=to_json(final), genre_final_source=source,
                        genre_validation=verdict, genre_note=note))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields + ADDED, lineterminator="\n")
        writer.writeheader()
        writer.writerows(out)

    missing_before = sum(r["genre_status"] != "original" for r in out)
    filled = [r for r in out if r["genre_final_source"] not in {"", "original"}]
    summary = {
        "track_rows": len(out),
        "rows_with_original_genre": len(out) - missing_before,
        "rows_missing_genre_before": missing_before,
        "rows_filled_after_member4": len(filled),
        "rows_still_missing": sum(not r["artist_genres_final"] for r in out),
        "coverage_after_member4": round(sum(bool(r["artist_genres_final"]) for r in out) / len(out), 4),
        "filled_rows_by_source": dict(Counter(r["genre_final_source"] for r in filled).most_common()),
        "rows_by_validation": dict(Counter(r["genre_validation"] for r in out).most_common()),
        "distinct_final_tags": len({t for r in out for t in json.loads(r["artist_genres_final"] or "[]")}),
    }
    summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    write_artist_tables(out, output_path.parent)
    print(json.dumps(summary, indent=2))


def write_artist_tables(rows, out_dir):
    """One row per artist name and source, plus tag counts, for Members 5 and 6."""
    artists = {}
    for r in rows:
        name = r["artist_name"].strip()
        if not name or not r["artist_genres_final"]:
            continue
        rec = artists.setdefault((name, r["artist_genres_final"]), {
            "artist_name": name, "genres_json": r["artist_genres_final"],
            "genre_source": r["genre_final_source"], "genre_validation": r["genre_validation"],
            "track_rows": 0})
        rec["track_rows"] += 1
    table = sorted(artists.values(), key=lambda a: (a["artist_name"].casefold(), a["genres_json"]))
    with (out_dir / "artist_genres_final.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(table[0]) if table else ["artist_name"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(table)
    counts = Counter(t for a in table for t in json.loads(a["genres_json"]))
    with (out_dir / "genre_tag_counts.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["genre", "artists"])
        writer.writerows(counts.most_common())


def main():
    root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--enriched", type=Path, default=root / "outputs" / "spotify_enriched.csv")
    parser.add_argument("--review", type=Path, default=root / "member4" / "member4_review.csv")
    parser.add_argument("--output", type=Path, default=root / "outputs" / "spotify_genres_final.csv")
    parser.add_argument("--summary", type=Path, default=root / "outputs" / "member4_summary.json")
    args = parser.parse_args()
    consolidate(args.enriched, args.review, args.output, args.summary)


if __name__ == "__main__":
    main()
