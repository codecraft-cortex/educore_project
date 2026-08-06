"""
EduCore – Vues Auth JWT (multi-école)
"""
import logging

from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from core.permissions import IsSchoolAdmin
from .models import CustomUser, UserSchool
from .serializers import (
    ChangePasswordSerializer,
    LoginSerializer,
    SelectSchoolSerializer,
    UserCreateSerializer,
    UserSerializer,
)
from .tokens import get_tokens_for_user, school_payload, serialize_affiliations

logger = logging.getLogger('educore')


def _issue_for_membership(user, membership):
    return get_tokens_for_user(user, school=membership.school, role=membership.role)


def _auth_response(user, tokens=None, school=None, role=None, warning=None, status_code=200):
    return Response({
        'tokens': tokens,
        'user': UserSerializer(user).data,
        'affiliations': serialize_affiliations(user),
        'active_school': school_payload(school),
        'active_role': role,
        'warning': warning,
        # Compat frontend legacy
        'school': school_payload(school),
    }, status=status_code)


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={'request': request})
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        user = serializer.validated_data['user']
        affiliations = serialize_affiliations(user)
        warning = getattr(request, 'subscription_warning', None)
        is_platform = user.is_platform_admin or user.role == 'super_admin'

        # Plateforme : console sans école, ou admin sur l'unique affiliation
        if is_platform:
            if len(affiliations) == 1:
                membership = user.active_memberships().get(
                    school_id=affiliations[0]['school_id'],
                )
                tokens = get_tokens_for_user(
                    user, school=membership.school, role='admin',
                )
                logger.info(
                    f"[Auth] Connexion plateforme : {user.username} | "
                    f"école : {membership.school.name} | rôle : admin"
                )
                return _auth_response(
                    user,
                    tokens=tokens,
                    school=membership.school,
                    role='admin',
                    warning=warning,
                )
            tokens = get_tokens_for_user(user)
            logger.info(
                f"[Auth] Connexion plateforme : {user.username}"
                f"{f' ({len(affiliations)} écoles)' if affiliations else ''}"
            )
            return _auth_response(user, tokens=tokens, warning=warning)

        # Affiliations école → rôle JWT = UserSchool.role
        if affiliations:
            if len(affiliations) == 1:
                membership = user.active_memberships().get(
                    school_id=affiliations[0]['school_id'],
                )
                tokens = _issue_for_membership(user, membership)
                logger.info(
                    f"[Auth] Connexion : {user.username} | école : {membership.school.name}"
                    f" | rôle : {membership.role}"
                )
                return _auth_response(
                    user,
                    tokens=tokens,
                    school=membership.school,
                    role=membership.role,
                    warning=warning,
                )

            tokens = get_tokens_for_user(user)
            logger.info(
                f"[Auth] Connexion multi-école : {user.username} ({len(affiliations)})"
            )
            return _auth_response(user, tokens=tokens, warning=warning)

        return Response(
            {"error": "Aucune affiliation école active pour ce compte."},
            status=status.HTTP_403_FORBIDDEN,
        )


class SelectSchoolView(APIView):
    """Choisir / changer d'école active → nouveaux JWT avec claims."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = SelectSchoolSerializer(
            data=request.data, context={'request': request},
        )
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        school_id = serializer.validated_data['school_id']
        user = request.user

        membership = serializer.context.get('membership')
        if membership is None:
            membership = UserSchool.objects.filter(
                user=user, school_id=school_id, is_active=True,
            ).select_related('school').first()

        # Ops plateforme : rôle admin sur l'école (support / audit), même avec UserSchool
        if user.is_platform_admin or user.role == 'super_admin':
            from schools.models import School
            school = (
                membership.school
                if membership is not None
                else School.objects.select_related('subscription').get(pk=school_id)
            )
            tokens = get_tokens_for_user(user, school=school, role='admin')
            logger.info(
                f"[Auth] École sélectionnée (plateforme) : {user.username} → "
                f"{school.name} (admin)"
            )
            return _auth_response(
                user, tokens=tokens, school=school, role='admin',
            )

        if membership is not None:
            tokens = _issue_for_membership(user, membership)
            logger.info(
                f"[Auth] École sélectionnée : {user.username} → "
                f"{membership.school.name} ({membership.role})"
            )
            return _auth_response(
                user,
                tokens=tokens,
                school=membership.school,
                role=membership.role,
            )

        return Response(
            {"error": "Aucune affiliation active pour cette école."},
            status=status.HTTP_403_FORBIDDEN,
        )


class SchoolRefreshView(APIView):
    """Refresh qui préserve school_id / role depuis le refresh token."""
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        refresh_raw = request.data.get('refresh')
        if not refresh_raw:
            return Response(
                {"error": "Le refresh token est requis."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            old = RefreshToken(refresh_raw)
            school_id = old.get('school_id')
            role = old.get('role')
            user = CustomUser.objects.get(pk=old['user_id'])
            old.blacklist()
        except (TokenError, InvalidToken, CustomUser.DoesNotExist, KeyError):
            return Response(
                {"detail": "Token is invalid or expired", "code": "token_not_valid"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        school = None
        if school_id:
            from schools.models import School
            try:
                school = School.objects.select_related('subscription').get(
                    pk=school_id, is_active=True,
                )
            except School.DoesNotExist:
                role = None

        tokens = get_tokens_for_user(user, school=school, role=role)
        return Response({
            'access': tokens['access'],
            'refresh': tokens['refresh'],
        })


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get('refresh')
        if not refresh_token:
            return Response(
                {"error": "Le refresh token est requis."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
        except TokenError:
            pass

        logger.info(f"[Auth] Déconnexion : {request.user.username}")
        return Response({"message": "Déconnexion réussie."}, status=status.HTTP_200_OK)


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        warning = getattr(request, 'subscription_warning', None)
        school = getattr(request, 'school', None)
        role = getattr(request, 'active_role', None)
        return Response({
            'user': UserSerializer(request.user).data,
            'affiliations': serialize_affiliations(request.user),
            'active_school': school_payload(school),
            'active_role': role,
            'school': school_payload(school),
            'warning': warning,
        })

    def patch(self, request):
        serializer = UserSerializer(
            request.user,
            data=request.data,
            partial=True,
            context={'request': request},
        )
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        serializer.validated_data.pop('role', None)
        serializer.save()
        return Response(serializer.data)


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(
            data=request.data, context={'request': request},
        )
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        request.user.set_password(serializer.validated_data['new_password'])
        request.user.save()
        logger.info(f"[Auth] Mot de passe changé : {request.user.username}")
        return Response({"message": "Mot de passe modifié avec succès."})


class UserListCreateView(APIView):
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def get(self, request):
        user_ids = UserSchool.objects.filter(
            school=request.school, is_active=True,
        ).values_list('user_id', flat=True)
        users = CustomUser.objects.filter(
            pk__in=user_ids, is_active=True,
        ).order_by('last_name', 'first_name')
        data = []
        for u in users:
            row = UserSerializer(u).data
            m = UserSchool.objects.filter(
                user=u, school=request.school, is_active=True,
            ).first()
            row['school_role'] = m.role if m else None
            data.append(row)
        return Response(data)

    def post(self, request):
        serializer = UserCreateSerializer(
            data=request.data, context={'request': request},
        )
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        user = serializer.save()
        logger.info(
            f"[Auth] Utilisateur créé : {user.username} | école : {request.school.name}"
        )
        row = UserSerializer(user).data
        m = UserSchool.objects.filter(user=user, school=request.school).first()
        row['school_role'] = m.role if m else None
        return Response(row, status=status.HTTP_201_CREATED)


class UserDetailView(APIView):
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def _get_user(self, pk, school):
        if not UserSchool.objects.filter(
            user_id=pk, school=school, is_active=True,
        ).exists():
            return None
        try:
            return CustomUser.objects.get(pk=pk, is_active=True)
        except CustomUser.DoesNotExist:
            return None

    def get(self, request, pk):
        user = self._get_user(pk, request.school)
        if not user:
            return Response({"error": "Utilisateur introuvable."}, status=404)
        row = UserSerializer(user).data
        m = UserSchool.objects.filter(
            user=user, school=request.school, is_active=True,
        ).first()
        row['school_role'] = m.role if m else None
        return Response(row)

    def patch(self, request, pk):
        user = self._get_user(pk, request.school)
        if not user:
            return Response({"error": "Utilisateur introuvable."}, status=404)
        if user.is_superuser or user.role == 'super_admin':
            return Response({"error": "Impossible de modifier ce compte."}, status=403)

        school_role = request.data.get('role') or request.data.get('school_role')
        data = {k: v for k, v in request.data.items() if k not in ('role', 'school_role')}
        serializer = UserSerializer(user, data=data, partial=True)
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)
        serializer.validated_data.pop('role', None)
        serializer.save()

        if school_role and school_role in dict(UserSchool.SCHOOL_ROLE_CHOICES):
            UserSchool.objects.filter(user=user, school=request.school).update(
                role=school_role,
            )

        row = UserSerializer(user).data
        m = UserSchool.objects.filter(
            user=user, school=request.school, is_active=True,
        ).first()
        row['school_role'] = m.role if m else None
        return Response(row)

    def delete(self, request, pk):
        user = self._get_user(pk, request.school)
        if not user:
            return Response({"error": "Utilisateur introuvable."}, status=404)
        if user == request.user:
            return Response(
                {"error": "Vous ne pouvez pas désactiver votre propre compte."},
                status=400,
            )
        if user.is_superuser or user.role == 'super_admin':
            return Response({"error": "Impossible de modifier ce compte."}, status=403)

        UserSchool.objects.filter(user=user, school=request.school).update(is_active=False)
        logger.info(f"[Auth] Affiliation désactivée : {user.username}")
        return Response({"message": f"Utilisateur {user.username} retiré de l'école."})
