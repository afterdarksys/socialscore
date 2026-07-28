import sqlite3
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image

import compare_faces
import socialscore
import verify_dating_profile
from database import SocialScoreDatabase
from score_calculator import PersonIdentity, SocialProfile, SocialScoreCalculator


def make_profile(platform, created_at=None, verified=False):
    return SocialProfile(
        platform=platform,
        profile_url=f"https://example.com/{platform}",
        username="user",
        display_name="Example User",
        account_created=created_at,
        verified=verified,
    )


class ScoreCalculatorTests(unittest.TestCase):
    def test_mixed_known_and_unknown_dates_do_not_dilute_average(self):
        person = PersonIdentity(
            person_id="person",
            profiles=[
                make_profile("one", datetime.now() - timedelta(days=40)),
                make_profile("two"),
            ],
        )

        self.assertEqual(SocialScoreCalculator.calculate_score(person), 510)
        self.assertEqual(
            SocialScoreCalculator.get_score_breakdown(person)["total"], 510
        )

    def test_iso_timestamp_is_supported_and_penalty_appears_in_breakdown(self):
        recent = (datetime.now() - timedelta(days=2)).isoformat()
        person = PersonIdentity(
            person_id="person",
            profiles=[make_profile("one", recent)],
        )

        self.assertEqual(SocialScoreCalculator.calculate_score(person), 485)
        breakdown = SocialScoreCalculator.get_score_breakdown(person)
        self.assertEqual(breakdown["penalties"]["new_accounts"], -20)
        self.assertEqual(breakdown["total"], 485)


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db = SocialScoreDatabase(
            str(Path(self.temp_dir.name) / "socialscore.sqlite")
        )

    def tearDown(self):
        self.db.close()
        self.temp_dir.cleanup()

    def test_round_trip_timestamps_and_score_update(self):
        person = PersonIdentity(person_id="person", face_encoding_hash="face")
        self.db.add_person(person)
        self.db.add_profile(
            person.person_id,
            make_profile("network", datetime.now() - timedelta(days=60)),
        )

        self.db.update_score(person.person_id)
        loaded = self.db.find_person_by_id(person.person_id)

        self.assertIsInstance(loaded.profiles[0].account_created, datetime)
        self.assertEqual(loaded.social_score, 505)

    def test_updating_person_does_not_delete_existing_profiles(self):
        person = PersonIdentity(person_id="person", face_encoding_hash="face")
        self.db.add_person(person)
        self.db.add_profile(person.person_id, make_profile("network"))

        person.estimated_age = 35
        self.db.add_person(person)
        loaded = self.db.find_person_by_id(person.person_id)

        self.assertEqual(loaded.estimated_age, 35)
        self.assertEqual(len(loaded.profiles), 1)

    def test_foreign_keys_reject_orphan_profiles(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.add_profile("missing", make_profile("network"))

    def test_multiple_people_can_be_added_before_face_hashing(self):
        self.db.add_person(PersonIdentity(person_id="one"))
        self.db.add_person(PersonIdentity(person_id="two"))

        self.assertEqual(self.db.get_statistics()["total_persons"], 2)


class OptionalDependencyTests(unittest.TestCase):
    def test_analysis_runs_available_cv_features_independently(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            image_path = Path(temp_dir) / "image.png"
            Image.new("RGB", (8, 8), (255, 0, 0)).save(image_path)

            with mock.patch.object(socialscore, "imagehash", None), mock.patch.object(
                socialscore, "face_recognition", None
            ):
                result = socialscore.analyze_image(image_path)

        self.assertIn("cv_analysis", result)
        self.assertNotIn("error", result["cv_analysis"])
        self.assertEqual(result["perceptual_hashes"]["error"], "ImageHash is not installed")
        self.assertEqual(
            result["face_detection"]["error"], "face-recognition is not installed"
        )

    def test_compare_faces_reports_missing_dependency_without_import_exit(self):
        with mock.patch.object(compare_faces, "face_recognition", None):
            result = compare_faces.compare_faces(Path("one"), Path("two"))

        self.assertIn("face-recognition is not installed", result["error"])

    def test_profile_verification_works_without_deepface(self):
        class FakeFaceRecognition:
            @staticmethod
            def load_image_file(path):
                return path

            @staticmethod
            def face_encodings(image):
                return [np.zeros(128)]

            @staticmethod
            def face_distance(known, candidate):
                return np.array([0.0])

        with mock.patch.object(
            verify_dating_profile, "face_recognition", FakeFaceRecognition
        ), mock.patch.object(verify_dating_profile, "DeepFace", None):
            result = verify_dating_profile.verify_profile(
                [Path("profile.jpg")], Path("verification.jpg")
            )

        self.assertTrue(result["verified"])
        self.assertEqual(result["match_percentage"], 100)
        self.assertIsNone(result["verification_demographics"])

    def test_profile_verification_rejects_empty_profile_list(self):
        with mock.patch.object(verify_dating_profile, "face_recognition", object()):
            result = verify_dating_profile.verify_profile([], Path("verification.jpg"))

        self.assertEqual(result["error"], "At least one profile photo is required")


if __name__ == "__main__":
    unittest.main()
