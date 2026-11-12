"""Prepare Member 4's handoff tables for Member 5 (Hierarchical Clustering – JASP).

Run after consolidate.py:

    python member4/prepare_member5.py

Writes to outputs/:
  member5_artist_genre_long.csv   one row per artist and genre tag (also usable by Member 6 in Neo4j)
  member5_jasp_genre_features.csv one row per genre with numeric features for JASP hierarchical
                                  clustering (genres used by at least --min-artists artists)

An artist profile is one display name with one final genre list. The counts labeled
"artists" in the generated files count profiles. Different lists can reflect a namesake
or different tags for the same artist.
"""

import argparse
import csv
import json
import math
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path

from genre_families import families

MISSING = {"", "na", "n/a", "nan", "none", "null"}


def number(value):
    value = (value or "").strip()
    return None if value.casefold() in MISSING else float(value)


def load_artists(path):
    groups = defaultdict(list)
    with path.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            name = row["artist_name"].strip()
            if name and row["artist_genres_final"]:
                groups[(name, row["artist_genres_final"])].append(row)
    artists = []
    for (name, genres_json), rows in sorted(groups.items()):
        followers = [number(r["artist_followers"]) for r in rows]
        popularity = [number(r["artist_popularity"]) for r in rows]
        track_pop = [number(r["track_popularity"]) for r in rows]
        years = [int(r["album_release_date"][:4]) for r in rows if r["album_release_date"][:4].isdigit()]
        followers = [x for x in followers if x is not None]
        popularity = [x for x in popularity if x is not None]
        track_pop = [x for x in track_pop if x is not None]
        artists.append({
            "artist_name": name,
            "genres": json.loads(genres_json),
            "genre_source": rows[0]["genre_final_source"],
            "track_rows": len(rows),
            "followers": max(followers) if followers else None,
            "artist_popularity": max(popularity) if popularity else None,
            "mean_track_popularity": statistics.fmean(track_pop) if track_pop else None,
            "explicit_share": sum(r["explicit"].strip().upper() == "TRUE" for r in rows) / len(rows),
            "median_release_year": statistics.median(years) if years else None,
        })
    return artists


def column_name(tag):
    return "cooc_" + re.sub(r"[^a-z0-9]+", "_", tag.casefold()).strip("_")


def mean(values):
    values = [v for v in values if v is not None]
    return round(statistics.fmean(values), 4) if values else ""


def build(final_path, out_dir, min_artists, top_k):
    artists = load_artists(final_path)

    long_path = out_dir / "member5_artist_genre_long.csv"
    with long_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["artist_name", "genre", "genre_source", "track_rows"])
        for a in artists:
            for tag in a["genres"]:
                writer.writerow([a["artist_name"], tag, a["genre_source"], a["track_rows"]])

    by_genre = defaultdict(list)
    for a in artists:
        for tag in a["genres"]:
            by_genre[tag].append(a)
    counts = Counter({tag: len(rows) for tag, rows in by_genre.items()})
    kept = sorted((t for t, n in counts.items() if n >= min_artists), key=lambda t: (-counts[t], t))
    anchors = [t for t, _ in counts.most_common(top_k)]
    anchor_cols = [column_name(t) for t in anchors]
    if len(set(anchor_cols)) != len(anchor_cols):
        raise ValueError("Co-occurrence column names collide; adjust column_name()")

    header = ["genre", "n_artists", "mean_log10_followers", "mean_artist_popularity",
              "mean_track_popularity", "explicit_share", "mean_release_year"] + anchor_cols + [
              "reference_broad_family"]
    feat_path = out_dir / "member5_jasp_genre_features.csv"
    with feat_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header)
        for tag in kept:
            rows = by_genre[tag]
            row = [
                tag, len(rows),
                mean(math.log10(a["followers"] + 1) if a["followers"] is not None else None for a in rows),
                mean(a["artist_popularity"] for a in rows),
                mean(a["mean_track_popularity"] for a in rows),
                mean(a["explicit_share"] for a in rows),
                mean(a["median_release_year"] for a in rows),
            ]
            row += [round(sum(anchor in a["genres"] for a in rows) / len(rows), 4) for anchor in anchors]
            row.append("+".join(sorted(families(tag))) or "other")
            writer.writerow(row)

    summary = {
        "artists": len(artists),
        "artist_genre_pairs": sum(len(a["genres"]) for a in artists),
        "distinct_genres": len(counts),
        "genres_in_jasp_table": len(kept),
        "min_artists_per_genre": min_artists,
        "cooccurrence_anchor_genres": anchors,
        "artists_covered_by_jasp_genres": sum(any(t in kept for t in a["genres"]) for a in artists),
    }
    (out_dir / "member5_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
                                                  encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))


def main():
    root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--final", type=Path, default=root / "outputs" / "spotify_genres_final.csv")
    parser.add_argument("--output-dir", type=Path, default=root / "outputs")
    parser.add_argument("--min-artists", type=int, default=5)
    parser.add_argument("--top-k", type=int, default=20, help="Number of anchor genres for co-occurrence columns")
    args = parser.parse_args()
    build(args.final, args.output_dir, args.min_artists, args.top_k)


if __name__ == "__main__":
    main()
