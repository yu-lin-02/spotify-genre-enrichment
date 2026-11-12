# Handoff: Member 4 → Member 5

**Project:** Spotify Global Music Dataset (2009–2025)
**From:** Member 4 – Genre Enrichment – Validation
**To:** Member 5 – Hierarchical Clustering – JASP (also useful for Member 6 – Graph-Based Clustering – Neo4j)

The genre column is enriched, reviewed and standardised. 8,010 of 8,582 tracks (93.3%)
now have a genre, and every value records where it came from. Your task from the project
brief is to organise the genres into a three-level hierarchy (broad genre → subcategory →
specific genre) with hierarchical clustering in JASP and a dendrogram.

## Files for you

All files are in `outputs/` after running the commands in [MEMBER4.md](MEMBER4.md#run),
and are shared with the team directly (they are not stored in Git).

| File | Rows | Use |
|---|---:|---|
| `member5_jasp_genre_features.csv` | 224 genres | **Open this in JASP.** One row per genre used by at least 5 artist profiles |
| `member5_artist_genre_long.csv` | 5,103 | One row per artist profile and genre tag |
| `genre_tag_counts.csv` | 713 | All distinct genres with the number of artist profiles |
| `artist_genres_final.csv` | 2,168 | One row per artist name and final genre list |
| `spotify_genres_final.csv` | 8,582 | 15 original columns, six Member 3 columns, four final genre columns |

### Columns in `member5_jasp_genre_features.csv`

| Column | Meaning |
|---|---|
| `genre` | Genre label (row name; nominal) |
| `n_artists` | Artist profiles tagged with this genre. A profile is one display name and final genre list |
| `cooc_pop` … `cooc_singer_songwriter` (20 columns) | Share of this genre's artists that are also tagged with each of the 20 most common genres (0–1). Example: `cooc_pop` = 0.62 for `dance pop` means 62% of dance-pop artists are also tagged pop |
| `mean_log10_followers` | Mean of log10(followers + 1) across the genre's artists |
| `mean_artist_popularity` | Mean artist popularity (0–100) |
| `mean_track_popularity` | Mean of each artist's average track popularity |
| `explicit_share` | Share of the genre's tracks marked explicit, averaged over artists |
| `mean_release_year` | Mean of each artist's median album release year |
| `reference_broad_family` | Member 4's keyword-based broad family. **Do not cluster on it**; use it only to label or check your top-level clusters |

The 20 anchor genres for the co-occurrence columns are: pop, soundtrack, dance pop, hip hop,
country, rock, pop rock, pop rap, r&b, indie pop, post-teen pop, electropop, rap, trap,
indie rock, alternative rock, edm, electronic, modern rock, singer-songwriter.

## Suggested JASP set-up

1. Open JASP and load `member5_jasp_genre_features.csv`. Check that `genre` and
   `reference_broad_family` are nominal and all other columns are scale.
2. Enable the **Machine Learning** module, then choose **Clustering → Hierarchical**.
3. **Variables:** the 20 `cooc_…` columns. These describe how genres relate to each
   other, which is what the hierarchy should reflect. Adding the popularity, follower,
   explicit and year columns would group genres by commercial profile instead of
   musical relationship; use those columns to describe the clusters afterwards.
4. Keep variable scaling (z-scores) switched on.
5. Choose a linkage method (average or Ward's are common choices) and a distance measure,
   and record your choice in the report.
6. Switch on the dendrogram plot.
7. Build the three levels by cutting the tree at three heights, for example:
   - **Level 1 – broad genres:** about 6–10 clusters
   - **Level 2 – subcategories:** about 20–30 clusters
   - **Level 3 – specific genres:** the individual genre labels (the 224 rows)

   Run the analysis with a fixed number of clusters for Level 1 and again for Level 2,
   and use **Add Predicted Clusters to Data** each time to save the cluster columns.
8. Name each cluster from its member genres, and check Level 1 against
   `reference_broad_family`.

Rarer genres (489 genres with fewer than 5 artist profiles) are left out of the JASP table because
their co-occurrence shares are unreliable. After clustering, assign each to the Level 2
cluster of the common genre it most often appears with (use `member5_artist_genre_long.csv`),
or rebuild the table with a lower threshold:

```bash
python member4/prepare_member5.py --min-artists 3
```

## Things to know about the genre data

- **Sources differ.** Of 5,103 profile–genre pairs, 2,305 come from the original dataset,
  2,527 from retained Member 3 proposals, and 271 from new or revised proposals. See
  `genre_source` in the long table.
- **Labels are standardised in spelling only** (`dance-pop` → `dance pop`, `rnb` → `r&b`).
  Merging related labels (for example the many R&B variants) is the purpose of your
  clustering.
- **Soundtrack music is common.** The `soundtrack` tag covers 175 profiles. Soundtrack
  or video game music appears in 100 of Member 4's 175 new track fills.
- **572 tracks still have no genre.** This includes 424 from unresolved groups, 145 with
  unconfirmed identities within groups, and three without an artist name.
- **Profile counts differ from artist counts.** Spotify credits show Central Cee and
  Ghostemane each have two genre lists for the same artist. The two Emilios are different
  artists. The tables use name and genre list to retain these distinctions. See the
  [identity findings](research/member3_member4_audit.md#clustering-inputs).
