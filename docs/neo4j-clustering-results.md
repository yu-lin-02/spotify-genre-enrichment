# Neo4j genre clustering

This document records Member 6's graph-based genre clustering and gives teammates a repeatable way to build and inspect the same graph in a local Neo4j Browser.

## What the graph represents

- Each `ArtistProfile` node is one row from `artist_genres_final.csv`: an artist display name and its complete reviewed genre list. Profiles with the same display name but different genre lists remain distinct.
- Each `Genre` node is a reviewed genre label.
- `HAS_GENRE` connects a profile to each of its labels.
- `CO_OCCURS_WITH` connects two genres that appear in the same profile. Its `weight` is the number of profiles containing both genres.
- Louvain detects communities among the genre nodes. The `louvainCommunityId` values are arbitrary group identifiers, not ranks.

These are profile co-occurrences, not track-level or audio-similarity measurements. The 572 tracks without a reviewed final genre do not create profile-genre connections.

## Reproduce the input CSV

The generated `outputs/` directory is ignored by Git. Each teammate must generate or receive the input CSV separately; it is not included in a repository clone.

From the repository root, with the Python environment set up as described in the [README](../README.md#setup), run:

```powershell
python enrich.py --evidence research/member3_evidence.csv
python member4/consolidate.py
python member6/prepare_neo4j_import.py
```

The last command reads `outputs/artist_genres_final.csv` and writes `outputs/neo4j_artist_genres.csv`. It creates one CSV row per profile-genre connection, avoiding JSON embedded inside a CSV field. It also normalizes the two malformed `childrens music""` labels to `childrens music` in this Neo4j import copy only. The consolidated source file remains unchanged.

## Build the graph in Neo4j

Use a separate, empty local database for this project. Install compatible **APOC** and **Graph Data Science (GDS)** plugins for the Neo4j server. Copy `outputs/neo4j_artist_genres.csv` into that database's `Import` folder, open its Neo4j Browser, and select the project database.

Run the following query to import profiles, genres, and `HAS_GENRE` relationships:

```cypher
LOAD CSV WITH HEADERS
FROM 'file:///neo4j_artist_genres.csv' AS row
WITH row
WHERE trim(row.profile_id) <> '' AND trim(row.genre) <> ''

MERGE (profile:ArtistProfile {profileId: toInteger(row.profile_id)})
SET profile.name = row.artist_name

MERGE (genre:Genre {name: trim(row.genre)})
MERGE (profile)-[:HAS_GENRE]->(genre);
```

Verify the import:

```cypher
MATCH (profile:ArtistProfile)
RETURN count(profile) AS profiles;
```

```cypher
MATCH (genre:Genre)
RETURN count(genre) AS genres;
```

```cypher
MATCH (:ArtistProfile)-[relationship:HAS_GENRE]->(:Genre)
RETURN count(relationship) AS profileGenreRelationships;
```

For the recorded input, expect 2,168 profiles, 713 genres, and 5,103 profile-genre relationships.

Create weighted genre co-occurrences:

```cypher
MATCH (genreA:Genre)<-[:HAS_GENRE]-(profile:ArtistProfile)-[:HAS_GENRE]->(genreB:Genre)
WHERE genreA.name < genreB.name
WITH genreA, genreB, count(DISTINCT profile) AS sharedProfiles
MERGE (genreA)-[relationship:CO_OCCURS_WITH]-(genreB)
SET relationship.weight = sharedProfiles;
```

The name comparison makes each unordered genre pair appear once. No edge-weight threshold is applied.

## Project and cluster the genre graph

Create an undirected GDS projection that includes the co-occurrence weights:

```cypher
CALL gds.graph.project(
  'spotifyGenreGraph',
  'Genre',
  {
    CO_OCCURS_WITH: {
      orientation: 'UNDIRECTED',
      properties: 'weight'
    }
  }
)
YIELD graphName, nodeCount, relationshipCount
RETURN graphName, nodeCount, relationshipCount;
```

If Neo4j says the projection already exists, drop only the in-memory GDS projection and recreate it:

```cypher
CALL gds.graph.drop('spotifyGenreGraph', false);
```

This does not delete database nodes or relationships.

Run Louvain in write mode:

```cypher
CALL gds.louvain.write(
  'spotifyGenreGraph',
  {
    relationshipWeightProperty: 'weight',
    writeProperty: 'louvainCommunityId'
  }
)
YIELD communityCount, modularity
RETURN communityCount, modularity;
```

Record the Neo4j server and GDS versions when reproducing. The GDS version for the initial run was not captured; retrieve it with `RETURN gds.version() AS gdsVersion;`. Louvain settings other than the weight and write-property settings above used GDS defaults.

## Inspect and export results

To see community membership and size:

```cypher
MATCH (genre:Genre)
WHERE genre.louvainCommunityId IS NOT NULL
WITH genre.louvainCommunityId AS communityId, collect(genre.name) AS genres
RETURN communityId, size(genres) AS genreCount, genres
ORDER BY genreCount DESC;
```

To export one row per genre, run this query and download the result as CSV from the Browser results panel. Save it as `outputs/neo4j_genre_communities.csv`. If the browser automatically appends `.csv`, avoid ending up with a double `.csv` extension.

```cypher
MATCH (genre:Genre)
WHERE genre.louvainCommunityId IS NOT NULL
RETURN genre.name AS genre,
       genre.louvainCommunityId AS communityId
ORDER BY communityId, genre;
```

For an interactive genre-network view, run the query below and select **Graph** in the Browser results. It shows the 100 strongest co-occurrence relationships for readability; remove `LIMIT 100` to request the full network, which may be visually crowded. The visualization is useful for exploration and presentation, but the limit means it is not the full graph used by Louvain.

```cypher
MATCH (genreA:Genre)-[relationship:CO_OCCURS_WITH]-(genreB:Genre)
WHERE genreA.name < genreB.name
RETURN genreA, relationship, genreB
ORDER BY relationship.weight DESC
LIMIT 100;
```

## Recorded initial run

- **Run date:** 2026-12-01
- **Neo4j Desktop:** 2.2.1
- **Neo4j server:** 2026.10.2
- **Input:** `outputs/neo4j_artist_genres.csv`
- **Profiles:** 2,168
- **Genre nodes:** 713
- **Profile-genre relationships:** 5,103
- **Genre relationships:** `CO_OCCURS_WITH`, weighted by the number of shared profiles
- **Graph projection:** `spotifyGenreGraph` (undirected)
- **Algorithm:** Louvain
- **Relationship weight property:** `weight`
- **Community ID property written:** `louvainCommunityId`
- **Minimum edge-weight threshold:** None; all co-occurrence relationships were included
- **Communities detected:** 87
- **Modularity:** 0.5847498442094561

The initial result is unfiltered. Modularity describes community structure under this graph and configuration; it is not an accuracy score. Browser graph layouts and Louvain community IDs are not meaningful as ranked values. Compare the genres within communities, not the numeric IDs between separate runs.

The JASP input covers 224 genres. Compare the Neo4j and JASP groupings only for labels present in both analyses, once Member 5's final hierarchy is available. The other 489 genres are not in the default JASP input because it uses a five-profile minimum.
