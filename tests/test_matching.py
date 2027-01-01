import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from app.schemas.matching import EligibilityStatus, MatchCategory
from app.services.matching.engine import determine_match_category, match_opportunity


class MatchingTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 1, 1, tzinfo=timezone.utc)
        self.profile = SimpleNamespace(
            skills=[{"skill": "python", "level": "intermediate"},
                    {"skill": "sql", "level": "novice"}],
            interests=["data_science"],
            experience_level="intermediate",
            preferred_formats=["online"],
            goals=["find_internship"],
            available_hours_per_week=12,
        )
        self.opportunity = SimpleNamespace(
            required_skills={"python": 3, "sql": 2},
            nice_to_have_skills={"git": 1},
            field="data_science",
            tags=["data_science"],
            level="intermediate",
            format="online",
            type="internship",
            estimated_effort=10,
            eligibility=None,
            deadline=self.now + timedelta(days=20),
        )

    def test_high_score_with_required_gap_is_almost_ready(self):
        result = match_opportunity(self.profile, self.opportunity, now=self.now)
        self.assertEqual(result.total_score, 89)
        self.assertEqual(result.category, MatchCategory.ALMOST_READY)
        self.assertEqual(result.missing_skills[0].skill, "sql")

    def test_missing_optional_skill_does_not_block_ready_now(self):
        self.opportunity.required_skills = {"python": 3}
        result = match_opportunity(self.profile, self.opportunity, now=self.now)
        self.assertEqual(result.category, MatchCategory.READY_NOW)
        self.assertFalse(result.missing_skills)
        self.assertEqual(result.nice_missing_skills[0].skill, "git")

    def test_expired_opportunity_is_not_recommended(self):
        self.opportunity.deadline = self.now - timedelta(days=1)
        result = match_opportunity(self.profile, self.opportunity, now=self.now)
        self.assertEqual(result.category, MatchCategory.NOT_RECOMMENDED)
        self.assertEqual(result.days_left, -1)

    def test_ineligible_opportunity_is_not_recommended(self):
        self.assertEqual(
            determine_match_category(
                100, eligibility_status=EligibilityStatus.INELIGIBLE,
                is_expired=False, has_missing_required_skills=False,
            ),
            MatchCategory.NOT_RECOMMENDED,
        )

    def test_lower_score_categories_are_unchanged(self):
        for score, category in ((79, MatchCategory.ALMOST_READY),
                                (65, MatchCategory.ALMOST_READY),
                                (64, MatchCategory.LONG_TERM),
                                (45, MatchCategory.LONG_TERM),
                                (44, MatchCategory.NOT_RECOMMENDED)):
            with self.subTest(score=score):
                self.assertEqual(
                    determine_match_category(
                        score, eligibility_status=EligibilityStatus.ELIGIBLE,
                        is_expired=False, has_missing_required_skills=True,
                    ),
                    category,
                )
