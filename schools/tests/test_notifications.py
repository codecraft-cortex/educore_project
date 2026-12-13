"""
EduCore – Notifications in-app : lecture / non-lecture (lu ⇄ non-lu).

Couvre le contrat du panneau HeaderInbox :
- PATCH is_read=true  → marquer lu
- PATCH is_read=false → marquer non-lu (bouton « marquer non lu »)
- PATCH sans champ     → rétrocompat = marquer lu
- filtre unread=true   → compteur du badge
"""
from django.test import TestCase

from core.tests.helpers import auth_client, make_school, make_user
from schools.models import SchoolNotification


class NotificationReadStateTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.school = make_school(name="École Notif", subdomain="ecole-notif")
        cls.admin = make_user("admin-notif", school=cls.school, role="admin")
        cls.notif = SchoolNotification.objects.create(
            school=cls.school,
            code="SCHOOL_NOTICE",
            type="info",
            title="Rappel",
            message="Convocation du conseil",
        )

    def setUp(self):
        self.client = auth_client(self.admin, school=self.school, role="admin")

    def _patch(self, payload=None):
        return self.client.patch(
            f"/api/schools/notifications/{self.notif.id}/",
            data=payload if payload is not None else {},
            format="json",
        )

    def test_mark_read(self):
        resp = self._patch({"is_read": True})
        self.assertEqual(resp.status_code, 200)
        self.notif.refresh_from_db()
        self.assertTrue(self.notif.is_read)

    def test_mark_unread(self):
        """is_read=false doit bien repasser la notification en non-lue."""
        self.notif.is_read = True
        self.notif.save(update_fields=["is_read"])

        resp = self._patch({"is_read": False})
        self.assertEqual(resp.status_code, 200, resp.content)
        self.notif.refresh_from_db()
        self.assertFalse(self.notif.is_read)
        self.assertFalse(resp.json()["is_read"])

    def test_patch_without_field_defaults_to_read(self):
        """Rétrocompat : aucun champ is_read ⇒ marquer lu."""
        resp = self._patch()
        self.assertEqual(resp.status_code, 200)
        self.notif.refresh_from_db()
        self.assertTrue(self.notif.is_read)

    def test_list_exposes_read_state(self):
        resp = self.client.get("/api/schools/notifications/")
        self.assertEqual(resp.status_code, 200)
        items = resp.json()
        self.assertTrue(any(i["id"] == self.notif.id and "is_read" in i for i in items))

    def test_unread_filter_counts_for_badge(self):
        SchoolNotification.objects.create(
            school=self.school,
            code="SCHOOL_NOTICE",
            type="info",
            title="Autre",
            message="Message 2",
        )
        resp = self.client.get("/api/schools/notifications/?unread=true")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.json()), 2)

        resp = self.client.post("/api/schools/notifications/mark-all-read/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["updated"], 2)

        resp = self.client.get("/api/schools/notifications/?unread=true")
        self.assertEqual(resp.json(), [])
