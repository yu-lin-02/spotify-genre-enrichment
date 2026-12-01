"""Create a flat CSV for importing reviewed artist-profile genres into Neo4j.

Run after member4/consolidate.py:

    python member6/prepare_neo4j_import.py

The output contains one row per profile-genre connection so Neo4j does not need
to parse a JSON list embedded inside a CSV field.
"""

import argparse
import csv
import json
from pathlib import Path


MALFORMED_TAGS = {'childrens music""': "childrens music"}


def build(source_path, output_path):
    with source_path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        required = {"artist_name", "genres_json"}
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{source_path}: missing columns {', '.join(sorted(missing))}")
        profiles = list(reader)

    connections = []
    normalized_tags = 0
    for profile_id, profile in enumerate(profiles, start=1):
        artist_name = profile["artist_name"].strip()
        if not artist_name:
            raise ValueError(f"{source_path}: empty artist name in profile row {profile_id}")
        genres = json.loads(profile["genres_json"])
        if (not isinstance(genres, list)
                or any(not isinstance(genre, str) or not genre.strip() for genre in genres)):
            raise ValueError(f"{source_path}: invalid genres_json in profile row {profile_id}")
        for genre in genres:
            normalized = MALFORMED_TAGS.get(genre, genre)
            normalized_tags += normalized != genre
            connections.append((profile_id, artist_name, normalized.strip()))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["profile_id", "artist_name", "genre"])
        writer.writerows(connections)

    print(json.dumps({
        "profiles": len(profiles),
        "profile_genre_rows": len(connections),
        "distinct_genres": len({genre for _, _, genre in connections}),
        "normalized_malformed_tags": normalized_tags,
        "output": str(output_path),
    }, indent=2, ensure_ascii=False))


def main():
    root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=root / "outputs" / "artist_genres_final.csv")
    parser.add_argument("--output", type=Path, default=root / "outputs" / "neo4j_artist_genres.csv")
    args = parser.parse_args()
    build(args.input, args.output)


if __name__ == "__main__":
    main()
