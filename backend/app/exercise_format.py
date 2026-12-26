"""Parsing helpers for the exercise library's "sets x reps" strings.

The library stores human text like "3 sets x 8-12 reps". Anything that needs the
numbers (adding volume for advanced lifters, checking whether a set hit its rep
target) goes through these helpers instead of doing string replacement on the
display text, so a different wording can never change behaviour silently.
"""

import logging
import re
from typing import Optional, Tuple

logger = logging.getLogger(__name__)

_SETS_PREFIX = re.compile(r"^\s*(\d+)\s*sets?\b", re.IGNORECASE)
_SETS_X_PREFIX = re.compile(r"^\s*(\d+)\s*[x×]\s*\d", re.IGNORECASE)
_REP_RANGE = re.compile(r"(\d+)\s*(?:-|–|to)\s*(\d+)\s*reps?\b", re.IGNORECASE)
_REP_SINGLE = re.compile(r"(?<![\d\-–])(\d+)\s*reps?\b", re.IGNORECASE)
# Timed work (a plank, a wall sit) is written in seconds instead of reps.
_SECONDS_RANGE = re.compile(r"(\d+)\s*(?:-|–|to)\s*(\d+)\s*(?:sec|secs|seconds?)\b", re.IGNORECASE)
_SECONDS_SINGLE = re.compile(r"(?<![\d\-–])(\d+)\s*(?:sec|secs|seconds?)\b", re.IGNORECASE)


def parse_sets(sets_reps: str) -> Optional[int]:
    """The number of sets in the text, or None when the text has no set count."""
    if not sets_reps:
        return None
    for pattern in (_SETS_PREFIX, _SETS_X_PREFIX):
        match = pattern.match(sets_reps)
        if match:
            return int(match.group(1))
    return None


def with_one_more_set(sets_reps: str) -> str:
    """Adds one set to the text, keeping the rest of the wording.

    Returns the text unchanged (and logs) when there is no set count to raise, so
    an unexpected wording shows up in the logs instead of silently doing nothing.
    """
    if not sets_reps:
        return sets_reps

    for pattern in (_SETS_PREFIX, _SETS_X_PREFIX):
        match = pattern.match(sets_reps)
        if match:
            sets = int(match.group(1))
            start, end = match.span(1)
            return f"{sets_reps[:start]}{sets + 1}{sets_reps[end:]}"

    logger.warning("Could not read a set count from %r; leaving the volume unchanged", sets_reps)
    return sets_reps


def parse_rep_range(sets_reps: str) -> Optional[Tuple[int, int]]:
    """The (low, high) rep range in the text, or None."""
    if not sets_reps:
        return None

    match = _REP_RANGE.search(sets_reps)
    if match:
        low, high = int(match.group(1)), int(match.group(2))
        return (min(low, high), max(low, high))

    match = _REP_SINGLE.search(sets_reps)
    if match:
        reps = int(match.group(1))
        return (reps, reps)

    return None


def upper_rep_target(sets_reps: str) -> Optional[int]:
    """The rep count a set should reach before the weight goes up."""
    rep_range = parse_rep_range(sets_reps)
    return rep_range[1] if rep_range else None


def parse_hold_seconds(sets_reps: str) -> Optional[Tuple[int, int]]:
    """The (low, high) seconds a timed set is held for, or None.

    Core work like a plank is prescribed in seconds, not reps, so the volume
    and progression helpers need to read that wording too.
    """
    if not sets_reps:
        return None

    match = _SECONDS_RANGE.search(sets_reps)
    if match:
        low, high = int(match.group(1)), int(match.group(2))
        return (min(low, high), max(low, high))

    match = _SECONDS_SINGLE.search(sets_reps)
    if match:
        seconds = int(match.group(1))
        return (seconds, seconds)

    return None


def upper_hold_target(sets_reps: str) -> Optional[int]:
    """The seconds a timed set should reach before it gets harder."""
    hold_range = parse_hold_seconds(sets_reps)
    return hold_range[1] if hold_range else None
