"""
EduCore – Vues Auth JWT (multi-école)
"""
import logging

from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle, ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from core.permissions import IsSchoolAdmin
from core.security import (
    blacklist_user_refresh_tokens,
    clear_login_failures,
    client_ip,
    is_login_locked,
    record_login_failure,
)
from .models import CustomUser, PasswordResetTicket, UserSchool
from .serializers import (
    AdminSetPasswordSerializer,
    ChangePasswordSerializer,
    LoginSerializer,
    PasswordResetRequestSerializer,
    SelectSchoolSerializer,
    UserCreateSerializer,
    UserSerializer,
)
from .tokens import (
    affiliation_pair_count,
    get_tokens_for_user,
    school_payload,
    serialize_affiliations,
)

logger = logging.getLogger('educore')
security_logger = logging.getLogger('educore.security')


class AuthScopedThrottle(ScopedRateThrottle):
    """Throttle scoped (auth / refresh / password_reset)."""
    scope_attr = 'throttle_scope'


def _issue_for_membership(user, membership, remember_me=True):
    return get_tokens_for_user(
        user,
        school=membership.school,
        role=membership.role,
        remember_me=remember_me,
    )


def _remember_me_from_request(request, default=True):
    if 'remember_me' in request.data:
        return bool(request.data.get('remember_me'))
    return default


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


def _lockout_response(retry_after, request):
    from accounts.login_messages import _prefers_english
    en = _prefers_english(request)
    msg = (
        "Too many failed login attempts. Try again later."
        if en else
        "Trop de tentatives de connexion échouées. Réessayez plus tard."
    )
    response = Response({"error": msg, "code": "login_locked"}, status=status.HTTP_429_TOO_MANY_REQUESTS)
    if retry_after:
        response['Retry-After'] = str(int(retry_after))
    return response


def _username_from_request(request):
    return (request.data.get('username') or '').strip()


class LoginView(APIView):
    """Login école — pas la console plateforme."""
    permission_classes = [AllowAny]
    throttle_classes = [AuthScopedThrottle, AnonRateThrottle]
    throttle_scope = 'auth'

    def post(self, request):
        username = _username_from_request(request)
        ip = client_ip(request)
        locked, retry_after = is_login_locked(username, ip)
        if locked:
            return _lockout_response(retry_after, request)

        serializer = LoginSerializer(data=request.data, context={'request': request})
        if not serializer.is_valid():
            record_login_failure(username, ip)
            # Remonter un message lisible (non_field_errors ou error)
            errors = serializer.errors
            if 'non_field_errors' in errors:
                return Response(
                    {"error": errors['non_field_errors'][0]},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            return Response(errors, status=status.HTTP_400_BAD_REQUEST)

        clear_login_failures(username, ip)
        user = serializer.validated_data['user']
        remember_me = _remember_me_from_request(request, default=False)

        from accounts.login_messages import diagnose_login_block, subscription_block_for_school
        block = diagnose_login_block(user, request)
        if block:
            return Response({"error": block}, status=status.HTTP_403_FORBIDDEN)

        affiliations = serialize_affiliations(user)
        warning = getattr(request, 'subscription_warning', None)
        pairs = affiliation_pair_count(affiliations)

        # Compte plateforme pur → login dédié
        if user.is_platform_admin and pairs == 0:
            return Response(
                {
                    "error": "Compte plateforme : utilisez la connexion superadmin.",
                    "platform_login": True,
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        if pairs == 0:
            # diagnose_login_block aurait déjà couvert écoles suspendues/supprimées
            from accounts.login_messages import login_msg_no_affiliation, _prefers_english
            return Response(
                {"error": login_msg_no_affiliation(en=_prefers_english(request))},
                status=status.HTTP_403_FORBIDDEN,
            )

        # Une seule paire (école, rôle) → JWT immédiat
        if pairs == 1:
            aff = affiliations[0]
            role = aff['roles'][0]['role']
            membership = user.active_memberships().get(
                school_id=aff['school_id'], role=role,
            )
            sub_block = subscription_block_for_school(user, membership.school, request)
            if sub_block:
                return Response({"error": sub_block}, status=status.HTTP_403_FORBIDDEN)
            tokens = _issue_for_membership(user, membership, remember_me=remember_me)
            logger.info(
                f"[Auth] Connexion : {user.username} | école : {membership.school.name}"
                f" | rôle : {membership.role}"
            )
            from core.audit import log_audit
            log_audit(
                action='user_login',
                actor=user,
                school=membership.school,
                entity_type='user',
                entity_id=user.id,
                summary=f"Connexion réussie : {user.get_full_name() or user.username} ({membership.role})",
                diff={'role': membership.role, 'username': user.username},
                request=request,
            )
            return _auth_response(
                user,
                tokens=tokens,
                school=membership.school,
                role=membership.role,
                warning=warning,
            )

        tokens = get_tokens_for_user(user, remember_me=remember_me)
        logger.info(
            f"[Auth] Connexion multi-contexte : {user.username} "
            f"({len(affiliations)} école(s), {pairs} rôle(s))"
        )
        return _auth_response(user, tokens=tokens, warning=warning)


class PlatformLoginView(APIView):
    """Login superadmin plateforme uniquement."""
    permission_classes = [AllowAny]
    throttle_classes = [AuthScopedThrottle, AnonRateThrottle]
    throttle_scope = 'auth'

    def post(self, request):
        username = _username_from_request(request)
        ip = client_ip(request)
        locked, retry_after = is_login_locked(username, ip)
        if locked:
            return _lockout_response(retry_after, request)

        serializer = LoginSerializer(data=request.data, context={'request': request})
        if not serializer.is_valid():
            record_login_failure(username, ip)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        clear_login_failures(username, ip)
        user = serializer.validated_data['user']
        if not user.is_platform_admin:
            return Response(
                {"error": "Accès réservé au super administrateur EduCore."},
                status=status.HTTP_403_FORBIDDEN,
            )

        remember_me = _remember_me_from_request(request, default=False)
        tokens = get_tokens_for_user(user, remember_me=remember_me)
        logger.info(f"[Auth] Connexion plateforme SA : {user.username}")
        return _auth_response(user, tokens=tokens)


class SelectSchoolView(APIView):
    """Choisir / changer d'école + rôle actifs → nouveaux JWT."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = SelectSchoolSerializer(
            data=request.data, context={'request': request},
        )
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        role = serializer.validated_data['role']
        user = request.user
        membership = serializer.context.get('membership')
        remember_me = _remember_me_from_request(request, default=True)

        if membership is not None:
            from accounts.login_messages import subscription_block_for_school
            block = subscription_block_for_school(user, membership.school, request)
            if block:
                return Response({"error": block}, status=status.HTTP_403_FORBIDDEN)
            tokens = _issue_for_membership(user, membership, remember_me=remember_me)
            logger.info(
                f"[Auth] École sélectionnée : {user.username} → "
                f"{membership.school.name} ({membership.role})"
            )
            from core.audit import log_audit
            log_audit(
                action='user_login',
                actor=user,
                school=membership.school,
                entity_type='user',
                entity_id=user.id,
                summary=f"Connexion réussie : {user.get_full_name() or user.username} ({membership.role})",
                diff={'role': membership.role, 'username': user.username},
                request=request,
            )
            return _auth_response(
                user,
                tokens=tokens,
                school=membership.school,
                role=membership.role,
            )

        # Support SA explicite
        if user.is_platform_admin:
            from schools.models import School
            from core.audit import log_audit
            school_id = serializer.context.get('support_school_id')
            reason = serializer.context.get('support_reason') or ''
            school = School.objects.select_related('subscription').get(pk=school_id)
            tokens = get_tokens_for_user(
                user, school=school, role=role, remember_me=remember_me,
            )
            log_audit(
                action='sa_impersonation',
                actor=user,
                school=school,
                entity_type='school',
                entity_id=school.id,
                summary=f'Support SA → {school.name} as {role}',
                diff={'role': role, 'reason': reason},
                request=request,
            )
            security_logger.info(
                'sa_impersonation user=%s school_id=%s school=%s role=%s reason=%s ip=%s',
                user.username, school.id, school.name, role, reason, client_ip(request),
            )
            logger.info(
                f"[Auth] Support SA : {user.username} → {school.name} ({role})"
            )
            return _auth_response(user, tokens=tokens, school=school, role=role)

        return Response(
            {"error": "Aucune affiliation active pour cette école / ce rôle."},
            status=status.HTTP_403_FORBIDDEN,
        )


class SchoolRefreshView(APIView):
    """Refresh qui préserve school_id / role après revalidation membership."""
    permission_classes = [AllowAny]
    throttle_classes = [AuthScopedThrottle, AnonRateThrottle]
    throttle_scope = 'auth_refresh'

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
            remember_me = bool(old.get('remember_me', True))
            user = CustomUser.objects.get(pk=old['user_id'])
            old.blacklist()
        except (TokenError, InvalidToken, CustomUser.DoesNotExist, KeyError):
            return Response(
                {"detail": "Token is invalid or expired", "code": "token_not_valid"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if not user.is_active:
            return Response(
                {"detail": "Token is invalid or expired", "code": "token_not_valid"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        # Refresh pré-sélection école : pas de claims tenant
        if not school_id:
            tokens = get_tokens_for_user(user, remember_me=remember_me)
            return Response({
                'access': tokens['access'],
                'refresh': tokens['refresh'],
            })

        if not role:
            return Response(
                {"detail": "Token is invalid or expired", "code": "token_not_valid"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        from schools.models import School
        try:
            school = School.objects.select_related('subscription').get(
                pk=school_id, is_active=True,
            )
        except School.DoesNotExist:
            return Response(
                {"detail": "Token is invalid or expired", "code": "token_not_valid"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        membership_ok = UserSchool.objects.filter(
            user=user, school=school, role=role, is_active=True,
        ).exists()
        # SA support : claims école sans UserSchool
        if not membership_ok and not user.is_platform_admin:
            security_logger.info(
                'refresh_denied_revoked_membership user=%s school_id=%s role=%s ip=%s',
                user.username, school_id, role, client_ip(request),
            )
            return Response(
                {"detail": "Token is invalid or expired", "code": "token_not_valid"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        tokens = get_tokens_for_user(
            user, school=school, role=role, remember_me=remember_me,
        )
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
        revoked = blacklist_user_refresh_tokens(request.user)
        security_logger.info(
            'password_changed user=%s revoked_refresh=%s ip=%s',
            request.user.username, revoked, client_ip(request),
        )
        logger.info(f"[Auth] Mot de passe changé : {request.user.username}")
        return Response({"message": "Mot de passe modifié avec succès."})


class PasswordResetRequestView(APIView):
    """
    Crée un ticket ops + envoie un lien self-service si le compte a un e-mail.
    Réponse toujours générique (pas d'énumération de comptes).
    """
    permission_classes = [AllowAny]
    throttle_classes = [AuthScopedThrottle, AnonRateThrottle]
    throttle_scope = 'password_reset'

    def post(self, request):
        from django.contrib.auth.tokens import default_token_generator
        from django.utils.encoding import force_bytes
        from django.utils.http import urlsafe_base64_encode

        from core.audit import log_audit
        from core.email import (
            send_password_reset_link_email,
            send_password_reset_ops_notify,
            send_password_reset_request_ack,
        )

        serializer = PasswordResetRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        identifier = serializer.validated_data['email'].strip()
        reason = (serializer.validated_data.get('reason') or '').strip()
        if not reason:
            reason = 'Mot de passe oublié'

        if '@' in identifier:
            user = CustomUser.objects.filter(
                email__iexact=identifier, is_active=True,
            ).first()
        else:
            user = CustomUser.objects.filter(
                username__iexact=identifier, is_active=True,
            ).first()

        contact_email = ''
        if user and user.email:
            contact_email = user.email
        elif '@' in identifier:
            contact_email = identifier

        usable = user if user and user.has_usable_password() else None
        ticket = PasswordResetTicket.objects.create(
            identifier=identifier,
            email=contact_email,
            reason=reason[:2000],
            user=usable,
        )

        ack_to = contact_email or (user.email if user else '')
        send_password_reset_request_ack(to_email=ack_to, identifier=identifier)
        send_password_reset_ops_notify(ticket=ticket)

        if usable and usable.email:
            uid = urlsafe_base64_encode(force_bytes(usable.pk))
            token = default_token_generator.make_token(usable)
            send_password_reset_link_email(
                to_email=usable.email,
                username=usable.username,
                uid=uid,
                token=token,
            )

        log_audit(
            action='password_reset_request',
            actor=usable,
            summary=f'Request for {identifier}',
            diff={'ticket_id': ticket.pk},
            request=request,
        )
        logger.info(
            '[Auth] Ticket reset MDP #%s pour %s (user=%s)',
            ticket.pk, identifier, getattr(user, 'username', None),
        )

        return Response({
            "message": (
                "Si un compte correspond, un e-mail avec les instructions "
                "a été envoyé. Un administrateur peut aussi traiter votre demande."
            ),
        })


class PasswordResetConfirmView(APIView):
    """Confirme le reset via uid + token (self-service)."""
    permission_classes = [AllowAny]
    throttle_classes = [AuthScopedThrottle, AnonRateThrottle]
    throttle_scope = 'password_reset'

    def post(self, request):
        from django.contrib.auth.tokens import default_token_generator
        from django.utils.encoding import force_str
        from django.utils.http import urlsafe_base64_decode

        from core.audit import log_audit
        from .serializers import PasswordResetConfirmSerializer

        serializer = PasswordResetConfirmSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        uid = serializer.validated_data['uid']
        token = serializer.validated_data['token']
        try:
            user_id = force_str(urlsafe_base64_decode(uid))
            user = CustomUser.objects.get(pk=user_id)
        except (CustomUser.DoesNotExist, ValueError, TypeError, OverflowError):
            return Response(
                {"error": "Lien invalide ou expiré."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not default_token_generator.check_token(user, token):
            return Response(
                {"error": "Lien invalide ou expiré."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.set_password(serializer.validated_data['new_password'])
        user.save(update_fields=['password'])
        revoked = blacklist_user_refresh_tokens(user)
        security_logger.info(
            'password_reset_confirm user=%s revoked_refresh=%s ip=%s',
            user.username, revoked, client_ip(request),
        )
        log_audit(
            action='password_reset_confirm',
            actor=user,
            summary=f'Password reset for {user.username}',
            request=request,
        )
        logger.info('[Auth] Reset MDP self-service : %s', user.username)
        return Response({"message": "Mot de passe mis à jour. Vous pouvez vous connecter."})


class UserListCreateView(APIView):
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def get(self, request):
        user_ids = UserSchool.objects.filter(
            school=request.school, is_active=True,
        ).values_list('user_id', flat=True)
        # Inclure les comptes suspendus (is_active=False) toujours affiliés
        users = CustomUser.objects.filter(pk__in=user_ids).order_by('last_name', 'first_name')
        data = []
        for u in users:
            row = UserSerializer(u).data
            ms = list(UserSchool.objects.filter(
                user=u, school=request.school, is_active=True,
            ).values_list('role', flat=True))
            row['school_roles'] = ms
            row['school_role'] = ms[0] if ms else None
            row['is_suspended'] = not u.is_active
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
        ms = list(UserSchool.objects.filter(
            user=user, school=request.school, is_active=True,
        ).values_list('role', flat=True))
        row['school_roles'] = ms
        row['school_role'] = ms[0] if ms else None
        return Response(row, status=status.HTTP_201_CREATED)


class UserDetailView(APIView):
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def _get_user(self, pk, school, *, allow_inactive=False):
        if not UserSchool.objects.filter(
            user_id=pk, school=school, is_active=True,
        ).exists():
            return None
        try:
            qs = CustomUser.objects.all()
            if not allow_inactive:
                qs = qs.filter(is_active=True)
            return qs.get(pk=pk)
        except CustomUser.DoesNotExist:
            return None

    def get(self, request, pk):
        user = self._get_user(pk, request.school, allow_inactive=True)
        if not user:
            return Response({"error": "Utilisateur introuvable."}, status=404)
        row = UserSerializer(user).data
        ms = list(UserSchool.objects.filter(
            user=user, school=request.school, is_active=True,
        ).values_list('role', flat=True))
        row['school_roles'] = ms
        row['school_role'] = ms[0] if ms else None
        row['is_suspended'] = not user.is_active
        return Response(row)

    def patch(self, request, pk):
        user = self._get_user(pk, request.school, allow_inactive=True)
        if not user:
            return Response({"error": "Utilisateur introuvable."}, status=404)
        if user.role == 'super_admin':
            return Response({"error": "Impossible de modifier ce compte."}, status=403)

        # Suspendre / réactiver le compte plateforme
        if 'is_active' in request.data or 'is_suspended' in request.data:
            if user == request.user:
                return Response(
                    {"error": "Vous ne pouvez pas suspendre votre propre compte."},
                    status=400,
                )
            if 'is_suspended' in request.data:
                want_active = not bool(request.data.get('is_suspended'))
            else:
                raw = request.data.get('is_active')
                if isinstance(raw, str):
                    want_active = raw.lower() in ('1', 'true', 'yes')
                else:
                    want_active = bool(raw)
            user.is_active = want_active
            user.save(update_fields=['is_active'])
            row = UserSerializer(user).data
            ms = list(UserSchool.objects.filter(
                user=user, school=request.school, is_active=True,
            ).values_list('role', flat=True))
            row['school_roles'] = ms
            row['school_role'] = ms[0] if ms else None
            row['is_suspended'] = not user.is_active
            return Response(row)

        school_roles = request.data.get('school_roles')
        school_role = request.data.get('role') or request.data.get('school_role')
        data = {
            k: v for k, v in request.data.items()
            if k not in ('role', 'school_role', 'school_roles', 'is_active', 'is_suspended')
        }
        serializer = UserSerializer(user, data=data, partial=True)
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)
        serializer.validated_data.pop('role', None)
        serializer.save()

        valid = dict(UserSchool.SCHOOL_ROLE_CHOICES)
        if isinstance(school_roles, list):
            wanted = {r for r in school_roles if r in valid}
            existing = {
                m.role: m
                for m in UserSchool.objects.filter(user=user, school=request.school)
            }
            for role in wanted:
                if role in existing:
                    if not existing[role].is_active:
                        existing[role].is_active = True
                        existing[role].save(update_fields=['is_active', 'updated_at'])
                else:
                    UserSchool.objects.create(
                        user=user, school=request.school, role=role, is_active=True,
                    )
            for role, m in existing.items():
                if role not in wanted and m.is_active:
                    m.is_active = False
                    m.save(update_fields=['is_active', 'updated_at'])
        elif school_role and school_role in valid:
            UserSchool.objects.update_or_create(
                user=user, school=request.school, role=school_role,
                defaults={'is_active': True},
            )

        row = UserSerializer(user).data
        ms = list(UserSchool.objects.filter(
            user=user, school=request.school, is_active=True,
        ).values_list('role', flat=True))
        row['school_roles'] = ms
        row['school_role'] = ms[0] if ms else None
        row['is_suspended'] = not user.is_active
        return Response(row)

    def delete(self, request, pk):
        user = self._get_user(pk, request.school, allow_inactive=True)
        if not user:
            return Response({"error": "Utilisateur introuvable."}, status=404)
        if user == request.user:
            return Response(
                {"error": "Vous ne pouvez pas désactiver votre propre compte."},
                status=400,
            )
        if user.role == 'super_admin':
            return Response({"error": "Impossible de modifier ce compte."}, status=403)

        UserSchool.objects.filter(user=user, school=request.school).update(is_active=False)
        logger.info(f"[Auth] Affiliation désactivée : {user.username}")
        return Response({"message": f"Utilisateur {user.username} retiré de l'école."})


class UserSetPasswordView(APIView):
    """Admin école : définit un nouveau mot de passe pour un collègue affilié."""
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def post(self, request, pk):
        if not UserSchool.objects.filter(
            user_id=pk, school=request.school, is_active=True,
        ).exists():
            return Response({"error": "Utilisateur introuvable."}, status=404)
        try:
            user = CustomUser.objects.get(pk=pk, is_active=True)
        except CustomUser.DoesNotExist:
            return Response({"error": "Utilisateur introuvable."}, status=404)
        if user.role == 'super_admin':
            return Response({"error": "Impossible de modifier ce compte."}, status=403)

        serializer = AdminSetPasswordSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        user.set_password(serializer.validated_data['password'])
        user.save(update_fields=['password'])
        revoked = blacklist_user_refresh_tokens(user)
        security_logger.info(
            'admin_set_password target=%s by=%s revoked_refresh=%s school=%s ip=%s',
            user.username, request.user.username, revoked,
            getattr(request.school, 'id', None), client_ip(request),
        )
        logger.info(
            f"[Auth] MDP réinitialisé par admin : {user.username} "
            f"| école : {request.school.name} | par : {request.user.username}"
        )
        return Response({
            "message": f"Mot de passe mis à jour pour {user.username}.",
        })


class ImportUsersView(APIView):
    """Import Excel utilisateurs / affiliations — admin école."""
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def post(self, request):
        from core.serializers import ImportExcelFileSerializer
        from .excel_import import import_users_from_file

        s = ImportExcelFileSerializer(data=request.data, context={'request': request})
        if not s.is_valid():
            return Response(s.errors, status=400)
        result = import_users_from_file(
            fichier=s.validated_data['fichier'],
            school=request.school,
        )
        code = 201 if result.get('success') else 400
        return Response(result, status=code)

    def get(self, request):
        from django.http import HttpResponse
        from .excel_import import generate_users_template

        excel_bytes = generate_users_template()
        response = HttpResponse(
            excel_bytes,
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        response['Content-Disposition'] = 'attachment; filename="template_import_utilisateurs.xlsx"'
        return response
