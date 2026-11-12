"""Build Member 4's artist-level review of Member 3's genre evidence.

Inputs (all in the repository):
  research/member3_evidence.csv   Member 3 proposals and unresolved groups
  member4/blind_assessment.csv    reviewer's blind broad-genre assessment
  member4/decisions.py            adjudication of conflicts and Member 4 fills
  member4/fill_corroboration.csv  dataset track and album titles supporting each fill

Output:
  member4/member4_review.csv      one row per Member 3 artist group with verdict and final genres
  member4/review_summary.json     counts by verdict, method and final source
"""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from decisions import MEMBER4_FILLS, REVIEW_DECISIONS
from genre_families import family_set, normalise_family_list
from standardise import clean_list, to_json

REVIEWER_MODEL = "Claude Opus 5.5 (Anthropic)"
MEMBER3_LLM_WEB_MODEL = "OpenAI Codex (GPT-6-based, exact model ID not recorded)"
FIELDS = [
    "artist_key", "artist_name", "member3_status", "member3_method", "member3_genres_json",
    "member3_source_url", "reviewer_model", "blind_families", "blind_confidence",
    "member3_families", "family_overlap", "verdict", "final_genres_json", "final_source",
    "review_note",
]


def load_blind(path):
    blind = {}
    with path.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            blind[row["artist_key"]] = (normalise_family_list(row["families"]), row["confidence"])
    return blind


def load_corroboration(path):
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as stream:
        return {r["artist_key"]: f"{r['example_tracks']} (album: {r['albums']})" for r in csv.DictReader(stream)}


def review(evidence_path, blind_path, corroboration_path):
    with evidence_path.open(encoding="utf-8", newline="") as stream:
        evidence = list(csv.DictReader(stream))
    names = {row["artist_name"] for row in evidence}
    unknown = (set(REVIEW_DECISIONS) | set(MEMBER4_FILLS)) - names
    if unknown:
        raise ValueError(f"Decisions refer to artists outside the evidence file: {sorted(unknown)}")
    blind = load_blind(blind_path)
    corroboration = load_corroboration(corroboration_path)
    out = []
    for row in evidence:
        name, key = row["artist_name"], row["artist_key"]
        proposed = clean_list(json.loads(row["genres_json"] or "[]"))
        bfam, conf = blind.get(key, (set(), ""))
        pfam = family_set(proposed)
        overlap = sorted(bfam & pfam)
        rec = dict(
            artist_key=key, artist_name=name, member3_status=row["status"],
            member3_method=row["method"], member3_genres_json=row["genres_json"],
            member3_source_url=row["source_url"], reviewer_model=REVIEWER_MODEL,
            blind_families=",".join(sorted(bfam)), blind_confidence=conf,
            member3_families=",".join(sorted(pfam)), family_overlap=",".join(overlap),
        )
        if row["status"] == "supported":
            if name in REVIEW_DECISIONS:
                verdict, revised, note = REVIEW_DECISIONS[name]
                if verdict == "accept":
                    final, source = proposed, "member3"
                    verdict = "accept_after_review"
                elif verdict == "revise":
                    final, source = clean_list(revised), "member4_revised"
                else:
                    final, source, verdict = [], "", "reject_needs_review"
            elif bfam and overlap:
                verdict, final, source = "agree", proposed, "member3"
                note = "Blind assessment and Member 3 proposal share a broad genre family."
            elif bfam:
                raise ValueError(f"Unadjudicated conflict for {name}: blind {bfam} vs {pfam}")
            else:
                verdict, final, source = "source_only", proposed, "member3"
                note = ("Reviewer could not identify the artist independently; accepted on "
                        f"{row['method']} identity evidence (exact track or recording match).")
        else:
            if name in MEMBER4_FILLS:
                if key not in corroboration:
                    raise ValueError(f"No dataset tracks recorded for Member 4 fill {name}")
                verdict, final, source = "member4_fill", clean_list(MEMBER4_FILLS[name]), "member4"
                note = "Identified from dataset tracks: " + corroboration[key]
            else:
                verdict, final, source = "still_unresolved", [], ""
                note = row["evidence"] or "No supported genre evidence."
        rec.update(verdict=verdict, final_genres_json=to_json(final), final_source=source,
                   review_note=note)
        out.append(rec)
    return out


def main():
    here = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--evidence", type=Path, default=here.parent / "research" / "member3_evidence.csv")
    parser.add_argument("--blind", type=Path, default=here / "blind_assessment.csv")
    parser.add_argument("--corroboration", type=Path, default=here / "fill_corroboration.csv")
    parser.add_argument("--output", type=Path, default=here / "member4_review.csv")
    args = parser.parse_args()
    rows = review(args.evidence, args.blind, args.corroboration)
    with args.output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    supported = [r for r in rows if r["member3_status"] == "supported"]
    blind_comparison = {}
    for name, proposals in (("all_supported", supported),
                            ("llm_web", [r for r in supported if r["member3_method"] == "llm_web"])):
        identified = sum(bool(r["blind_families"]) for r in proposals)
        overlap = sum(bool(r["family_overlap"]) for r in proposals)
        blind_comparison[name] = {
            "proposals": len(proposals),
            "with_blind_assessment": identified,
            "with_family_overlap": overlap,
            "overlap_rate_among_assessed": round(overlap / identified, 4) if identified else None,
        }
    summary = {
        "reviewer_model": REVIEWER_MODEL,
        "member3_llm_web_model": MEMBER3_LLM_WEB_MODEL,
        "blind_family_comparison": blind_comparison,
        "artist_groups": len(rows),
        "by_verdict": dict(Counter(r["verdict"] for r in rows).most_common()),
        "by_member3_method_and_verdict": {
            f"{m}|{v}": n for (m, v), n in sorted(Counter((r["member3_method"], r["verdict"]) for r in rows).items())},
        "groups_with_final_genres": sum(bool(r["final_genres_json"]) for r in rows),
        "distinct_final_tags": len({t for r in rows for t in json.loads(r["final_genres_json"] or "[]")}),
    }
    (args.output.parent / "review_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
