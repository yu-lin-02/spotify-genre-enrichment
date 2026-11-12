# Genre enrichment implementation plan

The project studies relationships between artist following, artist popularity, and track popularity in the Spotify Global Music Dataset (2009–2025). The enrichment work gives the clustering team a better-supported set of artist genres. Spotify track rows can repeat the same artist, so the research and validation units are artist identities.

## Member 3 · Research

1. Download the specified Kaggle dataset through KaggleHub. Record the dataset version, input filename, and SHA-256 checksum. Keep the raw CSV as downloaded.
2. Inspect genre encodings and artist identity fields. Count missing track rows and candidate artists separately. Check for usable genres on other rows for the same artist identity, and record any contradictory values or possible namesakes for review.
3. Build one Member 3 queue for all artist names with missing genres. Prioritize names with the most missing rows, then the highest track popularity, and use artist name to break ties. Include representative tracks to support identity matching.
4. The blueprint proposes LLM-assisted web research for each artist. The delivered first pass combined LLM-assisted web research with Spotify and MusicBrainz catalog matches. The evidence CSV records the method, source URL, identity evidence, proposed genres, and status for each group. A full per-artist LLM pass would use the catalog matches as leads and revisit unresolved groups.
5. Join supported genre suggestions to the matching missing rows in a separate CSV. Keep the original genre column and add provenance for suggestions. Check coverage by artist and track row, and give Member 4 the research file and unresolved cases for review.

## Member 4 validation and consolidation

1. Start from the [Member 3 handoff](HANDOFF.md). Review proposals from both research methods. Use the unresolved entries to continue genre research where the artist and tracks can be corroborated. Flag conflicting or release-specific evidence for review.
2. Ask a second, independent LLM to check artist identity, source support, and genre consistency. Give it the artist name and matching tracks to make an independent assessment before showing the proposed classification. Record model, sources, and verdict for each review.
3. Reconcile disagreements with the source evidence and resolve overlapping IDs before merging submissions. Standardize spelling and list formatting while retaining the original proposed tags and references.
4. Validate the merged dataset against the raw snapshot. Report the artist and row coverage, unresolved cases, and conflicts. Hand off artist-level genre labels and provenance to the hierarchical and graph clustering teams.
