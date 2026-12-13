"""
EduCore – Serializers Auth
"""
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import CustomUser, PasswordResetTicket, UserSchool


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        from accounts.login_messages import (
            login_msg_user_deleted,
            login_msg_user_suspended,
            _prefers_english,
        )

        username = data['username']
        password = data['password']
        request = self.context.get('request')
        en = _prefers_english(request)

        invalid_msg = (
            "Incorrect credentials. Check your username and password."
            if en else
            "Identifiants incorrects. Vérifiez votre nom d'utilisateur et mot de passe."
        )

        existing = CustomUser.objects.filter(username=username).first()
        if existing is not None and not existing.has_usable_password():
            raise serializers.ValidationError(invalid_msg)

        # Soft-deleted / suspended : après vérif mdp pour éviter l'énumération
        user = authenticate(
            request=request,
            username=username,
            password=password,
        )
        if not user:
            # authenticate() échoue aussi si is_active=False — retomber sur lookup
            if existing is not None and existing.check_password(password):
                if getattr(existing, 'deleted_at', None):
                    raise serializers.ValidationError(
                        login_msg_user_deleted(username, en=en)
                    )
                if not existing.is_active:
                    raise serializers.ValidationError(
                        login_msg_user_suspended(username, en=en)
                    )
            raise serializers.ValidationError(invalid_msg)

        if getattr(user, 'deleted_at', None):
            raise serializers.ValidationError(login_msg_user_deleted(username, en=en))
        if not user.is_active:
            raise serializers.ValidationError(login_msg_user_suspended(username, en=en))

        data['user'] = user
        return data


class UserSerializer(serializers.ModelSerializer):
    """Serializer profil utilisateur (sans école unique)."""
    role_display = serializers.CharField(source='get_role_display', read_only=True)
    is_platform_admin = serializers.BooleanField(read_only=True)

    class Meta:
        model = CustomUser
        fields = [
            'id', 'username', 'email',
            'first_name', 'last_name',
            'role', 'role_display',
            'phone', 'is_verified',
            'is_superuser', 'is_platform_admin',
        ]
        read_only_fields = ['id', 'role', 'is_superuser', 'is_platform_admin']


class SelectSchoolSerializer(serializers.Serializer):
    """Sélection d'école / rôle. Support SA limité aux rôles staff (pas portail)."""

    SA_IMPERSONATION_ROLES = frozenset({
        'admin', 'accountant', 'teacher', 'surveillant', 'readonly',
    })

    school_id = serializers.IntegerField()
    role = serializers.ChoiceField(choices=UserSchool.SCHOOL_ROLE_CHOICES)
    reason = serializers.CharField(required=False, allow_blank=True, max_length=255)

    def validate(self, data):
        user = self.context['request'].user
        school_id = data['school_id']
        role = data['role']

        membership = UserSchool.objects.filter(
            user=user, school_id=school_id, role=role, is_active=True,
            school__is_active=True,
        ).select_related('school').first()

        if membership is not None:
            self.context['membership'] = membership
            return data

        # Superadmin plateforme : entrée support explicite (rôle demandé)
        if user.is_platform_admin:
            from schools.models import School
            school = School.objects.filter(pk=school_id).first()
            if school is None:
                raise serializers.ValidationError(
                    {"school_id": "École introuvable."}
                )
            if not school.is_active:
                raise serializers.ValidationError(
                    {"school_id": "Cette école est désactivée."}
                )
            if role not in self.SA_IMPERSONATION_ROLES:
                raise serializers.ValidationError(
                    {"role": "Rôle d'impersonation non autorisé (portail exclus)."}
                )
            reason = (data.get('reason') or '').strip()
            if not reason:
                raise serializers.ValidationError(
                    {"reason": "Motif requis pour l'impersonation support."}
                )
            self.context['membership'] = None
            self.context['support_school_id'] = school_id
            self.context['support_reason'] = reason
            return data

        # Affiliation existe mais école désactivée ?
        if UserSchool.objects.filter(
            user=user, school_id=school_id, role=role, is_active=True,
        ).exists():
            raise serializers.ValidationError(
                {"school_id": "Cette école a été désactivée. Contactez EduCore."}
            )

        raise serializers.ValidationError(
            {"role": "Vous n'avez pas ce rôle dans cette école."}
        )


class UserCreateSerializer(serializers.ModelSerializer):
    """Crée un utilisateur et l'affilie à l'école courante."""
    password = serializers.CharField(write_only=True, validators=[validate_password])
    password2 = serializers.CharField(write_only=True, label="Confirmer le mot de passe")
    role = serializers.ChoiceField(choices=UserSchool.SCHOOL_ROLE_CHOICES)

    class Meta:
        model = CustomUser
        fields = [
            'username', 'email', 'first_name', 'last_name',
            'role', 'phone', 'password', 'password2',
        ]

    def validate(self, data):
        if data['password'] != data['password2']:
            raise serializers.ValidationError(
                {"password2": "Les mots de passe ne correspondent pas."}
            )
        request = self.context.get('request')
        if request and getattr(request, 'school', None):
            school = request.school
            sub = getattr(school, 'subscription', None)
            if sub and sub.max_users is not None:
                current = UserSchool.objects.filter(
                    school=school, is_active=True, user__is_active=True,
                ).values('user_id').distinct().count()
                if current >= sub.max_users:
                    raise serializers.ValidationError(
                        f"Limite atteinte : votre plan {sub.get_plan_display()} "
                        f"autorise {sub.max_users} utilisateur(s) maximum."
                    )
        return data

    def create(self, validated_data):
        validated_data.pop('password2')
        password = validated_data.pop('password')
        school_role = validated_data.pop('role')
        request = self.context.get('request')

        # CustomUser.role = flag plateforme uniquement (défaut readonly).
        # Le rôle école vit exclusivement dans UserSchool + JWT active_role.
        user = CustomUser(**validated_data)
        user.role = 'readonly'
        user.set_password(password)
        user.save()

        if request and getattr(request, 'school', None):
            UserSchool.objects.create(
                user=user,
                school=request.school,
                role=school_role,
            )
        return user


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, validators=[validate_password])
    new_password2 = serializers.CharField(write_only=True)

    def validate(self, data):
        if data['new_password'] != data['new_password2']:
            raise serializers.ValidationError(
                {"new_password2": "Les mots de passe ne correspondent pas."}
            )
        return data

    def validate_old_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError("Mot de passe actuel incorrect.")
        return value


class AdminSetPasswordSerializer(serializers.Serializer):
    """Reset MDP d'un collègue par l'admin école (hors ticket plateforme)."""
    password = serializers.CharField(write_only=True, validators=[validate_password])
    password2 = serializers.CharField(write_only=True)

    def validate(self, data):
        if data['password'] != data['password2']:
            raise serializers.ValidationError(
                {"password2": "Les mots de passe ne correspondent pas."}
            )
        return data


class PasswordResetRequestSerializer(serializers.Serializer):
    """Demande de reset MDP (ticket + lien e-mail si possible)."""
    email = serializers.CharField(max_length=254)
    reason = serializers.CharField(max_length=2000, required=False, allow_blank=True, default='')


class PasswordResetConfirmSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True, validators=[validate_password])
    new_password2 = serializers.CharField(write_only=True)

    def validate(self, data):
        if data['new_password'] != data['new_password2']:
            raise serializers.ValidationError(
                {"new_password2": "Les mots de passe ne correspondent pas."}
            )
        return data


class PasswordResetTicketSerializer(serializers.ModelSerializer):
    user_username = serializers.SerializerMethodField()
    resolved_by_username = serializers.SerializerMethodField()

    class Meta:
        model = PasswordResetTicket
        fields = [
            'id', 'identifier', 'email', 'reason',
            'user', 'user_username',
            'status', 'admin_note',
            'resolved_at', 'resolved_by', 'resolved_by_username',
            'created_at', 'updated_at',
        ]
        read_only_fields = [
            'id', 'identifier', 'email', 'reason', 'user',
            'resolved_at', 'resolved_by', 'created_at', 'updated_at',
        ]

    def get_user_username(self, obj):
        return obj.user.username if obj.user_id else None

    def get_resolved_by_username(self, obj):
        return obj.resolved_by.username if obj.resolved_by_id else None
