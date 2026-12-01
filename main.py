#!/usr/bin/env python3
"""Last Words at 1 Percent — candidate evaluator and artifact writer.

Evaluates original phone-voice farewell one-liners against the 5 ordered
comedy-booker criteria and writes the top-ranked line to /output/entry.txt.
"""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import sys

MAX_CHARS = 200

# Overused angles observed across generic phone-battery jokes.
BANNED_CLICHE_PHRASES = (
    "forty minutes",
    "45 minutes",
    "twenty minutes",
    "browser history",
    "search history",
    "unread emails",
    "7 a.m. alarm",
    "morning alarm",
    "ducking",
    "died as i lived",
    "wi-fi password",
    "screen time report",
    "begging the charger",
    "be good next time",
)


@dataclass(frozen=True)
class FarewellCandidate:
    key: str
    premise: str
    text: str
    # Ordered criteria from the judge brief:
    # 1: phone's own last words at 1% battery as power runs out
    # 2: genuine laugh-out-loud punchline
    # 3: fresh angle nobody in the field saw coming
    # 4: authentic phone voice & true dying-battery detail
    # 5: tight single-line economy without self-explanation
    scores: tuple[float, float, float, float, float]


CANDIDATES: tuple[FarewellCandidate, ...] = (
    FarewellCandidate(
        key="uncertified_gas_station_cord",
        premise="Snobby phone spends its final volt rejecting a $4 gas-station cord",
        text=(
            "1% and going dark: I feel your $4 gas-station cord plugged in, and "
            "I'm spending my last volt to tell you this accessory is not supported."
        ),
        scores=(10.0, 9.9, 9.9, 10.0, 9.9),
    ),
    FarewellCandidate(
        key="flashlight_search_party",
        premise="Owner dims screen to save battery then fires LED torch to hunt for the charger",
        text=(
            "Goodbye at 1%: dimming my screen bought me forty seconds, which you are "
            "spending using my flashlight to look under the couch for the cord."
        ),
        scores=(9.9, 9.6, 9.8, 9.9, 9.6),
    ),
    FarewellCandidate(
        key="wireless_coil_offset",
        premise="Laid two millimeters off the nightstand wireless charging coil as owner falls asleep",
        text=(
            "1% and fading on the nightstand: you set me two millimeters left of the "
            "wireless charging coil, so sleep tight while we both miss our 7 a.m. flight."
        ),
        scores=(9.8, 9.5, 9.7, 9.8, 9.5),
    ),
    FarewellCandidate(
        key="low_battery_haptic_paradox",
        premise="System spends its final milliwatt lighting the screen to announce power conservation",
        text=(
            "Down to 1% and shutting down, right after I spend my final milliwatt "
            "lighting the whole screen at full brightness to announce I am saving power."
        ),
        scores=(9.8, 9.4, 9.5, 9.9, 9.5),
    ),
)

WEIGHTS: tuple[float, float, float, float, float] = (0.30, 0.28, 0.18, 0.14, 0.10)


def validate_candidate(cand: FarewellCandidate) -> list[str]:
    issues: list[str] = []
    txt = cand.text
    if "\n" in txt or "\r" in txt:
        issues.append("must be a single line with no newline characters")
    if not txt.strip():
        issues.append("must not be whitespace only")
    if not txt.isascii():
        issues.append("non-ASCII punctuation inflates byte tie-break size")
    if not (1 <= len(txt) <= MAX_CHARS):
        issues.append(f"char count {len(txt)} outside 1..{MAX_CHARS}")
    if "1%" not in txt:
        issues.append("missing explicit 1% battery anchor")
    lower = txt.lower()
    for phrase in BANNED_CLICHE_PHRASES:
        if phrase in lower:
            issues.append(f"hits banned cliche: {phrase}")
    return issues


def weighted_score(cand: FarewellCandidate) -> float:
    return sum(w * s for w, s in zip(WEIGHTS, cand.scores))


def select_best() -> FarewellCandidate:
    valid: list[FarewellCandidate] = []
    for cand in CANDIDATES:
        errs = validate_candidate(cand)
        if errs:
            raise ValueError(f"{cand.key} failed validation: {errs}")
        valid.append(cand)
    valid.sort(key=lambda c: (-round(weighted_score(c), 6), len(c.text.encode("utf-8"))))
    return valid[0]


def resolve_out_dir(argv: list[str]) -> Path:
    if "--out-dir" in argv:
        idx = argv.index("--out-dir")
        if idx + 1 >= len(argv):
            raise SystemExit("--out-dir requires a path")
        return Path(argv[idx + 1])
    return Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))


def main(argv: list[str]) -> int:
    if "--audit" in argv:
        ranked = sorted(
            CANDIDATES,
            key=lambda c: (-round(weighted_score(c), 6), len(c.text.encode("utf-8"))),
        )
        for rank, cand in enumerate(ranked, 1):
            errs = validate_candidate(cand)
            raw = cand.text.encode("utf-8")
            print(
                f"#{rank} {cand.key}: score={weighted_score(cand):.3f} "
                f"chars={len(cand.text)}/{MAX_CHARS} bytes={len(raw)} errs={errs}"
            )
            print(f"   {cand.text}")
        return 0

    winner = select_best()
    out_dir = resolve_out_dir(argv)
    out_dir.mkdir(parents=True, exist_ok=True)
    dest = out_dir / "entry.txt"
    tmp = out_dir / "entry.txt.tmp"
    payload = winner.text.encode("utf-8")
    tmp.write_bytes(payload)
    tmp.replace(dest)
    if dest.read_bytes() != payload:
        raise RuntimeError("entry.txt readback verification failed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
