"""
EduCore – Mixins serializers multi-tenant
"""
from rest_framework import serializers


class ImportExcelFileSerializer(serializers.Serializer):
    """Serializer générique pour l'import Excel (fichier .xlsx / .xls)."""
    fichier = serializers.FileField()

    def validate_fichier(self, value):
        ext = value.name.split('.')[-1].lower()
        if ext not in ('xlsx', 'xls'):
            raise serializers.ValidationError(
                'Format non supporté. Utilisez Excel (.xlsx ou .xls).'
            )
        if value.size > 5 * 1024 * 1024:
            raise serializers.ValidationError('Fichier trop volumineux (max 5 Mo).')
        return value


class TenantScopedFieldsMixin:
    """
    Restreint les querysets des champs FK/M2M au tenant courant (mode fail-closed).

    Usage:
        class MySerializer(TenantScopedFieldsMixin, serializers.ModelSerializer):
            tenant_scoped_fields = {
                'classe': lambda school: Classe.objects.for_school(school),
                'titulaire': lambda school: CustomUser.objects.filter(
                    memberships__school=school, memberships__is_active=True,
                ).distinct(),
            }
    """

    tenant_scoped_fields = {}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get('request')
        school = getattr(request, 'school', None) if request else None
        if school is None and getattr(self, 'instance', None) is not None:
            school = getattr(self.instance, 'school', None)

        for field_name, queryset_factory in self.tenant_scoped_fields.items():
            field = self.fields.get(field_name)
            if field is None:
                continue
            target_field = (
                field.child_relation
                if hasattr(field, 'child_relation') and field.child_relation is not None
                else field
            )
            if not hasattr(target_field, 'queryset') or target_field.queryset is None:
                continue
            if school is None:
                # Fail-closed : aucun objet cross-tenant accessible sans contexte école
                target_field.queryset = target_field.queryset.none()
            else:
                target_field.queryset = queryset_factory(school)
