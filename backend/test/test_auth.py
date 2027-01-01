import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from app.router import auth
from app.schema.auth import (
    EmailPasswordRequest,
    EmailSignupOtpVerifyRequest,
    GoogleTokenRequest,
)
from app.services import auth as auth_service


class AuthRouterTests(unittest.IsolatedAsyncioTestCase):
    def test_auth_routes_match_frontend_contract(self):
        routes = {
            (route.path, method)
            for route in auth.router.routes
            for method in getattr(route, "methods", set())
        }

        self.assertTrue(
            {
                ("/auth/register", "POST"),
                ("/auth/register/resend-verification", "POST"),
                ("/auth/register/verify-email", "POST"),
                ("/auth/login", "POST"),
                ("/auth/google", "POST"),
                ("/auth/session", "POST"),
                ("/auth/logout", "POST"),
                ("/auth/me", "GET"),
            }.issubset(routes)
        )

    async def test_register_forwards_validated_fields(self):
        request = EmailPasswordRequest(
            email="person@example.com",
            password="very-secure-password",
            display_name="Person",
        )
        db = object()
        expected = object()

        with patch.object(
            auth, "register_with_password", new_callable=AsyncMock
        ) as register:
            register.return_value = expected
            result = await auth.register(request, db)

        self.assertIs(result, expected)
        register.assert_awaited_once_with(
            db,
            "person@example.com",
            "very-secure-password",
            "Person",
        )

    async def test_login_forwards_normalized_email(self):
        request = EmailPasswordRequest(
            email=" Person@Example.com ",
            password="very-secure-password",
        )
        db = object()

        with patch.object(
            auth, "login_with_password", new_callable=AsyncMock
        ) as login:
            await auth.login(request, db)

        login.assert_awaited_once_with(
            db,
            "person@example.com",
            "very-secure-password",
        )

    async def test_registration_starts_unverified_and_sends_code(self):
        db = object()
        user = SimpleNamespace(uid="pending-user")

        with (
            patch.object(
                auth_service, "_get_user_by_email", new_callable=AsyncMock, return_value=None
            ),
            patch.object(
                auth_service, "_create_user", new_callable=AsyncMock, return_value=user
            ) as create_user,
            patch.object(auth_service, "_hash_password", return_value="password-hash"),
            patch.object(
                auth_service, "_send_email_otp_to_address", new_callable=AsyncMock
            ) as send_code,
        ):
            result = await auth_service.register_with_password(
                db,
                "person@example.com",
                "very-secure-password",
                None,
            )

        self.assertEqual(result.email, "person@example.com")
        self.assertTrue(result.verification_required)
        self.assertFalse(create_user.await_args.kwargs["email_verified"])
        send_code.assert_awaited_once_with(db, user.uid, "person@example.com")

    async def test_signup_otp_verification_marks_email_verified(self):
        user = SimpleNamespace(
            uid="pending-user",
            provider="jwt",
            password_hash="password-hash",
            email_verified=False,
            updated_at=None,
        )
        challenge = SimpleNamespace(
            code_hash="otp-hash",
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=1),
            attempts=0,
        )
        db = Mock()
        db.execute = AsyncMock(
            return_value=SimpleNamespace(
                scalar_one_or_none=lambda: challenge,
            )
        )
        db.delete = AsyncMock()
        db.commit = AsyncMock()
        db.refresh = AsyncMock()
        token = object()

        with (
            patch.object(
                auth_service, "_get_user_by_email", new_callable=AsyncMock, return_value=user
            ),
            patch.object(auth_service, "_get_otp_secret", return_value=b"secret"),
            patch.object(auth_service, "_hash_otp", return_value="otp-hash"),
            patch.object(auth_service, "to_auth_token", return_value=token),
        ):
            result = await auth_service.verify_signup_email_otp(
                db,
                "person@example.com",
                "123456",
            )

        self.assertIs(result, token)
        self.assertTrue(user.email_verified)
        db.delete.assert_awaited_once_with(challenge)
        db.commit.assert_awaited_once_with()

    async def test_unverified_password_account_cannot_sign_in(self):
        user = SimpleNamespace(
            password_hash="password-hash",
            email_verified=False,
            provider="jwt",
        )

        with (
            patch.object(
                auth_service, "_get_user_by_email", new_callable=AsyncMock, return_value=user
            ),
            patch.object(auth_service, "_verify_password", return_value=True),
        ):
            with self.assertRaises(HTTPException) as raised:
                await auth_service.login_with_password(
                    object(),
                    "person@example.com",
                    "very-secure-password",
                )

        self.assertEqual(raised.exception.status_code, 403)

    async def test_firebase_session_returns_application_token(self):
        credentials = HTTPAuthorizationCredentials(
            scheme="Bearer",
            credentials="firebase-id-token",
        )
        db = object()
        user = object()
        token = object()

        with (
            patch.object(
                auth, "sync_authenticated_user", new_callable=AsyncMock
            ) as sync_user,
            patch.object(auth, "to_auth_token", return_value=token) as create_token,
        ):
            sync_user.return_value = user
            result = await auth.create_session(credentials, db)

        self.assertIs(result, token)
        sync_user.assert_awaited_once_with(db, credentials)
        create_token.assert_called_once_with(user)

    async def test_google_login_forwards_id_token(self):
        request = GoogleTokenRequest(id_token="g" * 20)
        db = object()
        expected = object()

        with patch.object(
            auth, "login_with_google", new_callable=AsyncMock
        ) as login:
            login.return_value = expected
            result = await auth.google_sign_in(request, db)

        self.assertIs(result, expected)
        login.assert_awaited_once_with(db, request.id_token)

    async def test_registration_verification_forwards_email_and_code(self):
        request = EmailSignupOtpVerifyRequest(
            email="person@example.com",
            code="123456",
        )
        db = object()
        expected = object()

        with patch.object(
            auth, "verify_signup_email_otp", new_callable=AsyncMock
        ) as verify:
            verify.return_value = expected
            result = await auth.verify_registration_email(request, db)

        self.assertIs(result, expected)
        verify.assert_awaited_once_with(db, "person@example.com", "123456")

    async def test_me_returns_current_user(self):
        user = Mock()

        result = await auth.me(user)

        self.assertIs(result, user)

    async def test_logout_revokes_user_sessions(self):
        db = object()
        user = Mock()

        with patch.object(
            auth, "revoke_user_sessions", new_callable=AsyncMock
        ) as revoke:
            await auth.logout(db, user)

        revoke.assert_awaited_once_with(db, user)

    async def test_revoked_app_token_is_rejected(self):
        credentials = HTTPAuthorizationCredentials(
            scheme="Bearer",
            credentials="app-access-token",
        )
        user = SimpleNamespace(token_version=1, email_verified=True)

        with (
            patch.object(
                auth_service,
                "_unverified_jwt_header",
                return_value={"alg": auth_service.JWT_ALGORITHM},
            ),
            patch.object(
                auth_service,
                "_decode_app_jwt",
                return_value={"sub": "user-1", "ver": 0},
            ),
            patch.object(
                auth_service,
                "_get_user_by_uid",
                new_callable=AsyncMock,
                return_value=user,
            ),
        ):
            with self.assertRaises(HTTPException) as raised:
                await auth_service.get_current_user(credentials, object())

        self.assertEqual(raised.exception.status_code, 401)

    async def test_logout_increments_version_and_commits(self):
        user = SimpleNamespace(token_version=0, updated_at=None)
        db = Mock()
        db.commit = AsyncMock()

        await auth_service.revoke_user_sessions(db, user)

        self.assertEqual(user.token_version, 1)
        self.assertIsNotNone(user.updated_at)
        db.commit.assert_awaited_once_with()


if __name__ == "__main__":
    unittest.main()