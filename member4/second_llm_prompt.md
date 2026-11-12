# Prompt for an independent second-LLM check

Use this with ChatGPT or Gemini to cross-check a sample of `member4_review.csv` (for example
50 random artists with a verdict other than `still_unresolved`). Paste one batch of up to
25 artists at a time. Step 1 is answered before the proposed genres are shown, so the model
judges independently.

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
<artist name> — proposed: <final_genres_json> — source: <member3_source_url>
...
```

---

Record the model name, date, and both tables. Agreement rate = AGREE / (AGREE + REVISE +
REJECT) among artists the model identified.
