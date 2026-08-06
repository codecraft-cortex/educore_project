"""Helpers tests multi-école / JWT."""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import UserSchool
from accounts.tokens import get_tokens_for_user
from schools.models import School, Subscription

User = get_user_model()


def make_school(name='École Test', subdomain='ecole-test'):
    school = School.objects.create(name=name, subdomain=subdomain)
    Subscription.objects.create(
        school=school,
        plan='classic',
        duration_months=1,
        end_date=timezone.now() + timedelta(days=30),
    )
    return school


def make_membership(user, school, role='admin'):
    return UserSchool.objects.create(
        user=user, school=school, role=role, is_active=True,
    )


def make_user(username, school=None, role='admin', password='test1234', **kwargs):
    """Crée un user + UserSchool si school fourni (sauf super_admin)."""
    if role == 'super_admin':
        return User.objects.create_user(
            username=username, password=password, role='super_admin', **kwargs,
        )
    user = User.objects.create_user(
        username=username, password=password, role='readonly', **kwargs,
    )
    if school is not None:
        make_membership(user, school, role=role)
    return user


def auth_client(user, school=None, role=None):
    """APIClient authentifié via JWT avec claims school_id/role."""
    client = APIClient()
    if school is not None and role is None:
        m = UserSchool.objects.filter(user=user, school=school, is_active=True).first()
        role = m.role if m else 'admin'
    tokens = get_tokens_for_user(user, school=school, role=role)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
    return client
