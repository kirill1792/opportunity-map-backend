"""Интеграционные тесты на отдельной PostgreSQL с применёнными миграциями."""
import os
import unittest
from datetime import datetime, timedelta, timezone

import jwt


@unittest.skipUnless(os.getenv("TEST_DATABASE_URL"), "Set TEST_DATABASE_URL to run PostgreSQL tests")
class AuthTests(unittest.TestCase):
    def setUp(self):
        from fastapi.testclient import TestClient
        from sqlalchemy import create_engine
        from sqlalchemy.orm import Session
        from app.main import app
        from app.db.database import get_db

        engine = create_engine(os.environ["TEST_DATABASE_URL"])
        self.addCleanup(engine.dispose)
        connection = engine.connect()
        self.addCleanup(connection.close)
        transaction = connection.begin()
        self.addCleanup(transaction.rollback)
        self.db = Session(connection, join_transaction_mode="create_savepoint")
        self.addCleanup(self.db.close)
        app.dependency_overrides[get_db] = lambda: self.db
        self.addCleanup(app.dependency_overrides.clear)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        self.credentials = {"username": "Sample_User", "password": "exampleForTest123"}
        self.data = {**self.credentials, "profile": {
            "name": "Student", "year_of_study": 2, "degree_direction": "Math",
            "experience_level": "beginner", "available_hours_per_week": 12,
        }}
        response = self.client.post("/auth/register", json=self.data)
        self.assertEqual(response.status_code, 201, response.text)
        self.session = response.json()
        self.headers = {"Authorization": "Bearer " + self.session["access_token"]}

    def test_registration_login_and_profile(self):
        from app.models.user import User
        user = self.session["user"]
        self.assertEqual(user["username"], "sample_user")
        self.assertEqual(user["role"], "student")
        self.assertNotIn("password_hash", user)
        self.assertTrue(self.db.get(User, user["id"]).password_hash.startswith("$argon2id$"))
        self.assertEqual(self.client.get("/auth/me", headers=self.headers).json(), user)
        self.assertEqual(self.client.get("/profile/me", headers=self.headers).json()["user_id"], user["id"])
        self.assertEqual(self.client.post("/auth/register", json=self.data).status_code, 409)
        self.assertEqual(self.client.post("/auth/login", json=self.credentials).status_code, 200)
        bad = {**self.credentials, "password": "incorrect"}
        self.assertEqual(self.client.post("/auth/login", json=bad).status_code, 401)

    def test_access_control(self):
        self.assertEqual(self.client.get("/opportunities").status_code, 200)
        self.assertEqual(self.client.get("/profile/me", headers={"X-Dev-User-Id": "1"}).status_code, 401)
        self.assertEqual(self.client.post("/dev/auth/login-by-id", json={"user_id": 1}).status_code, 404)
        self.assertEqual(self.client.get("/opportunities?include_inactive=true", headers=self.headers).status_code, 403)
        for method, path in [("POST", ""), ("PATCH", "/1"), ("DELETE", "/1")]:
            for headers, status in [({}, 401), (self.headers, 403)]:
                response = self.client.request(method, "/opportunities" + path, headers=headers, json={})
                self.assertEqual(response.status_code, status)
        response = self.client.post("/auth/register", json={**self.data, "role": "admin"})
        self.assertEqual(response.status_code, 422)
        self.assertNotIn(self.credentials["password"], response.text)

    def test_admin_can_manage_opportunities(self):
        from app.models.user import User
        self.db.get(User, self.session["user"]["id"]).role = "admin"
        self.db.commit()
        data = {"title": "Test", "field": "algorithms", "type": "event",
                "format": "online", "source_url": "https://example.com/"}
        response = self.client.post("/opportunities", headers=self.headers, json=data)
        self.assertEqual(response.status_code, 201, response.text)
        path = "/opportunities/" + str(response.json()["id"])
        self.assertIsNone(self.client.get(path).json()["match"])
        self.assertIsNotNone(self.client.get(path, headers=self.headers).json()["match"])
        self.assertEqual(self.client.patch(path, headers=self.headers, json={"title": "Test2"}).status_code, 200)
        self.assertEqual(self.client.delete(path, headers=self.headers).status_code, 204)
        self.assertEqual(self.client.get(path).status_code, 404)

    def test_expiry_and_logout(self):
        from app.core.config import settings
        key = settings.jwt_secret.get_secret_value()
        claims = jwt.decode(self.session["access_token"], key, algorithms=["HS256"])
        claims["exp"] = datetime.now(timezone.utc) - timedelta(seconds=1)
        expired = jwt.encode(claims, key, algorithm="HS256")
        for token in ("invalid", expired):
            self.assertEqual(self.client.get("/auth/me", headers={"Authorization": "Bearer " + token}).status_code, 401)
        self.assertEqual(self.client.post("/auth/logout", headers=self.headers).status_code, 204)
        self.assertEqual(self.client.get("/profile/me", headers=self.headers).status_code, 401)
