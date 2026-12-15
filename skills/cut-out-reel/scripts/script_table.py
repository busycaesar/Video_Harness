#!/usr/bin/env python3
"""Number every sentence of a transcript so a person can pick a reel by row or by topic, and
turn their picks into reel ranges with exact lengths.

    python3 scripts/script_table.py WORK/transcript.json --sections sections.json --out full-script.md
    python3 scripts/script_table.py WORK/transcript.json --sections sections.json --rows rows.json \
        --out full-script.md
    python3 scripts/script_table.py WORK/transcript.json --sections sections.json --rows rows.json \
        --picks picks.json --speed 1.25 --ranges-out ranges.json

sections.json: [[0, "Intro"], [31.2, "Monitors"], ...]   (source time where each topic, section or
               goal starts; rows never cross a section start)

rows.json (optional, written by the agent after reading the automatic table): one entry per row,
in source order, each a complete sentence:
    [{"first": "So guys uh I have", "role": "Intro (video)",
      "text": "So, guys, uh, I have been waiting to make this desk setup for you ..."},
     {"first": "and on the side", "role": "Intro"},
     {"first": "which comes handy", "role": "Detail"}, ...]
  "first" is the row's first words as transcribed (punctuation and case don't matter); the row runs
  to the next row's start. "role" is "Intro" for a line that introduces its topic, "Detail" for
  more about it, or anything else ("Intro (video)", "Outro", "Restart (always cut)"). "text" is
  optional: what to show, with fixed names and [?guesses]; by default the transcribed words.
  "section" is optional: the sections.json label the row belongs to, when its time says otherwise.
  Without rows.json, rows end at sentence punctuation and the first row of each section is
  "Intro", the rest "Detail": check them, because transcripts mispunctuate.

picks.json, either by row:
    {"1": null, "30": "says trying to get a bit deeper into it", ...}
  null keeps the whole row; a phrase keeps only those exact words of the row (use it to drop a
  dangling clause so the kept line sounds finished);
or by topic:
    {"topics": [1, 3, 4], "intro_only": true, "rows": {"27": "this one is M5 Pro"}, "drop": [12]}
  topics are the numbers of the topic list; intro_only keeps only rows whose role starts with
  "Intro" or "Outro"; "rows" adds rows or replaces a row with a phrase; "drop" removes rows.

The table lists every row with its number, start time, words, length at --speed and role.
--picks prints the kept words per row and section with their lengths and writes the merged source
ranges for reel.json. Standard library only.
"""
import argparse, json, re, sys


def mmss(t):
    return "%d:%04.1f" % (int(t // 60), t % 60)


def clean(s):
    return re.sub(r"[^\w']", "", s.lower())


def section_of(starts, t, slack=0.01):
    return max([i for i, s in enumerate(starts) if t >= s - slack] or [0])


def auto_rows(words, starts):
    """Rows end at sentence punctuation (or after 40 words), never across a section start."""
    groups = {}
    for i, w in enumerate(words):
        groups.setdefault(section_of(starts, w["start"]), []).append(i)
    rows = []  # (section index, [word indices], role, text or None)
    for k in sorted(groups):
        ids, cur = groups[k], []
        for j, i in enumerate(ids):
            cur.append(i)
            if j + 1 == len(ids) or words[i]["w"][-1:] in ".?!" or len(cur) >= 40:
                rows.append((k, cur, "Detail" if any(r[0] == k for r in rows) else "Intro", None))
                cur = []
    return rows


def given_rows(words, starts, labels, spec):
    toks = [clean(w["w"]) for w in words]
    pos, at = 0, []
    for n, r in enumerate(spec, 1):
        f = [clean(x) for x in r["first"].split() if clean(x)]
        for i in range(pos, len(toks)):
            if toks[i:i + len(f)] == f:
                at.append(i)
                pos = i + 1
                break
        else:
            sys.exit(f"rows.json row {n}: \"{r['first']}\" not found after word {pos} "
                     f"({' '.join(w['w'] for w in words[pos:pos + 12])} ...)")
    if at and at[0] > 0:
        print(f"note: {at[0]} words before the first row are not in any row", file=sys.stderr)
    at.append(len(words))
    rows = []
    for n, r in enumerate(spec):
        ids = list(range(at[n], at[n + 1]))
        if not ids:
            sys.exit(f"rows.json row {n + 1} is empty")
        if r.get("section"):
            if r["section"] not in labels:
                sys.exit(f"rows.json row {n + 1}: section \"{r['section']}\" is not in sections.json")
            k = labels.index(r["section"])
        else:  # section starts are rough, and a row may open with a stray "and": most words decide
            votes = [section_of(starts, words[i]["start"]) for i in ids]
            k = max(sorted(set(votes)), key=votes.count)
        rows.append((k, ids, r.get("role", "Detail"), r.get("text")))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("transcript")
    ap.add_argument("--sections", help="JSON list of [start_seconds, label]")
    ap.add_argument("--rows", help="JSON list of {first, role, text} rows written by the agent")
    ap.add_argument("--speed", type=float, default=1.25)
    ap.add_argument("--out", help="write the topic list and numbered table (markdown) here")
    ap.add_argument("--picks", help="JSON: {row: null | phrase} or {topics, intro_only, rows, drop}")
    ap.add_argument("--ranges-out", help="write the merged source ranges here")
    a = ap.parse_args()
    words = json.load(open(a.transcript, encoding="utf-8"))["words"]
    sections = json.load(open(a.sections, encoding="utf-8")) if a.sections else [[0, "Transcript"]]
    sections = sorted((float(t), label) for t, label in sections)
    starts = [t for t, _ in sections]
    rows = (given_rows(words, starts, [l for _, l in sections], json.load(open(a.rows, encoding="utf-8"))) if a.rows
            else auto_rows(words, starts))
    dur = lambda ids: (words[ids[-1]]["end"] - words[ids[0]]["start"]) / a.speed
    is_intro = lambda role: role.lower().startswith(("intro", "outro"))
    shown = lambda r: r[3] or " ".join(words[i]["w"] for i in r[1])

    if a.out:
        out = [f"# Full script\n\n\"Reel\" is the row's length at {a.speed:g}x. \"Role\": Intro introduces "
               "the topic, Detail adds to it.\n", "## Topics\n", "| # | Topic | Starts | Intro rows | All rows |",
               "|---|---|---|---|---|"]
        for k, (t, label) in enumerate(sections):
            mine = [r for r in rows if r[0] == k]
            out.append(f"| {k + 1} | {label} | {mmss(t)} | {sum(dur(r[1]) for r in mine if is_intro(r[2])):.1f}s "
                       f"| {sum(dur(r[1]) for r in mine):.1f}s |" if mine else f"| {k + 1} | {label} | {mmss(t)} | no rows | |")
        out += ["", "## Script", "", "| # | Time | Words | Reel | Role |", "|---|---|---|---|---|"]
        last = None
        for n, r in enumerate(rows, 1):
            if r[0] != last:
                out.append(f"| **{r[0] + 1}. {sections[r[0]][1]}** |||||")
                last = r[0]
            out.append(f"| {n} | {mmss(words[r[1][0]]['start'])} | {shown(r)} | {dur(r[1]):.1f}s | {r[2]} |")
        out.append(f"\nEverything at {a.speed:g}x, without pauses: about {sum(dur(r[1]) for r in rows):.0f}s.")
        open(a.out, "w", encoding="utf-8").write("\n".join(out) + "\n")
        print(a.out)

    if a.picks:
        raw = json.load(open(a.picks, encoding="utf-8"))
        if "topics" in raw:
            topics = {int(t) - 1 for t in raw["topics"]}
            picks = {n: None for n, r in enumerate(rows, 1)
                     if r[0] in topics and (is_intro(r[2]) or not raw.get("intro_only"))}
            picks.update({int(k): v for k, v in raw.get("rows", {}).items()})
            for d in raw.get("drop", []):
                picks.pop(int(d), None)
        else:
            picks = {int(k): v for k, v in raw.items()}
        keep, by_section = [], {}
        for r in sorted(picks):
            if not 1 <= r <= len(rows):
                sys.exit(f"row {r} does not exist (1-{len(rows)})")
            k, ids = rows[r - 1][0], rows[r - 1][1]
            if picks[r]:
                p = [clean(x) for x in picks[r].split() if clean(x)]
                ws = [clean(words[i]["w"]) for i in ids]
                hit = [j for j in range(len(ws) - len(p) + 1) if ws[j:j + len(p)] == p]
                if not hit:
                    sys.exit(f"row {r}: \"{picks[r]}\" is not in: {' '.join(words[i]['w'] for i in ids)}")
                ids = ids[hit[0]:hit[0] + len(p)]
            keep += ids
            by_section.setdefault(k, []).append((r, ids))
        grand = 0.0
        for k in sorted(by_section):
            items = by_section[k]
            total = sum(dur(ids) for _, ids in items)
            grand += total
            print(f"## {k + 1}. {sections[k][1]}: {total:.1f}s")
            for r, ids in items:
                print(f"| {r} | {' '.join(words[i]['w'] for i in ids)} | {dur(ids):.1f}s | {rows[r - 1][2]} |")
        print(f"Rows add up to {grand:.1f}s at {a.speed:g}x; the plan adds the short beats between clips.")
        ranges = []
        for i in sorted(set(keep)):
            if ranges and ranges[-1][1] == i - 1:
                ranges[-1][1] = i
            else:
                ranges.append([i, i])
        spans = [[round(words[x]["start"] - 0.01, 2), round(words[y]["end"] + 0.01, 2)] for x, y in ranges]
        if a.ranges_out:
            json.dump(spans, open(a.ranges_out, "w", encoding="utf-8"))
            print(a.ranges_out)
            print("Range ends come from the transcript, which often ends a word early: after the render, "
                  "run check_edges.py.", file=sys.stderr)


if __name__ == "__main__":
    main()
