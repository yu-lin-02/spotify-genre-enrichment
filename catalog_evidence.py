"""Find historical Spotify artist genres using exact track IDs and credits."""

import argparse
import ast
from collections import defaultdict
import csv
import json
from pathlib import Path

from enrich import EVIDENCE_FIELDS, MISSING, REQUIRED, artist_key, artist_name, load_csv, write_csv


CATALOG = "yamaerenay/spotify-dataset-19212020-600k-tracks/versions/1"
CATALOG_URL = f"https://www.kaggle.com/datasets/{CATALOG}"


def get_matches(project_rows, tracks_path):
    eligible = {row["track_id"]: row for row in project_rows
                if artist_name(row) and row["artist_genres"].strip().casefold() in MISSING}
    matches = defaultdict(lambda: defaultdict(dict))
    with tracks_path.open(encoding="utf-8-sig", newline="") as stream:
        for track in csv.DictReader(stream):
            row = eligible.get(track["id"])
            if row is None:
                continue
            name = artist_name(row)
            credits = ast.literal_eval(track["artists"])
            ids = ast.literal_eval(track["id_artists"])
            for credit, artist_id in zip(credits, ids, strict=True):
                if credit == name:
                    matches[name][artist_id][row["track_id"]] = row["track_name"]
    return {name: next(iter(artists.items())) for name, artists in matches.items() if len(artists) == 1}


def get_genres(artists_path, ids):
    with artists_path.open(encoding="utf-8-sig", newline="") as stream:
        return {row["id"]: (row["name"], ast.literal_eval(row["genres"]))
                for row in csv.DictReader(stream) if row["id"] in ids and row["genres"].strip()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--catalog-dir", type=Path, help="Directory with reference artists.csv and tracks.csv")
    args = parser.parse_args()
    if args.catalog_dir:
        tracks_path = args.catalog_dir / "tracks.csv"
        artists_path = args.catalog_dir / "artists.csv"
    else:
        import kagglehub

        tracks_path = Path(kagglehub.dataset_download(CATALOG, path="tracks.csv"))
        artists_path = Path(kagglehub.dataset_download(CATALOG, path="artists.csv"))

    _, project_rows = load_csv(args.input, REQUIRED)
    matches = get_matches(project_rows, tracks_path)
    genre_catalog = get_genres(artists_path, {artist_id for artist_id, _ in matches.values()})
    evidence = []
    for name, (artist_id, tracks) in sorted(matches.items()):
        catalog_name, genres = genre_catalog.get(artist_id, ("", []))
        if not genres or catalog_name != name:
            continue
        track_ids = ", ".join(sorted(tracks))
        note = (f"Historical Spotify artist tags. Exact track ID(s) {track_ids} and the credited name "
                f"identify https://open.spotify.com/artist/{artist_id} in the reference tables.")
        evidence.append({"artist_key": artist_key(name), "artist_name": name,
                         "genres_json": json.dumps(genres, ensure_ascii=False), "status": "supported",
                         "source_url": CATALOG_URL, "evidence": note,
                         "matched_tracks_json": json.dumps(sorted(set(tracks.values())), ensure_ascii=False),
                         "matched_track_ids_json": json.dumps(sorted(tracks)),
                         "method": "spotify_catalog"})
    args.output.parent.mkdir(parents=True, exist_ok=True)
    write_csv(args.output, EVIDENCE_FIELDS + ["matched_track_ids_json", "method"], evidence)
    print(f"Found artist genres for {len(evidence)} uniquely matched Spotify artists.")


if __name__ == "__main__":
    main()
