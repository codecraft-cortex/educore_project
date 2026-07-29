"""
Gescole – Vues Auth JWT
"""
import logging
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError

from core.permissions import IsSchoolAdmin
from .models import CustomUser
from .serializers import (
    LoginSerializer,
    UserSerializer,
    UserCreateSerializer,
    ChangePasswordSerializer,
)

logger = logging.getLogger('gescole')


def get_tokens_for_user(user):
    """Génère une paire access/refresh token pour un utilisateur."""
    refresh = RefreshToken.for_user(user)
    return {
        'refresh': str(refresh),
        'access':  str(refresh.access_token),
    }


# ─────────────────────────────────────────────
# Connexion
# ─────────────────────────────────────────────
class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(
            data=request.data,
            context={'request': request}
        )
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        user   = serializer.validated_data['user']
        tokens = get_tokens_for_user(user)

        logger.info(f"[Auth] Connexion : {user.username} | école : {getattr(request.school, 'name', 'N/A')}")

        # Avertissement abonnement si applicable
        warning = getattr(request, 'subscription_warning', None)

        return Response({
            'tokens': tokens,
            'user':   UserSerializer(user).data,
            'school': {
                'id':       request.school.id   if request.school else None,
                'name':     request.school.name if request.school else None,
                'subdomain':request.school.subdomain if request.school else None,
                'plan':     request.school.subscription.plan if request.school and hasattr(request.school, 'subscription') else None,
            },
            'warning': warning,
        }, status=status.HTTP_200_OK)


# ─────────────────────────────────────────────
# Déconnexion (blacklist du refresh token)
# ─────────────────────────────────────────────
class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get('refresh')
        if not refresh_token:
            return Response(
                {"error": "Le refresh token est requis."},
                status=status.HTTP_400_BAD_REQUEST
            )
        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
        except TokenError as e:
            # Token déjà invalide → la déconnexion reste réussie, mais on trace la cause.
            logger.warning(f"[Auth] Refresh token non blacklisté pour {request.user.username} : {e}")

        logger.info(f"[Auth] Déconnexion : {request.user.username}")
        return Response({"message": "Déconnexion réussie."}, status=status.HTTP_200_OK)


# ─────────────────────────────────────────────
# Profil de l'utilisateur connecté
# ─────────────────────────────────────────────
class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Retourne le profil de l'utilisateur connecté."""
        warning = getattr(request, 'subscription_warning', None)
        return Response({
            'user':    UserSerializer(request.user).data,
            'warning': warning,
        })

    def patch(self, request):
        """Mise à jour partielle du profil (nom, email, téléphone)."""
        serializer = UserSerializer(
            request.user,
            data=request.data,
            partial=True,
            context={'request': request}
        )
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        # Empêcher la modification du rôle et de l'école via cette route
        serializer.validated_data.pop('role', None)
        serializer.validated_data.pop('school', None)

        serializer.save()
        return Response(serializer.data)


# ─────────────────────────────────────────────
# Changement de mot de passe
# ─────────────────────────────────────────────
class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(
            data=request.data,
            context={'request': request}
        )
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        request.user.set_password(serializer.validated_data['new_password'])
        request.user.save()

        logger.info(f"[Auth] Mot de passe changé : {request.user.username}")
        return Response({"message": "Mot de passe modifié avec succès."})


# ─────────────────────────────────────────────
# Gestion des utilisateurs de l'école
# ─────────────────────────────────────────────
class UserListCreateView(APIView):
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def get(self, request):
        """Liste tous les utilisateurs de l'école."""
        users = CustomUser.objects.filter(
            school=request.school,
            is_active=True
        ).order_by('last_name', 'first_name')

        return Response(UserSerializer(users, many=True).data)

    def post(self, request):
        """Crée un nouvel utilisateur dans l'école."""
        serializer = UserCreateSerializer(
            data=request.data,
            context={'request': request}
        )
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        user = serializer.save()
        logger.info(f"[Auth] Utilisateur créé : {user.username} | école : {request.school.name}")

        return Response(
            UserSerializer(user).data,
            status=status.HTTP_201_CREATED
        )


class UserDetailView(APIView):
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def _get_user(self, pk, school):
        try:
            return CustomUser.objects.get(pk=pk, school=school)
        except CustomUser.DoesNotExist:
            return None

    def get(self, request, pk):
        user = self._get_user(pk, request.school)
        if not user:
            return Response({"error": "Utilisateur introuvable."}, status=404)
        return Response(UserSerializer(user).data)

    def patch(self, request, pk):
        user = self._get_user(pk, request.school)
        if not user:
            return Response({"error": "Utilisateur introuvable."}, status=404)

        # Empêcher la modification du superuser
        if user.is_superuser:
            return Response({"error": "Impossible de modifier ce compte."}, status=403)

        serializer = UserSerializer(user, data=request.data, partial=True)
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, pk):
        """Désactivation (pas de suppression réelle)."""
        user = self._get_user(pk, request.school)
        if not user:
            return Response({"error": "Utilisateur introuvable."}, status=404)
        if user == request.user:
            return Response({"error": "Vous ne pouvez pas désactiver votre propre compte."}, status=400)
        if user.is_superuser:
            return Response({"error": "Impossible de modifier ce compte."}, status=403)

        user.is_active = False
        user.save()
        logger.info(f"[Auth] Utilisateur désactivé : {user.username}")
        return Response({"message": f"Utilisateur {user.username} désactivé."})
