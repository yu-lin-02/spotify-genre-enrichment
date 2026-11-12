# Spotify artist genre enrichment

This repository holds the research, review, and clustering inputs for the Spotify Global Music Dataset project. The consolidated dataset has reviewed genre labels for 8,010 of 8,582 tracks. [Project brief](https://docs.google.com/document/d/1B8ImTz36BaclM0tgBPI0jxTPhBV-Y0bk_A85sVk0Xc8)

## Project documentation

| Document | Use |
| --- | --- |
| [Implementation plan](docs/implementation-plan.md) | Responsibilities, inputs, and deliverables for Members 3–6 |
| [Genre validation handoff](docs/handoffs/genre-validation.md) | Member 3 evidence and instructions for the independent review |
| [Validation results](MEMBER4.md) and [source audit](research/member3_member4_audit.md) | Coverage, model comparison, and source decisions |
| [Genre clustering handoff](docs/handoffs/genre-clustering.md) | Files and regeneration steps for Members 5 and 6 |

## Setup

Use Python 3.11 or later. Run the same commands from the project folder or from a GitHub Codespace. GitHub stores the code and evidence. KaggleHub downloads the CSV to the Python environment’s cache.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Run Member 3’s work

```sh
python enrich.py --evidence research/member3_evidence.csv
```

The script uses `spotify_data clean.csv` from [Kaggle version 1](https://www.kaggle.com/datasets/wardabilal/spotify-global-music-dataset-20092025/versions/1). This is the 8,582-track file used in the team's exploratory analysis. If you already have it, run `python enrich.py --input 'data/spotify_data clean.csv' --evidence research/member3_evidence.csv`.

- `outputs/spotify_enriched.csv` contains all original columns and track rows. `artist_genres_enriched` holds proposed fills as JSON arrays. Use `artist_genres` for rows marked `original`.
- `outputs/member3_queue.csv` lists every named artist group with missing genres, ordered by missing track count, maximum track popularity, and name. `research_status` and `filled_rows` show the progress for each name.
- `outputs/summary.json` records the input checksum and coverage by row, artist group, and method. The [checked-in summary](research/summary.json) records the delivered run.

## Coverage for Kaggle version 1

| Measure | Count |
| --- | ---: |
| Artist-name groups checked | 1,336 |
| Groups with supported genre proposals | 794 |
| Groups without a supported proposal | 542 |
| Track rows missing genre before enrichment | 3,361 |
| Track rows filled with a sourced proposal | 2,613 |
| Track rows still missing a genre | 748 |

Of the 2,613 fills, 1,566 came from LLM-assisted web research, 680 from the historical Spotify catalog, and 367 from MusicBrainz. The unresolved rows include 146 tracks with insufficient identity evidence within a named group and three tracks with no artist name. The source catalogs' coverage and genre vocabularies affect which names receive proposals.

## Member 4 – Genre Enrichment – Validation

Member 4 compared Member 3 proposals with a second LLM, reviewed differences, and filled 160 unresolved groups using their dataset track and album titles. The clustering handoff lists the JASP and Neo4j files and the commands that generate them. [Validation results](MEMBER4.md) · [Clustering handoff](docs/handoffs/genre-clustering.md)

## Evidence and identity matching

The source CSV has track IDs and artist names. A trimmed, Unicode-normalized exact artist name defines a research group, so multiple popularity snapshots can be reviewed together. A group can contain namesakes. A proposed genre is applied to the matching track ID or corroborated track title and to rows with the same name and an album ID or pair of artist metrics in common with those tracks. Rows with unconfirmed identity or missing evidence keep an empty proposed value. The metrics provide a matching clue within this snapshot and can change over time.

Evidence records the research method, source URL, the observed match, and the proposed genres. `llm_web` records source-backed LLM research. `spotify_catalog` records historical artist genres retrieved with an exact Spotify track ID and matching artist credit from a [separate Spotify snapshot](https://www.kaggle.com/datasets/yamaerenay/spotify-dataset-19212020-600k-tracks/versions/1). These older tags may use a different vocabulary. `musicbrainz_catalog` records an exact artist and recording match and positive [MusicBrainz artist genre tags](https://musicbrainz.org/doc/Genre). Source-backed genres are proposals for Member 4’s independent review.

For new web research, supply the artist name and the track examples from the queue. Ask the model to corroborate the credited artist using those tracks, retrieve explicit artist genres, and return the source URL, evidence, and matched track titles. Record uncertain results as `unresolved` with an empty genre field and a reason.

The catalog scripts generate separate evidence files for review. `catalog_evidence.py` joins the historical Spotify reference tables. `musicbrainz_candidates.py` searches recording credits in batches and can resume from its output CSV. Run these commands from this checkout after placing the original CSV in `data/`.

```sh
python catalog_evidence.py --input 'data/spotify_data clean.csv' --output outputs/spotify_catalog.csv
python musicbrainz_candidates.py --queue outputs/member3_queue.csv \
  --output outputs/musicbrainz_candidates.csv --exclude-evidence research/member3_evidence.csv
```

## Connect a local folder to GitHub

The project is already linked to [its private repository](https://github.com/yu-lin-02/spotify-genre-enrichment). To work in a new checkout, sign in using `gh auth login` if needed, then run `gh repo clone yu-lin-02/spotify-genre-enrichment`.

The initial setup from this folder used `git init -b main`, then `gh repo create yu-lin-02/spotify-genre-enrichment --private --source=. --remote=origin`. The project files were staged and committed on `main`, and `git push -u origin main` published the commit. Use `git remote -v` to check the connection. The raw CSV, generated outputs, local virtual environment, and credentials are excluded from Git.
