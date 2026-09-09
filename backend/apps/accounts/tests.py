from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.files.storage import Storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from apps.organizations.models import OrganizationMembership
from apps.organizations.services import create_organization


def image_upload(name="avatar.png", image_format="PNG", size=None):
    output = BytesIO()
    Image.new("RGB", (8, 8), "#635bff").save(output, format=image_format)
    content = output.getvalue()
    if size is not None:
        content += b"0" * max(0, size - len(content))
    mime = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}[
        image_format
    ]
    return SimpleUploadedFile(name, content, content_type=mime)


class FailingAvatarStorage(Storage):
    def _save(self, name, content):
        raise OSError("storage indisponível")

    def exists(self, name):
        return False


class BrokenUrlStorage(Storage):
    def url(self, name):
        raise OSError("arquivo legado indisponível")


FAILING_STORAGES = {
    "default": {"BACKEND": "apps.accounts.tests.FailingAvatarStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}

BROKEN_URL_STORAGES = {
    **FAILING_STORAGES,
    "default": {"BACKEND": "apps.accounts.tests.BrokenUrlStorage"},
}


class ProfileSecurityTests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(
            email="owner-profile@test.local", password="StrongPass!2026"
        )
        self.member = User.objects.create_user(
            email="member-profile@test.local", password="StrongPass!2026"
        )
        self.organization = create_organization(user=self.owner, name="Profile Org")
        self.membership = OrganizationMembership.objects.create(
            organization=self.organization,
            user=self.member,
            role=OrganizationMembership.Role.MEMBER,
        )

    def test_profile_preferences_avatar_and_email_reapproval(self):
        self.client.force_authenticate(self.member)
        response = self.client.patch(
            "/api/auth/me/",
            {
                "first_name": "Maria",
                "last_name": "Silva",
                "bio": "Desenvolvedora",
                "email": "maria.silva@test.local",
                "language": "en",
                "timezone": "America/Sao_Paulo",
                "theme": "dark",
                "avatar": image_upload(),
            },
            format="multipart",
        )
        self.assertEqual(response.status_code, 200)
        self.member.refresh_from_db()
        self.membership.refresh_from_db()
        self.assertEqual(self.member.pk, response.data["id"])
        self.assertEqual(self.member.bio, "Desenvolvedora")
        self.assertFalse(self.membership.is_active)
        self.assertEqual(self.membership.approval_status, "PENDING")

        self.client.force_authenticate(self.owner)
        approved = self.client.post(
            f"/api/organizations/{self.organization.id}/members/{self.membership.id}/"
        )
        self.assertEqual(approved.status_code, 200)
        self.membership.refresh_from_db()
        self.assertTrue(self.membership.is_active)
        self.assertEqual(self.membership.approval_status, "APPROVED")

    def test_avatar_rejects_unsupported_content(self):
        self.client.force_authenticate(self.member)
        response = self.client.patch(
            "/api/auth/me/",
            {
                "avatar": SimpleUploadedFile(
                    "avatar.svg", b"<svg/>", content_type="image/svg+xml"
                )
            },
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)

    def test_avatar_accepts_exactly_10_mb_and_rejects_one_byte_more(self):
        self.client.force_authenticate(self.owner)
        accepted = image_upload(size=10 * 1024 * 1024)
        response = self.client.patch(
            "/api/auth/me/", {"avatar": accepted}, format="multipart"
        )
        self.assertEqual(response.status_code, 200, response.data)

        rejected = image_upload("too-large.png", size=10 * 1024 * 1024 + 1)
        response = self.client.patch(
            "/api/auth/me/", {"avatar": rejected}, format="multipart"
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("10 MB", str(response.data))

    def test_avatar_rejects_spoofed_image_content(self):
        self.client.force_authenticate(self.owner)
        response = self.client.patch(
            "/api/auth/me/",
            {
                "avatar": SimpleUploadedFile(
                    "fake.png", b"not-an-image", content_type="image/png"
                )
            },
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("conteúdo", str(response.data).lower())

    def test_avatar_rejects_mime_that_disagrees_with_image_content(self):
        self.client.force_authenticate(self.owner)
        jpeg = image_upload("disguised.png", image_format="JPEG")
        jpeg.content_type = "image/png"
        response = self.client.patch(
            "/api/auth/me/", {"avatar": jpeg}, format="multipart"
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("formato", str(response.data).lower())

    def test_me_without_avatar_and_name_only_update(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get("/api/auth/me/")
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.data["avatar"])

        response = self.client.patch(
            "/api/auth/me/", {"first_name": "Ana"}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["first_name"], "Ana")
        self.assertIsNone(response.data["avatar"])

    def test_avatar_only_then_get_me(self):
        self.client.force_authenticate(self.owner)
        response = self.client.patch(
            "/api/auth/me/", {"avatar": image_upload()}, format="multipart"
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertTrue(response.data["avatar"])

        response = self.client.get("/api/auth/me/")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["avatar"])
        self.assertEqual(response.data["email"], self.owner.email)

    def test_multipart_without_file_updates_profile(self):
        self.client.force_authenticate(self.owner)
        response = self.client.patch(
            "/api/auth/me/",
            {"first_name": "Sem", "last_name": "Arquivo"},
            format="multipart",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["first_name"], "Sem")
        self.assertIsNone(response.data["avatar"])

    @override_settings(STORAGES=BROKEN_URL_STORAGES)
    def test_broken_legacy_avatar_does_not_break_me(self):
        self.owner.avatar.name = "avatars/legacy-missing.png"
        self.owner.save(update_fields=["avatar"])
        self.client.force_authenticate(self.owner)

        response = self.client.get("/api/auth/me/")

        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.data["avatar"])
        self.assertEqual(response.data["email"], self.owner.email)

    @override_settings(STORAGES=FAILING_STORAGES)
    def test_storage_failure_returns_503_and_keeps_jwt_valid(self):
        access = str(RefreshToken.for_user(self.owner).access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        response = self.client.patch(
            "/api/auth/me/", {"avatar": image_upload()}, format="multipart"
        )
        self.assertEqual(response.status_code, 503, response.data)
        self.assertEqual(response.data["error"]["code"], "avatar_storage_unavailable")

        response = self.client.get("/api/auth/me/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["id"], self.owner.id)


class LogoutTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            email="logout@test.local", password="StrongPass!2026"
        )

    def test_logout_blacklists_refresh_and_protected_route_requires_auth(self):
        refresh = RefreshToken.for_user(self.user)
        access = str(refresh.access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        response = self.client.post(
            "/api/auth/logout/", {"refresh": str(refresh)}, format="json"
        )
        self.assertEqual(response.status_code, 204)

        self.client.credentials()
        self.assertEqual(self.client.get("/api/projects/").status_code, 401)
        refreshed = self.client.post(
            "/api/auth/refresh/", {"refresh": str(refresh)}, format="json"
        )
        self.assertEqual(refreshed.status_code, 401)

    def test_invalid_refresh_returns_clear_client_error(self):
        self.client.force_authenticate(self.user)
        response = self.client.post(
            "/api/auth/logout/", {"refresh": "invalid"}, format="json"
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["error"]["code"], "invalid_token")
