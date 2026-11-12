"""Prepare artist assignments and apply source-backed genre suggestions."""

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
import unicodedata
from urllib.parse import urlparse


DATASET = "wardabilal/spotify-global-music-dataset-20092025"
DATASET_FILE = "spotify_data clean.csv"
DATASET_VERSION = 1
DATASET_SHA256 = "68fa991751d2004486dc18a6df16dd665b6cb4461315594ea102fd12c660934a"
MISSING = {"", "na", "n/a", "nan", "none", "null", "[]", "['']", '[""]'}
NON_ARTIST = MISSING | {"unknown", "unknown artist", "various artists"}
REQUIRED = {"track_id", "track_name", "track_popularity", "artist_name", "artist_genres",
            "artist_followers", "artist_popularity", "album_id"}
QUEUE_FIELDS = ["artist_key", "artist_name", "missing_rows", "max_track_popularity",
                "example_tracks_json"]
EVIDENCE_FIELDS = ["artist_key", "artist_name", "genres_json", "status", "source_url",
                   "evidence", "matched_tracks_json"]
ADDED_FIELDS = ["artist_research_key", "artist_genres_enriched", "genre_status",
                "genre_method", "genre_source_url", "genre_evidence"]


def load_csv(path, required):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames or []
        if len(fields) != len(set(fields)):
            raise ValueError(f"{path}: duplicate column names")
        missing = required - set(fields)
        if missing:
            raise ValueError(f"{path}: missing columns {', '.join(sorted(missing))}")
        rows = list(reader)
    if any(None in row or None in row.values() for row in rows):
        raise ValueError(f"{path}: a data row has the wrong number of fields")
    return fields, rows


def write_csv(path, fields, rows):
    stream = NamedTemporaryFile(mode="w", encoding="utf-8", newline="", dir=path.parent,
                                delete=False)
    temp_path = Path(stream.name)
    try:
        with stream:
            writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        temp_path.replace(path)
    finally:
        temp_path.unlink(missing_ok=True)


def artist_name(row):
    name = unicodedata.normalize("NFC", row["artist_name"].strip())
    return "" if name.casefold() in NON_ARTIST else name


def artist_key(name):
    return hashlib.sha256(name.encode()).hexdigest()[:20]


def identity_clues(row):
    album = row["album_id"].strip()
    followers = row["artist_followers"].strip()
    artist_popularity = row["artist_popularity"].strip()
    if album.casefold() not in MISSING:
        yield ("album", album)
    if (followers not in {"0", "0.0"}
            and all(value.casefold() not in MISSING for value in (followers, artist_popularity))):
        yield ("snapshot", followers, artist_popularity)


def popularity(row):
    value = row["track_popularity"].strip()
    return -1 if value.casefold() in MISSING else float(value)


def summarize_artist(name, rows):
    ranked = sorted(rows, key=lambda row: (-popularity(row), row["track_name"], row["track_id"]))
    titles = dict.fromkeys(row["track_name"] for row in ranked if row["track_name"].strip())
    return dict(zip(QUEUE_FIELDS, (
        artist_key(name), name, len(rows), popularity(ranked[0]),
        json.dumps(list(titles)[:5], ensure_ascii=False),
    )))


def load_evidence(path, assignments, rows_by_name):
    if path is None:
        return {}
    _, rows = load_csv(path, set(EVIDENCE_FIELDS))
    evidence = {}
    for row in rows:
        key = row["artist_key"]
        if key in evidence or key not in assignments or row["artist_name"] != assignments[key]:
            raise ValueError(f"{path}: duplicate key or artist outside Member 3's queue: {key}")
        if row["status"] == "supported":
            genres = json.loads(row["genres_json"])
            tracks = json.loads(row["matched_tracks_json"])
            titles = {track["track_name"] for track in rows_by_name[row["artist_name"]]}
            track_ids = json.loads(row.get("matched_track_ids_json") or "[]")
            ids = {track["track_id"] for track in rows_by_name[row["artist_name"]]}
            source = urlparse(row["source_url"])
            if (not isinstance(genres, list) or not genres
                    or any(not isinstance(genre, str) or not genre.strip() for genre in genres)
                    or not isinstance(tracks, list) or not tracks
                    or any(not isinstance(track, str) or track not in titles for track in tracks)
                    or not isinstance(track_ids, list)
                    or any(not isinstance(track_id, str) or track_id not in ids for track_id in track_ids)
                    or source.scheme != "https" or not source.netloc or not row["evidence"].strip()):
                raise ValueError(f"{path}: supported result requires genres, matching tracks, URL and evidence: {key}")
        elif row["status"] != "unresolved" or row["genres_json"].strip():
            raise ValueError(f"{path}: invalid evidence status or unresolved genre: {key}")
        evidence[key] = row
    return evidence


def run(input_path, output_dir, evidence_path):
    fields, raw_rows = load_csv(input_path, REQUIRED)
    if set(ADDED_FIELDS) & set(fields):
        raise ValueError("Use the original input CSV for each run")

    observed = defaultdict(dict)
    missing = defaultdict(list)
    rows_by_name = defaultdict(list)
    for row in raw_rows:
        name = artist_name(row)
        if not name:
            continue
        rows_by_name[name].append(row)
        genre = row["artist_genres"].strip()
        if genre.casefold() in MISSING:
            missing[name].append(row)
        else:
            for clue in identity_clues(row):
                observed[name, clue][genre] = row["track_id"]

    queue = [summarize_artist(name, rows) for name, rows in missing.items()]
    queue.sort(key=lambda row: (-row["missing_rows"], -row["max_track_popularity"],
                               row["artist_name"].casefold(), row["artist_name"], row["artist_key"]))
    member3_names = {row["artist_key"]: row["artist_name"] for row in queue}
    proposals = load_evidence(evidence_path, member3_names, rows_by_name)
    corroborated = {}
    for key, proposal in proposals.items():
        if proposal["status"] == "supported":
            tracks = set(json.loads(proposal["matched_tracks_json"]))
            track_ids = set(json.loads(proposal.get("matched_track_ids_json") or "[]"))
            clues = {clue for row in rows_by_name[proposal["artist_name"]]
                     if (row["track_id"] in track_ids if track_ids else row["track_name"] in tracks)
                     for clue in identity_clues(row)}
            corroborated[key] = (tracks, track_ids, clues)

    output = []
    for row in raw_rows:
        name = artist_name(row)
        key = artist_key(name) if name else ""
        genre, method, source, note = "", "", "", ""
        clues = set(identity_clues(row))
        reusable = {genre: track for clue in sorted(clues)
                    for genre, track in observed.get((name, clue), {}).items()}
        if row["artist_genres"].strip().casefold() not in MISSING:
            status = "original"
        elif not name:
            status = "no_artist_identity"
        elif len(reusable) == 1:
            status = "reused_dataset_genre"
            method = "source_dataset"
            original, track_id = next(iter(reusable.items()))
            genre = json.dumps([tag.strip() for tag in original.split(",") if tag.strip()], ensure_ascii=False)
            source = f"https://open.spotify.com/track/{track_id}" if track_id else ""
            note = "Consistent original genre on another row with the same name and matching album or artist metrics."
        elif len(reusable) > 1:
            status = "dataset_genre_conflict"
        elif key in proposals:
            proposal = proposals[key]
            status = "member3_" + proposal["status"]
            if key in corroborated:
                tracks, track_ids, matching_clues = corroborated[key]
                direct_match = row["track_id"] in track_ids if track_ids else row["track_name"] in tracks
                if direct_match or clues & matching_clues:
                    genre, source, note = proposal["genres_json"], proposal["source_url"], proposal["evidence"]
                    method = proposal.get("method", "llm_web")
                else:
                    status = "member3_identity_unconfirmed"
            else:
                source, note = proposal["source_url"], proposal["evidence"]
                method = proposal.get("method", "llm_web")
        else:
            status = "member3_pending"
        output.append(dict(row, **dict(zip(ADDED_FIELDS, (key, genre, status, method, source, note)))))

    totals = Counter(row["genre_status"] for row in output)
    digest = hashlib.sha256(input_path.read_bytes()).hexdigest()
    covered_by_artist = Counter(row["artist_research_key"] for row in output
                                if row["artist_genres_enriched"])
    report = {
        "dataset_handle": DATASET,
        "dataset_version": DATASET_VERSION if digest == DATASET_SHA256 else None,
        "input_filename": input_path.name,
        "input_sha256": digest,
        "track_rows": len(raw_rows),
        "missing_genre_rows_before": len(raw_rows) - totals["original"],
        "artist_groups_with_missing_genre": len(missing),
        "artist_groups_with_reused_genre": len({row["artist_research_key"] for row in output
                                               if row["genre_status"] == "reused_dataset_genre"}),
        "member3_artist_groups": len(queue),
        "member3_supported_artist_groups": sum(row["status"] == "supported" for row in proposals.values()),
        "member3_unresolved_artist_groups": sum(row["status"] == "unresolved" for row in proposals.values()),
        "member3_pending_artist_groups": len(queue) - len(proposals),
        "artist_groups_fully_filled": sum(covered_by_artist[row["artist_key"]] == row["missing_rows"]
                                          for row in queue),
        "missing_genre_rows_after": len(raw_rows) - totals["original"] - sum(covered_by_artist.values()),
        "filled_rows_by_method": dict(sorted(Counter(row["genre_method"] for row in output
                                                     if row["artist_genres_enriched"]).items())),
        "rows_by_status": dict(sorted(totals.items())),
    }
    for row in queue:
        key = row["artist_key"]
        row["filled_rows"] = covered_by_artist[key]
        row["research_status"] = proposals.get(key, {}).get("status", "pending")
    output_dir.mkdir(parents=True, exist_ok=True)
    write_csv(output_dir / "member3_queue.csv", QUEUE_FIELDS + ["filled_rows", "research_status"], queue)
    write_csv(output_dir / "spotify_enriched.csv", fields + ADDED_FIELDS, output)
    (output_dir / "summary.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, help="Raw Spotify CSV. Defaults to a KaggleHub download.")
    parser.add_argument("--output-dir", type=Path, default=Path("outputs"))
    parser.add_argument("--evidence", type=Path, help="Member 3 evidence CSV to apply.")
    args = parser.parse_args()
    input_path = args.input
    if input_path is None:
        try:
            import kagglehub
        except ModuleNotFoundError:
            parser.error("Install requirements.txt or provide --input pointing to the original Kaggle CSV.")
        input_path = Path(kagglehub.dataset_download(f"{DATASET}/versions/{DATASET_VERSION}",
                                                   path=DATASET_FILE))
    run(input_path, args.output_dir, args.evidence)


if __name__ == "__main__":
    main()
