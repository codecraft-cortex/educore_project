"""
EduCore – Serializers Auth
"""
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import CustomUser, UserSchool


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
    school_id = serializers.IntegerField()

    def validate_school_id(self, value):
        user = self.context['request'].user
        membership = UserSchool.objects.filter(
            user=user, school_id=value, is_active=True,
        ).select_related('school').first()
        if membership is not None:
            self.context['membership'] = membership
            return value

        if getattr(user, 'is_platform_admin', False) or user.is_superuser or user.role == 'super_admin':
            from schools.models import School
            if not School.objects.filter(pk=value, is_active=True).exists():
                raise serializers.ValidationError("École introuvable ou inactive.")
            return value

        raise serializers.ValidationError("Vous n'êtes pas affilié à cette école.")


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
                ).count()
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

        user = CustomUser(**validated_data)
        # Rôle plateforme : garder readonly pour comptes école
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
