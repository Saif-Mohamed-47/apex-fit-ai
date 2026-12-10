"""The single place that turns training experience into a named level.

Months are the source of truth; the label is derived. Workout selection and the
profile response both read this, so the thresholds only exist here.

The fourth tier exists because the workout programme already treated 36+ months
differently from 18-36 (an Arnold split at six or more days a week), and
collapsing it into "advanced" would silently change those users' splits.
"""

LEVEL_BEGINNER = "beginner"
LEVEL_INTERMEDIATE = "intermediate"
LEVEL_ADVANCED = "advanced"
LEVEL_ELITE = "elite"

# Inclusive upper bound in months for each level, checked in order.
LEVEL_THRESHOLDS = (
    (6, LEVEL_BEGINNER),
    (18, LEVEL_INTERMEDIATE),
    (36, LEVEL_ADVANCED),
)

LEVELS = (LEVEL_BEGINNER, LEVEL_INTERMEDIATE, LEVEL_ADVANCED, LEVEL_ELITE)

LEVEL_LABELS = {
    LEVEL_BEGINNER: "Beginner",
    LEVEL_INTERMEDIATE: "Intermediate",
    LEVEL_ADVANCED: "Advanced",
    LEVEL_ELITE: "Elite",
}


def training_level(experience_months) -> str:
    """The level for a number of months of training experience.

    A missing or negative value is treated as no experience, and a value that
    is not a number is rejected rather than guessed at.
    """
    if experience_months is None:
        months = 0
    else:
        try:
            months = int(experience_months)
        except (TypeError, ValueError):
            raise ValueError(f"training experience must be a number of months, got {experience_months!r}")
    months = max(0, months)

    for upper_bound, level in LEVEL_THRESHOLDS:
        if months <= upper_bound:
            return level
    return LEVEL_ELITE


def training_level_label(experience_months) -> str:
    """The display label for the level, for anything user-facing."""
    return LEVEL_LABELS[training_level(experience_months)]
