# Prompt for an independent second-LLM check

For an optional replication, use a model independent of the research and review being
compared. Sample Member 3 rows with `member3_status=supported` in `member4_review.csv`.
Record the selection method and send batches of up to 25 artists. Ask for Step 1 before
showing the proposals. Match results by `artist_key` if names are ambiguous.

---

**Step 1 (send first):**

You are checking genre labels for a Spotify dataset. For each artist below I give the artist
name and example track titles. Without looking anything up yet, say whether you can identify
the artist from these tracks (yes / probably / no) and list their main genres (1–3 broad
genres such as pop, hip hop, r&b, rock, electronic, folk, country, latin, soundtrack, jazz,
classical). Answer as a table: artist | identified | genres.

```
<artist name> — <track 1>; <track 2>; <track 3>
...
```

**Step 2 (send after Step 1 is answered):**

Here are the genres another researcher proposed, with their source. For each artist, give a
verdict: AGREE (proposal fits), REVISE (give corrected genres) or REJECT (wrong artist or
unsupported), with a one-line reason. Use a source URL where you checked one. Answer as a
table: artist | verdict | corrected genres | reason | source.

```
<artist name> — proposed: <member3_genres_json> — source: <member3_source_url>
...
```

---

Record the model name, date, and both tables. Report AGREE / (AGREE + REVISE + REJECT)
among artists the model identified, with the numerator and denominator. For an audit of
the final consolidated tags, use the sources attached to the final decision or identify
the evidence as track and album titles alone.
