# Member 4 – Genre Enrichment – Validation

**Project:** Spotify Global Music Dataset (2009–2025) · **Next:** [Member 5 – Hierarchical Clustering – JASP](HANDOFF_MEMBER5.md)

Member 4 checked every Member 3 genre proposal with a second LLM, filled unresolved groups
that could be identified from their dataset tracks, standardised the genre labels, and
merged the validated genres into the track-level dataset for Member 5 (hierarchical
clustering, JASP) and Member 6 (graph clustering, Neo4j).

## Results

Input: `spotify_data clean.csv`, Kaggle version 1, SHA-256 `68fa9917…` (same file and
checksum as Member 3; Member 3's `summary.json` reproduces exactly).

**Track rows (8,582)**

| | Rows | Share |
|---|---:|---:|
| Original genre in the dataset | 5,221 | 60.8% |
| Filled by Member 3, kept after review | 2,581 | |
| Filled by Member 3, corrected by Member 4 | 29 | |
| New Member 4 fills | 175 | |
| **Rows with a genre after Member 4** | **8,006** | **93.3%** |
| Still missing | 576 | 6.7% |

Still missing: 424 rows of unresolved artists, 146 rows Member 3 marked
identity-unconfirmed, 3 rows from rejected proposals, 3 rows without an artist name.

**Artist groups (1,336 that had missing genres)**

| Verdict | Groups | Final genres |
|---|---:|---|
| `agree` – blind review and proposal share a broad genre family | 689 | Member 3 tags |
| `source_only` – reviewer could not identify the artist; exact catalog/web match accepted | 49 | Member 3 tags |
| `accept_after_review` – conflict checked, Member 3 upheld | 38 | Member 3 tags |
| `revise` – conflict checked, tags corrected or completed | 15 | Member 4 tags |
| `reject_needs_review` – likely namesake; fill removed | 3 | blank |
| `member4_fill` – unresolved group identified from its dataset tracks | 160 | Member 4 tags |
| `still_unresolved` | 382 | blank |

All 794 Member 3 proposals were reviewed: 791 kept (15 corrected), 3 removed. Member 4
filled 160 of the 542 unresolved groups.

## Method

1. **Blind assessment.** The reviewer (Claude Opus 5.5, Anthropic) saw only each artist
   name and up to three example tracks and wrote broad genre families before reading
   Member 3's genres ([`member4/blind_assessment.csv`](member4/blind_assessment.csv)).
   831 of 1,336 artists were identified.
2. **Comparison.** Proposed tags were mapped to broad families
   ([`genre_families.py`](member4/genre_families.py)). A shared family counts as
   agreement, because catalog tags are finer than the blind families (`dance pop` vs `pop`).
3. **Adjudication.** Every conflict has a written decision and reason in
   [`decisions.py`](member4/decisions.py). The build script stops if a conflict is left
   unadjudicated.
4. **Unresolved groups.** Fills were made only where the dataset's own track and album
   titles identify the artist (for example Koji Kondo – *Super Mario Bros: Theme*; Dave
   Porter – *Breaking Bad Main Title Theme*). The supporting titles are stored in
   [`fill_corroboration.csv`](member4/fill_corroboration.csv) and in each review note.
   Groups whose only evidence is a sped-up, slowed or cover upload, or a single
   unidentifiable track, were left unresolved.
5. **Standardisation.** Tags are lowercased, de-duplicated and spelling variants unified
   (`dance-pop` → `dance pop`, `rnb` → `r&b`, …) in [`standardise.py`](member4/standardise.py).
   Original dataset genres (comma-separated text) are converted to the same list format.
   Member 3's original tags are kept in `member3_genres_json`, and the dataset's
   `artist_genres` column is never changed.
6. **Checks on the output.** Same 8,582 rows in the same order, unique track IDs, all 15
   original columns byte-identical to the raw file, no fill over an existing genre.

## Files

| File | Contents |
|---|---|
| [`member4/member4_review.csv`](member4/member4_review.csv) | One row per artist group: Member 3 proposal, blind families, verdict, final genres, source, note |
| [`member4/review_summary.json`](member4/review_summary.json) | Counts by verdict and method |
| [`member4/fill_corroboration.csv`](member4/fill_corroboration.csv) | Dataset tracks and albums supporting each Member 4 fill |
| [`member4/second_llm_prompt.md`](member4/second_llm_prompt.md) | Prompt for re-running the check with another model |
| `outputs/spotify_genres_final.csv` | Generated: all original columns + `artist_genres_final`, `genre_final_source`, `genre_validation`, `genre_note` |
| `outputs/artist_genres_final.csv` | Generated: one row per artist with final genres (input for Members 5 and 6) |
| `outputs/genre_tag_counts.csv` | Generated: number of artists per tag |
| `outputs/member4_summary.json` | Generated: row-level coverage |
| `outputs/member5_jasp_genre_features.csv` | Generated: 224 genres × numeric features, ready for JASP hierarchical clustering |
| `outputs/member5_artist_genre_long.csv` | Generated: one row per artist and genre tag (Members 5 and 6) |
| `outputs/member5_summary.json` | Generated: counts for the Member 5 tables |

## Run

Place `spotify_data clean.csv` (Kaggle version 1) in `data/`, then:

```bash
python enrich.py --input 'data/spotify_data clean.csv' --evidence research/member3_evidence.csv
python member4/build_review.py      # only needed after editing decisions or blind file
python member4/consolidate.py
python member4/prepare_member5.py
```

## Caveats for the report

- **Independence.** The plan asks for a second, independent LLM. Member 3's model is not
  recorded. If Member 3 used Claude, re-run a sample with ChatGPT or Gemini using
  [`second_llm_prompt.md`](member4/second_llm_prompt.md) and report the agreement rate.
- **Sources.** Conflicts were judged against Member 3's written evidence and the dataset
  tracks; source URLs were not reopened one by one.
- **Broad-family agreement is lenient.** It confirms the artist is in the right part of the
  genre space, not that every fine tag is right. MusicBrainz tags can include community
  votes such as `country` for Benson Boone.
- **Mixed vocabularies.** Tags come from the original Spotify genres, historical Spotify
  genres, MusicBrainz and web sources (710 distinct tags in the final dataset).
  Standardisation fixes spelling only; grouping tags into broader categories is Member 5's
  hierarchical clustering task.
- **Soundtrack weight.** Many filled artists are film, TV and game composers, so
  `soundtrack` and `video game music` are large categories in the enriched data.
