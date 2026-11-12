# Member 4 – Genre Enrichment – Validation

**Project:** Spotify Global Music Dataset (2009–2025) · **Next:** [Clustering handoff for Members 5 and 6](docs/handoffs/genre-clustering.md)

Member 4 compared the Member 3 proposals with a blind LLM assessment where available,
adjudicated differences, and filled additional groups using the dataset's track and album
titles. The results below include the [follow-up source audit](research/member3_member4_audit.md).

## Results

Both stages use `spotify_data clean.csv`, Kaggle version 1, SHA-256 `68fa9917…`.
Member 3's summary reproduces exactly.

**Track rows (8,582)**

| | Rows | Share |
|---|---:|---:|
| Original genre in the dataset | 5,221 | 60.8% |
| Member 3 proposals retained on track rows | 2,575 | |
| Revised track rows, including one newly corroborated identity | 39 | |
| New Member 4 fills | 175 | |
| **Rows with a genre after review and follow-up** | **8,010** | **93.3%** |
| Still missing | 572 | 6.7% |

The remaining missing genres are on 424 rows in unresolved groups, 145 rows with an
unconfirmed artist identity within a group, and three rows without an artist name.

**Artist groups (1,336 that had missing genres)**

| Verdict | Groups | Final genres |
|---|---:|---|
| `agree` – shared broad family, accepted without adjudication | 688 | Member 3 tags |
| `source_only` – reviewer could not identify the artist; exact catalog/web match accepted | 49 | Member 3 tags |
| `accept_after_review` – conflict checked, Member 3 upheld | 38 | Member 3 tags |
| `revise` – evidence checked, tags corrected or completed | 19 | Revised tags |
| `member4_fill` – unresolved group identified from its dataset tracks | 160 | Member 4 tags |
| `still_unresolved` | 382 | blank |

The final comparison retains 775 of the 794 supported proposals as submitted and revises
19. Member 4 filled 160 of the 542 unresolved groups. The audit records the original PR
counts and the changes made after reopening sources.

## Method

1. **Blind assessment.** The reviewer (Claude Opus 5.5, Anthropic) saw only each artist
   name and up to three example tracks and wrote broad genre families before reading
   Member 3's genres ([`member4/blind_assessment.csv`](member4/blind_assessment.csv)).
   831 of 1,336 artists were identified.
2. **Comparison.** Proposed tags were mapped to broad families
   ([`genre_families.py`](member4/genre_families.py)). Among supported proposals with a
   blind assessment, 698 of 745 shared at least one family (93.7%). The LLM-assisted
   subset had overlap on 135 of 140 assessed proposals (96.4%). The 49 source-only
   cases are outside those denominators. The overlap metric measures family-level fit.
3. **Adjudication.** Every conflict has a written decision and reason in
   [`decisions.py`](member4/decisions.py). The build script stops if a conflict is left
   unadjudicated.
4. **Unresolved groups.** Fills were made where the dataset's own track and album
   titles identify the artist (for example Koji Kondo – *Super Mario Bros: Theme*; Dave
   Porter – *Breaking Bad Main Title Theme*). The supporting titles are stored in
   [`fill_corroboration.csv`](member4/fill_corroboration.csv) and in each review note.
   Consolidation requires a recorded title and album match for each of those fills.
   Groups whose only evidence is a sped-up, slowed or cover upload, or a single
   unidentifiable track, were left unresolved.
5. **Standardisation.** Tags are lowercased, de-duplicated and spelling variants unified
   (`dance-pop` → `dance pop`, `rnb` → `r&b`, …) in [`standardise.py`](member4/standardise.py).
   Original dataset genres (comma-separated text) are converted to the same list format.
   Member 3's original tags are kept in `member3_genres_json`, and the dataset's
   `artist_genres` column is never changed.
6. **Checks on the output.** All 8,582 track IDs are unique. Row order, all 15 original
   column values, and the six Member 3 provenance columns match the earlier outputs.

## Files

| File | Contents |
|---|---|
| [`member4/member4_review.csv`](member4/member4_review.csv) | One row per artist group: Member 3 proposal, blind families, verdict, final genres, source, note |
| [`member4/review_summary.json`](member4/review_summary.json) | Counts by verdict and method |
| [`member4/fill_corroboration.csv`](member4/fill_corroboration.csv) | Dataset tracks and albums supporting each Member 4 fill |
| [`member4/second_llm_prompt.md`](member4/second_llm_prompt.md) | Prompt for re-running the check with another model |
| `outputs/spotify_genres_final.csv` | Generated: 15 original columns, six Member 3 columns, and four final genre columns |
| `outputs/artist_genres_final.csv` | Generated: one row per artist name and genre list (input for Members 5 and 6) |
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

- **Independence.** Member 3 used OpenAI Codex for LLM-assisted web research. Member 4
  reports Anthropic Claude Opus 5.5. The provider difference resolves the conditional
  rerun in PR #1. The exact Member 3 model ID was unavailable.
- **Sources.** The follow-up checked Member 3's evidence for all 56 adjudicated proposals
  in PR #1 and reviewed Benson Boone's flagged tag. The 160 new Member 4 groups use
  track and album titles as corroboration. Their genre labels have that evidence scope.
- **Broad-family agreement is lenient.** It measures at least one shared family. A
  positive result can coexist with unsupported individual tags.
- **Mixed vocabularies.** Tags come from the original Spotify genres, historical Spotify
  genres, MusicBrainz and web sources (713 distinct tags in the final dataset).
  Standardisation fixes spelling only; grouping tags into broader categories is Member 5's
  hierarchical clustering task.
- **Soundtrack weight.** Film, TV and game titles were easier to identify. Soundtrack or
  video game music appears in 100 of Member 4's 175 newly filled rows.
