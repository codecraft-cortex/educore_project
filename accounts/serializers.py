"""
Gescole – Serializers Auth
"""
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from .models import CustomUser


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        user = authenticate(
            request=self.context.get('request'),
            username=data['username'],
            password=data['password'],
        )
        if not user:
            raise serializers.ValidationError(
                "Identifiants incorrects. Vérifiez votre nom d'utilisateur et mot de passe."
            )
        if not user.is_active:
            raise serializers.ValidationError("Ce compte est désactivé.")

        # Vérifier que l'utilisateur appartient bien à l'école du tenant
        request = self.context.get('request')
        if request and getattr(request, 'school', None):
            if user.school_id != request.school.id and not user.is_superuser:
                raise serializers.ValidationError(
                    "Vous n'avez pas accès à cette école."
                )

        data['user'] = user
        return data


class UserSerializer(serializers.ModelSerializer):
    """Serializer complet pour l'utilisateur connecté."""
    school_name = serializers.CharField(source='school.name', read_only=True)
    role_display = serializers.CharField(source='get_role_display', read_only=True)

    class Meta:
        model  = CustomUser
        fields = [
            'id', 'username', 'email',
            'first_name', 'last_name',
            'role', 'role_display',
            'phone', 'is_verified',
            'school', 'school_name',
        ]
        read_only_fields = ['id', 'school', 'role']


class UserCreateSerializer(serializers.ModelSerializer):
    """Serializer pour créer un utilisateur dans une école."""
    password  = serializers.CharField(write_only=True, validators=[validate_password])
    password2 = serializers.CharField(write_only=True, label="Confirmer le mot de passe")

    class Meta:
        model  = CustomUser
        fields = [
            'username', 'email', 'first_name', 'last_name',
            'role', 'phone', 'password', 'password2',
        ]

    def validate_role(self, value):
        """Le rôle super_admin (plateforme Gescole) n'est pas attribuable par une école."""
        request = self.context.get('request')
        requester = getattr(request, 'user', None)
        if value == 'super_admin' and not (
            requester and requester.is_authenticated and requester.is_superuser
        ):
            raise serializers.ValidationError(
                "Ce rôle est réservé à l'équipe Gescole."
            )
        return value

    def validate(self, data):
        if data['password'] != data['password2']:
            raise serializers.ValidationError({"password2": "Les mots de passe ne correspondent pas."})

        # Vérifier la limite d'utilisateurs selon le plan
        request = self.context.get('request')
        if request and getattr(request, 'school', None):
            school = request.school
            sub    = getattr(school, 'subscription', None)
            if sub and sub.max_users is not None:
                current = CustomUser.objects.filter(school=school, is_active=True).count()
                if current >= sub.max_users:
                    raise serializers.ValidationError(
                        f"Limite atteinte : votre plan {sub.get_plan_display()} "
                        f"autorise {sub.max_users} utilisateur(s) maximum."
                    )
        return data

    def create(self, validated_data):
        validated_data.pop('password2')
        password = validated_data.pop('password')
        request  = self.context.get('request')

        user = CustomUser(**validated_data)
        user.set_password(password)
        if request and getattr(request, 'school', None):
            user.school = request.school
        user.save()
        return user


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, validators=[validate_password])
    new_password2 = serializers.CharField(write_only=True)

    def validate(self, data):
        if data['new_password'] != data['new_password2']:
            raise serializers.ValidationError({"new_password2": "Les mots de passe ne correspondent pas."})
        return data

    def validate_old_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError("Mot de passe actuel incorrect.")
        return value
