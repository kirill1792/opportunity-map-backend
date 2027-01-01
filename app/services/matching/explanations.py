from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Mapping

from app.schemas.matching import EligibilityStatus, SkillRequirement
from app.services.matching.deadline import DeadlineScoreResult
from app.services.matching.skills import SkillScoreResult

if TYPE_CHECKING:
    from app.models.opportunity import Opportunity
    from app.models.student_profile import StudentProfile


@dataclass(frozen=True)
class ExplanationResult:
    reasons: tuple[str, ...]
    warnings: tuple[str, ...]
    next_steps: tuple[str, ...]


def generate_explanations(
    *,
    profile: StudentProfile,
    opportunity: Opportunity,
    scores: Mapping[str, int | None],
    skill_result: SkillScoreResult,
    deadline_result: DeadlineScoreResult,
    eligibility_status: EligibilityStatus,
) -> ExplanationResult:
    reasons = _generate_reasons(
        profile=profile,
        opportunity=opportunity,
        scores=scores,
        skill_result=skill_result,
    )
    warnings = _generate_warnings(
        opportunity=opportunity,
        scores=scores,
        skill_result=skill_result,
        deadline_result=deadline_result,
        eligibility_status=eligibility_status,
    )
    next_steps = _generate_next_steps(
        skill_result=skill_result,
        deadline_result=deadline_result,
    )

    return ExplanationResult(
        reasons=tuple(reasons),
        warnings=tuple(warnings),
        next_steps=tuple(next_steps),
    )


def _generate_reasons(
    *,
    profile: StudentProfile,
    opportunity: Opportunity,
    scores: Mapping[str, int | None],
    skill_result: SkillScoreResult,
) -> list[str]:
    reasons: list[str] = []
    interests = _normalised_values(profile.interests or [])
    opportunity_field = _normalise_value(opportunity.field)
    tags = _normalised_values(opportunity.tags or [])

    if opportunity_field in interests:
        reasons.append(
            f"Matches your interest: {_label(opportunity_field)}"
        )
    else:
        matching_interests = sorted(interests & tags)

        if matching_interests:
            reasons.append(
                "Matches your interests: "
                f"{_join_labels(matching_interests[:3])}"
            )

    required_matches = [
        skill.skill
        for skill in skill_result.matched_skills
        if skill.requirement == SkillRequirement.REQUIRED
    ]

    if required_matches:
        reasons.append(
            f"Meets skill requirements: {_join_labels(required_matches[:3])}"
        )

    format_score = scores.get("format")

    if format_score == 100:
        opportunity_format = _normalise_value(opportunity.format)
        reasons.append(
            f"{_label(opportunity_format)} matches your preferred format"
        )
    elif format_score is not None and format_score >= 70:
        reasons.append("This format is compatible with your preferences.")

    level_score = scores.get("level")

    if level_score is not None and level_score >= 85:
        reasons.append("The difficulty matches your current experience level")

    goal_score = scores.get("goal")

    if goal_score is not None and goal_score >= 70:
        reasons.append("Matches your goals")

    effort_score = scores.get("effort")

    if effort_score is not None and effort_score >= 80:
        reasons.append("The workload fits your available time")

    return reasons[:5]


def _generate_warnings(
    *,
    opportunity: Opportunity,
    scores: Mapping[str, int | None],
    skill_result: SkillScoreResult,
    deadline_result: DeadlineScoreResult,
    eligibility_status: EligibilityStatus,
) -> list[str]:
    warnings: list[str] = []

    if deadline_result.is_expired:
        warnings.append("The application deadline has passed")
    elif deadline_result.is_urgent:
        warnings.append(_deadline_warning(deadline_result.days_left))

    if (
        eligibility_status == EligibilityStatus.UNKNOWN
        and opportunity.eligibility
    ):
        warnings.append(
            "Review the eligibility requirements before applying."
        )

    if skill_result.missing_skills:
        gaps = [
            f"{_label(skill.skill)} "
            f"(current: {skill.current_level}, required: {skill.required_level})"
            for skill in skill_result.missing_skills[:3]
        ]
        warnings.append(f"Missing required skills: {', '.join(gaps)}")

    level_score = scores.get("level")

    if level_score is not None and level_score <= 25:
        warnings.append(
            "The opportunity requires significantly more experience"
        )

    effort_score = scores.get("effort")

    if effort_score is not None and effort_score < 60:
        warnings.append(
            "The workload exceeds your available time"
        )

    return warnings[:5]


def _generate_next_steps(
    *,
    skill_result: SkillScoreResult,
    deadline_result: DeadlineScoreResult,
) -> list[str]:
    next_steps: list[str] = []

    for missing_skill in skill_result.missing_skills[:2]:
        skill_label = _label(missing_skill.skill)

        if missing_skill.current_level == 0:
            next_steps.append(
                f"Learn {skill_label} to level "
                f"{missing_skill.required_level}"
            )
        else:
            next_steps.append(
                f"Improve {skill_label} from level "
                f"{missing_skill.current_level} to "
                f"{missing_skill.required_level}"
            )

    if deadline_result.is_expired:
        next_steps.append(
            "Check the official page for an extended application deadline "
            "or information about the next intake."
        )
    elif deadline_result.is_urgent:
        next_steps.append(
            "Review the requirements and apply as soon as possible"
        )
    else:
        next_steps.append(
            "Open the official page and review the application requirements"
        )

    if (
        not skill_result.missing_skills
        and skill_result.nice_missing_skills
    ):
        nice_skill = skill_result.nice_missing_skills[0]
        next_steps.append(
            f"If possible, improve {_label(nice_skill.skill)} to "
            "strengthen your application"
        )

    return next_steps[:4]


def _deadline_warning(days_left: int | None) -> str:
    if days_left == 0:
        return "Deadline is today"
    if days_left == 1:
        return "1 day until the deadline"

    return f"Days until the deadline: {days_left}"


def _normalised_values(values: list[Any]) -> set[str]:
    return {
        normalised
        for value in values
        if (normalised := _normalise_value(value)) is not None
    }


def _normalise_value(value: Any) -> str | None:
    enum_value = getattr(value, "value", value)

    if not isinstance(enum_value, str):
        return None

    normalised = enum_value.strip().lower().replace("-", "_")

    return normalised or None


def _label(value: str | None) -> str:
    if value is None:
        return "Opportunity"

    return value.replace("_", " ").title()


def _join_labels(values: list[str]) -> str:
    labels = [_label(value) for value in values]

    if len(labels) <= 1:
        return "".join(labels)
    if len(labels) == 2:
        return f"{labels[0]} and {labels[1]}"

    return f"{', '.join(labels[:-1])}, and {labels[-1]}"
