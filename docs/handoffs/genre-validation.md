# Genre validation handoff

Member 3 handed off 794 artist-name groups with sourced proposals, covering 2,613 track rows. Of those groups, 168 came from LLM-assisted web research and 626 from historical Spotify or MusicBrainz matches. Another 542 groups had no supported proposal at the handoff.

## Inputs and review

- Start with the [Member 3 evidence CSV](../../research/member3_evidence.csv). Filter `status` to `unresolved` for groups that need further research.
- Use the [Member 3 run instructions](../../README.md#run-member-3s-work) to generate `outputs/spotify_enriched.csv` and the artist queue from the pinned Kaggle file.
- Use a second LLM to assess artist identities and broad genre families before showing it the proposals. Record disagreements, add supporting evidence where available, and standardize the agreed labels. [Validation plan](../implementation-plan.md#member-4-validation-and-consolidation)

## Completed review

The validation report and source audit document the consolidated result and remaining gaps. Members 5 and 6 can use the clustering handoff for their input files. [Validation results](../../MEMBER4.md) · [Source audit](../../research/member3_member4_audit.md) · [Clustering handoff](genre-clustering.md)
