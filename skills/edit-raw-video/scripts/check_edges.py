#!/usr/bin/env python3
"""Check that no clip in a render starts or stops in the middle of a spoken word.

    python3 scripts/check_edges.py VIDEO OUT/manifest.json [--transcript WORK/transcript.json]

VIDEO is the source the spec points at. The manifest's "kept_spans" are in source time. For every
edge where the picture jumps (two kept spans that don't touch), the script measures the source
audio just outside the edge. If the voice is still going there, the word was cut short (an end)
or its first sound was lost (a start). It prints how far the sound runs, a 20 ms loudness strip
around the edge, and the transcript words nearby, so you can decide:

- a word of the picked text was clipped: move the range end, or the exact_cut start, to where the
  sound stops ("audio runs to"), and fix that word's end in the transcript so captions agree;
- the sound outside is a filler, breath or a word that was cut on purpose: leave it.

Transcribers often end a word 50 to 200 ms before its last sound ("Toronto" ends on a long
voiced "o"; "monitors" on a soft "s"), so a range end taken from the transcript is not proof that
the word is complete. Standard library only; needs ffmpeg.
"""
import argparse, array, json, math, subprocess, sys

SR, HOP = 16000, 160  # 10 ms frames


def load(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", str(SR),
                          "-f", "s16le", "-"], capture_output=True).stdout
    if not raw:
        sys.exit(f"no audio decoded from {path}")
    a = array.array("h")
    a.frombytes(raw[:len(raw) // 2 * 2])
    if sys.byteorder == "big":
        a.byteswap()
    levels = []
    for i in range(0, len(a) - HOP + 1, HOP):
        s = a[i:i + HOP]
        levels.append(10 * math.log10(sum(v * v for v in s) / HOP / 32768.0 ** 2 + 1e-12))
    return levels


def level(levels, t0, t1):
    a, b = max(int(t0 * 100), 0), min(max(int(t1 * 100), int(t0 * 100) + 1), len(levels))
    if a >= b:
        return -120.0
    return 10 * math.log10(sum(10 ** (v / 10) for v in levels[a:b]) / (b - a))


def runs_to(levels, t, thr, step):
    """From t, walk in direction step (+1 forward, -1 back) until 30 ms are below thr."""
    i = int(round(t * 100)) - (1 if step < 0 else 0)
    for _ in range(100):  # at most one second
        run = [i + step * k for k in range(3)]
        if not all(0 <= j < len(levels) for j in run):
            return None
        if all(levels[j] < thr for j in run):
            return i / 100 if step > 0 else (i + 1) / 100  # where the quiet begins / the sound begins
        i += step
    return None


def strip(levels, t):
    cells = []
    for k in range(-15, 15):
        a = int(t * 50) + k  # 20 ms cells
        v = level(levels, a / 50, (a + 1) / 50)
        cells.append(("|" if k == 0 else "") + f"{v:.0f}")
    return " ".join(cells)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("manifest")
    ap.add_argument("--transcript", help="word-timed transcript, to name the words at each edge")
    ap.add_argument("--threshold", type=float,
                    help="dBFS above which audio counts as voice (default: 15 dB under typical speech)")
    ap.add_argument("--window", type=float, default=0.06, help="seconds measured outside each edge")
    a = ap.parse_args()
    spans = json.load(open(a.manifest, encoding="utf-8"))["kept_spans"]
    words = json.load(open(a.transcript, encoding="utf-8"))["words"] if a.transcript else []
    levels = load(a.video)
    live = sorted(v for v in levels if v > -100)  # leave out digital silence
    thr = a.threshold if a.threshold is not None else live[int(len(live) * 0.75)] - 15
    print(f"voice threshold {thr:.1f} dBFS")

    def near(t):
        return " ".join(f"{w['w']}@{w['start']:.2f}-{w['end']:.2f}" for w in words
                        if w["end"] > t - 0.6 and w["start"] < t + 0.6)

    flagged = 0
    for i, (s, e) in enumerate(spans):
        checks = []
        if i == 0 or s - spans[i - 1][1] > 0.02:
            checks.append(("start", s, level(levels, s - a.window, s), -1))
        if i == len(spans) - 1 or spans[i + 1][0] - e > 0.02:
            checks.append(("end", e, level(levels, e, e + a.window), +1))
        for kind, t, outside, step in checks:
            if outside <= thr:
                continue
            flagged += 1
            to = runs_to(levels, t, thr, step)
            if to is None:
                reach = "audio keeps going for over a second"
            elif abs(to - t) <= 0.02:
                reach = "only a faint edge, probably fine"
            else:
                reach = f"audio runs {'to' if step > 0 else 'from'} {to:.2f}"
            print(f"\n{kind.upper():5} of span {s:.3f}-{e:.3f} at {t:.3f}: {outside:.1f} dB just "
                  f"{'after' if step > 0 else 'before'}; {reach}")
            print(f"  20 ms strip ({t - 0.3:.2f} to {t + 0.3:.2f}): {strip(levels, t)}")
            if words:
                print(f"  words: {near(t)}")
    print(f"\n{len(spans)} spans, {flagged} edges to check by ear or with probe_words.py"
          if flagged else f"\n{len(spans)} spans, every edge lands in quiet")


if __name__ == "__main__":
    main()
