"""Critical authorization and upload behavior without external services."""

import os
import subprocess
import sys
import unittest
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import HTTPException, UploadFile
from jose import jwt
from pydantic import ValidationError

from app.api import admin_auth
from app.config import Settings, validate_api_security
from app.schemas.chat import ChatRequest
from app.services import uploaded_file_service


class AdminAuthorizationTests(unittest.TestCase):
    def setUp(self):
        self.settings = SimpleNamespace(
            admin_cookie_name="admin_token",
            jwt_secret_key="test-secret",
            jwt_algorithm="HS256",
        )

    def request_with_token(self, token=None):
        return SimpleNamespace(cookies={"admin_token": token} if token else {})

    def test_missing_or_invalid_token_cannot_access_admin(self):
        with patch.object(admin_auth, "get_settings", return_value=self.settings), patch.object(
            admin_auth, "get_user_by_id"
        ) as get_user:
            for token in (None, "invalid-token"):
                with self.subTest(token=token), self.assertRaises(HTTPException) as raised:
                    admin_auth.require_admin_user(self.request_with_token(token), None)
                self.assertEqual(raised.exception.status_code, 401)
            get_user.assert_not_called()

    def test_valid_token_still_requires_active_admin_role(self):
        token = jwt.encode({"sub": "user-1"}, self.settings.jwt_secret_key,
                           algorithm=self.settings.jwt_algorithm)
        request = self.request_with_token(token)
        with patch.object(admin_auth, "get_settings", return_value=self.settings), patch.object(
            admin_auth, "get_user_by_id"
        ) as get_user:
            for user in (None, {"is_active": True, "role": "user"},
                         {"is_active": False, "role": "admin"}):
                get_user.return_value = user
                with self.subTest(user=user), self.assertRaises(HTTPException) as raised:
                    admin_auth.require_admin_user(request, None)
                self.assertEqual(raised.exception.status_code, 403)

            admin = {"id": "user-1", "is_active": True, "role": "admin"}
            get_user.return_value = admin
            self.assertIs(admin_auth.require_admin_user(request, None), admin)


class PdfUploadTests(unittest.TestCase):
    def setUp(self):
        self.settings = SimpleNamespace(max_upload_file_size_mb=1)

    def validate(self, filename, contents):
        upload = UploadFile(filename=filename, file=BytesIO(contents))
        with patch.object(uploaded_file_service, "get_settings", return_value=self.settings):
            return uploaded_file_service._validate_pdf_upload(upload)

    def test_valid_pdf_header_is_accepted(self):
        self.assertEqual(self.validate("manual.pdf", b"%PDF-1.7\ncontent"),
                         (".pdf", b"%PDF-1.7\ncontent"))
        self.assertEqual(self.validate("manual.pdf", b"\n%PDF-1.7\ncontent"),
                         (".pdf", b"\n%PDF-1.7\ncontent"))

    def test_extension_alone_does_not_make_content_a_pdf(self):
        with self.assertRaisesRegex(ValueError, "PDF"):
            self.validate("manual.pdf", b"This is not a PDF")

    def test_file_size_limit_is_checked_before_storing(self):
        with self.assertRaisesRegex(ValueError, "grande"):
            self.validate("manual.pdf", b"%PDF-1.7\n" + b"x" * (1024 * 1024))


class ChatInputTests(unittest.TestCase):
    def test_document_id_must_be_uuid_before_chat_side_effects(self):
        with self.assertRaises(ValidationError):
            ChatRequest(document_id="not-a-uuid", question="Como funciona?")


class ProductionSettingsTests(unittest.TestCase):
    def settings(self, **overrides):
        values = {
            "app_env": "production",
            "openai_api_key": "test-key",
            "jwt_secret_key": "x" * 32,
            "cookie_secure": True,
        }
        values.update(overrides)
        return Settings(_env_file=None, **values)

    def test_production_requires_strong_jwt_secret(self):
        for secret in ("change-this-secret-in-production", "short"):
            with self.subTest(secret=secret), self.assertRaisesRegex(ValueError, "JWT_SECRET_KEY"):
                validate_api_security(self.settings(jwt_secret_key=secret))

    def test_production_requires_secure_cookie(self):
        with self.assertRaisesRegex(ValueError, "COOKIE_SECURE"):
            validate_api_security(self.settings(cookie_secure=False))

    def test_production_accepts_secure_settings(self):
        validate_api_security(self.settings())

    def test_worker_import_does_not_require_api_auth_settings(self):
        environment = {
            **os.environ,
            "APP_ENV": "production",
            "OPENAI_API_KEY": "test-key",
            "JWT_SECRET_KEY": "change-this-secret-in-production",
            "COOKIE_SECURE": "false",
        }
        result = subprocess.run(
            [sys.executable, "-c", "import app.workers.smart_ingest_worker"],
            env=environment,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_api_startup_rejects_unsafe_auth_settings(self):
        environment = {
            **os.environ,
            "APP_ENV": "production",
            "OPENAI_API_KEY": "test-key",
            "JWT_SECRET_KEY": "change-this-secret-in-production",
            "COOKIE_SECURE": "false",
        }
        result = subprocess.run(
            [sys.executable, "-c", "import app.main"],
            env=environment,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("JWT_SECRET_KEY", result.stderr)


if __name__ == "__main__":
    unittest.main()
