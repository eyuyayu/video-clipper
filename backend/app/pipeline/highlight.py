"""
Highlight scoring. Fully free heuristic (no LLM required) so the pipeline
never depends on a paid API key to function:
- rewards segments with more words per second (energetic / information-dense speech)
- rewards presence of "hook" keywords often found in engaging moments
- merges nearby high-scoring segments into a single clip window (default 30-60s)

Swap this for an LLM-based ranker later (e.g. Groq's free Llama models) if
you want smarter selection - the function signature stays the same.
"""
HOOK_WORDS = [
    "gila", "ternyata", "rahasia", "penting", "jangan", "bayangkan",
    "kaget", "shock", "wow", "gratis", "berhasil", "gagal", "trik",
]


def _score(text: str, duration: float) -> float:
    words = text.split()
    density = len(words) / max(duration, 0.5)
    hook_bonus = sum(1 for w in HOOK_WORDS if w in text.lower())
    return density + hook_bonus * 0.5


def find_highlights(
    segments: list[dict],
    max_clips: int = 3,
    min_len: float = 20.0,
    max_len: float = 60.0,
) -> list[dict]:
    if not segments:
        return []

    scored = [
        {**s, "score": _score(s["text"], s["end"] - s["start"])}
        for s in segments
    ]

    # slide a window over the transcript, sum score per window
    windows = []
    for i in range(len(scored)):
        start = scored[i]["start"]
        total_score, end = 0.0, start
        for j in range(i, len(scored)):
            if scored[j]["end"] - start > max_len:
                break
            end = scored[j]["end"]
            total_score += scored[j]["score"]
        if end - start >= min_len:
            windows.append({"start": start, "end": end, "score": total_score})

    windows.sort(key=lambda w: w["score"], reverse=True)

    # greedily pick top non-overlapping windows
    picked: list[dict] = []
    for w in windows:
        if all(w["end"] <= p["start"] or w["start"] >= p["end"] for p in picked):
            picked.append(w)
        if len(picked) >= max_clips:
            break

    return sorted(picked, key=lambda w: w["start"])
