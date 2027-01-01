import unittest

from pydantic import ValidationError

from app.schemas.opportunity import OpportunityUpdate


class OpportunityUpdateTests(unittest.TestCase):
    def test_explicit_null_is_rejected_for_required_fields(self):
        for field in (
            "title", "source_url", "type", "field", "level", "format",
            "required_skills", "nice_to_have_skills", "tags", "is_active",
        ):
            with self.subTest(field=field), self.assertRaises(ValidationError):
                OpportunityUpdate.model_validate({field: None})

    def test_omitted_fields_are_not_updated(self):
        update = OpportunityUpdate.model_validate({"title": "New title"})
        self.assertEqual(update.model_dump(exclude_unset=True), {"title": "New title"})

    def test_empty_patch_is_valid(self):
        self.assertEqual(OpportunityUpdate().model_dump(exclude_unset=True), {})

    def test_nullable_fields_can_be_cleared(self):
        data = {
            "description": None, "image_url": None, "location": None,
            "deadline": None, "start_date": None, "end_date": None,
            "language": None, "is_paid": None, "estimated_effort": None,
            "eligibility": None,
        }
        self.assertEqual(
            OpportunityUpdate.model_validate(data).model_dump(exclude_unset=True),
            data,
        )

    def test_empty_collections_and_false_are_valid_updates(self):
        data = {
            "required_skills": {}, "nice_to_have_skills": {},
            "tags": [], "is_active": False,
        }
        self.assertEqual(
            OpportunityUpdate.model_validate(data).model_dump(exclude_unset=True),
            data,
        )
