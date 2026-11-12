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
- Rows of unresolved artists take Member 4's fill when both the track and album are corroborated.
- Identity-unconfirmed rows stay blank unless a follow-up verifies their exact track ID.
- Rows without an artist name stay blank.

Also writes an artist-level table and a tag frequency table for the clustering teams.
"""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from decisions import REVIEWED_TRACK_IDS
from standardise import parse_original, to_json

ADDED = ["artist_genres_final", "genre_final_source", "genre_validation", "genre_note"]


def load(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        return reader.fieldnames, list(reader)


def load_fill_scope(path, review):
    _, rows = load(path)
    scopes = {}
    for row in rows:
        key = row["artist_key"]
        entry = review.get(key)
        if (key in scopes or entry is None or entry["verdict"] != "member4_fill"
                or entry["artist_name"] != row["artist_name"]):
            raise ValueError(f"Unexpected corroboration entry for {key}")
        titles = set(row["example_tracks"].split("; ")) - {""}
        albums = set(row["albums"].split("; ")) - {""}
        if not titles or not albums:
            raise ValueError(f"Missing track or album corroboration for {key}")
        scopes[key] = (titles, albums)
    if {key for key, entry in review.items() if entry["verdict"] == "member4_fill"} != scopes.keys():
        raise ValueError("Every Member 4 fill needs track and album corroboration")
    return scopes


def consolidate(enriched_path, review_path, output_path, summary_path, corroboration_path):
    fields, rows = load(enriched_path)
    if set(ADDED) & set(fields):
        raise ValueError("Input already contains Member 4 columns; use Member 3's enriched output.")
    _, review_rows = load(review_path)
    review = {r["artist_key"]: r for r in review_rows}
    if len(review) != len(review_rows):
        raise ValueError("Duplicate artist keys in the Member 4 review")
    fill_scope = load_fill_scope(corroboration_path, review)

    out = []
    for row in rows:
        status = row["genre_status"]
        key = row["artist_research_key"]
        rev = review.get(key)
        reviewed_name = REVIEWED_TRACK_IDS.get(row["track_id"])
        if reviewed_name and (status != "member3_identity_unconfirmed" or rev is None
                              or rev["artist_name"] != reviewed_name or rev["verdict"] != "revise"):
            raise ValueError(f"Follow-up review does not match track {row['track_id']}")
        final, source, verdict, note = [], "", "", ""
        if status == "original":
            final, source, verdict = parse_original(row["artist_genres"]), "original", "original"
        elif status == "member3_supported" or reviewed_name:
            if rev is None:
                raise ValueError(f"No Member 4 review for artist key {key}")
            final = json.loads(rev["final_genres_json"] or "[]")
            source, verdict, note = rev["final_source"], rev["verdict"], rev["review_note"]
        elif status == "member3_unresolved" and key in fill_scope:
            titles, albums = fill_scope[key]
            if row["track_name"] in titles and row["album_name"] in albums:
                final = json.loads(rev["final_genres_json"])
                source, verdict, note = rev["final_source"], rev["verdict"], rev["review_note"]
            else:
                verdict = "identity_unconfirmed"
                note = "Member 4 corroboration did not cover this track and album."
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
    """Write one profile per name and genre list, plus tag counts, for Members 5 and 6."""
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
    parser.add_argument("--corroboration", type=Path, default=root / "member4" / "fill_corroboration.csv")
    parser.add_argument("--output", type=Path, default=root / "outputs" / "spotify_genres_final.csv")
    parser.add_argument("--summary", type=Path, default=root / "outputs" / "member4_summary.json")
    args = parser.parse_args()
    consolidate(args.enriched, args.review, args.output, args.summary, args.corroboration)


if __name__ == "__main__":
    main()
