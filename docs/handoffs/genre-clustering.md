# Genre clustering handoff

The consolidated dataset has a genre on **8,010 of 8,582 tracks (93.3%)**. Both clustering inputs use the reviewed labels. [Validation results](../../MEMBER4.md) · [Source audit](../../research/member3_member4_audit.md)

## Choose your input

| Who | File in `outputs/` | What to use |
| --- | --- | --- |
| Member 5 · JASP | `member5_jasp_genre_features.csv` | 224 genre rows. Use `genre` as the row label and the 20 `cooc_*` columns as clustering inputs. |
| Member 6 · Neo4j | `artist_genres_final.csv` -> `neo4j_artist_genres.csv` | 2,168 artist profiles and 713 distinct genre labels. Run `python member6/prepare_neo4j_import.py` to make a flat profile-genre CSV for Neo4j. |
| Both · Track-level checks | `spotify_genres_final.csv` | All 8,582 tracks. Use `artist_genres_final` for the reviewed labels, with `genre_final_source`, `genre_validation`, and `genre_note` for provenance. |

The `genre_tag_counts.csv` file gives profile counts for all 713 genres. The `member5_artist_genre_long.csv` file lists 5,103 profile–genre pairs for lookup. The graph input preserves each complete profile and its label list in one row.

## Generate the files

Use copies shared by the team or generate them locally. To generate them, install the Python dependencies and run these commands from the repo root. The first command downloads the pinned Kaggle input, and the three commands write the CSVs to `outputs/`. [README setup](../../README.md#setup)

```sh
python enrich.py --evidence research/member3_evidence.csv
python member4/consolidate.py
python member4/prepare_member5.py
```

## Member 5 · Hierarchical clustering in JASP

Open `member5_jasp_genre_features.csv` and run hierarchical clustering on the `cooc_*` columns. They describe how often profiles tagged with one genre also carry each common anchor genre. Use popularity, followers, release year, and `reference_broad_family` to interpret the clusters afterward. Record the scaling, distance, linkage, and cut points. Share the dendrogram and the three-level hierarchy, with a short explanation of the clusters.

| Columns | Meaning |
| --- | --- |
| `genre`, `n_artists` | Genre label and number of profiles tagged with that genre |
| `cooc_pop` through `cooc_singer_songwriter` | Share of the genre's profiles that also carry each anchor tag |
| `mean_log10_followers`, `mean_artist_popularity`, `mean_track_popularity` | Average profile metrics, with followers transformed as `log10(followers + 1)` |
| `explicit_share`, `mean_release_year` | Mean profile share of explicit tracks and mean of each profile's median release year |
| `reference_broad_family` | Keyword-based reference for interpreting clusters |

Use `genre` and `reference_broad_family` as nominal fields and the numeric columns as scale fields. The original handoff suggested exploring 6–10 broad clusters and 20–30 subcategories as initial cuts, with individual genre labels at the third level.

The default table includes genres found in at least five profiles. The other 489 genres remain in the artist-level table. To explore a lower threshold, regenerate the JASP file with `python member4/prepare_member5.py --min-artists 3` and record the threshold used.

## Member 6 · Graph clustering in Neo4j

Treat each row in `artist_genres_final.csv` as one profile, defined by its artist name and complete genre list. Run `python member6/prepare_neo4j_import.py` to produce the flat CSV used for import. Create a node for each genre and connect two genres when they occur in the same profile. Use the number of profiles they share as the edge weight. Keep profile rows distinct even when display names match. Share the graph, community assignments, settings, and a useful graph visualization. Compare the results with JASP on the genres that both analyses cover. See the [Neo4j reproducibility guide and initial results](../neo4j-clustering-results.md) and [profile and identity notes](../../research/member3_member4_audit.md#clustering-inputs).

## Coverage and provenance

The track-level file includes 572 rows with missing final genres. The clustering inputs use rows with reviewed labels. Soundtrack or video game music accounts for 100 of the 175 new Member 4 track fills, which is relevant when interpreting large clusters.
