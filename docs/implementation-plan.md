# Genre enrichment and clustering plan

The project studies relationships between artist following, artist popularity, and track popularity in the Spotify Global Music Dataset (2009–2025). Genre enrichment supplies artist-level labels for the two clustering workstreams. The reproducible input is `spotify_data clean.csv` from Kaggle version 1. [Project brief](https://docs.google.com/document/d/1B8ImTz36BaclM0tgBPI0jxTPhBV-Y0bk_A85sVk0Xc8) · [Kaggle dataset](https://www.kaggle.com/datasets/wardabilal/spotify-global-music-dataset-20092025)

| Workstream | Input | Deliverable |
| --- | --- | --- |
| Member 3 · Genre research | Original Kaggle CSV | Genre proposals, source evidence, and unresolved groups |
| Member 4 · Validation and consolidation | Member 3 proposals and track examples | Independent review, consolidated labels, and clustering inputs |
| Member 5 · Hierarchical clustering | `member5_jasp_genre_features.csv` | JASP dendrogram, three-level genre hierarchy, and cluster interpretation |
| Member 6 · Graph clustering | `artist_genres_final.csv` | Neo4j genre graph, detected communities, and interpretation |

## Member 3 research

1. Pin the Kaggle version and record the input filename and SHA-256. Keep a copy of the original CSV.
2. Count missing values by track row and artist-name group. Record track examples for identity checks and prioritize groups by missing track count, then track popularity.
3. Research the groups and record the method, matched tracks, sources, proposed genres, and status. The delivered first pass used LLM-assisted web research and Spotify and MusicBrainz catalog matches. The project brief proposes an LLM research pass for each artist.
4. Join proposals to corroborated rows in a separate CSV, keep the original values, and report coverage. [Member 3 handoff to Member 4](handoffs/genre-validation.md)

## Member 4 validation and consolidation

1. Give an independent LLM the artist name and example tracks for a blind assessment. Compare the assessment with the proposed labels and their sources afterward.
2. Resolve differences where the evidence supports a decision. Research unresolved groups where track and album credits support the artist match.
3. Standardize label spelling and formatting, retain the original and proposed values, and verify row counts and coverage against the original CSV. [Validation results](../MEMBER4.md) · [Source audit](../research/member3_member4_audit.md)

## Members 5 and 6 clustering

Build the JASP hierarchy and the Neo4j genre communities from the consolidated labels. Record the genre selection, clustering settings, and treatment of rare genres. Compare groupings on the genres common to both analyses and describe where they differ. [Clustering handoff and file guide](handoffs/genre-clustering.md)
