"""
EduCore – Serializers Finances
"""
from decimal import Decimal

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction as db_transaction
from rest_framework import serializers

from .models import FeeType, Transaction
from .services.pension import (
    _tr, sync_fee_class_amounts, sync_fee_niveau_amounts, sync_pension_installments,
)


class FeeInstallmentSerializer(serializers.Serializer):
    id = serializers.IntegerField(required=False, allow_null=True)
    name = serializers.CharField(max_length=100)
    amount = serializers.DecimalField(max_digits=10, decimal_places=2)
    sort_order = serializers.IntegerField(required=False, min_value=0)
    is_active = serializers.BooleanField(required=False, default=True)
    due_month = serializers.IntegerField(required=False, allow_null=True, min_value=1, max_value=12)
    due_year = serializers.IntegerField(required=False, allow_null=True, min_value=2000, max_value=2100)


class FeeClassAmountSerializer(serializers.Serializer):
    classe_id = serializers.IntegerField()
    amount = serializers.DecimalField(max_digits=10, decimal_places=2, allow_null=True)


class FeeNiveauAmountSerializer(serializers.Serializer):
    niveau_id = serializers.IntegerField()
    amount = serializers.DecimalField(max_digits=10, decimal_places=2, allow_null=True)


class FeeTypeSerializer(serializers.ModelSerializer):
    display_name = serializers.CharField(read_only=True)
    is_payable = serializers.SerializerMethodField()
    parent_id = serializers.IntegerField(source='parent.id', read_only=True, allow_null=True)
    parent_name = serializers.CharField(source='parent.name', read_only=True, allow_null=True)
    installments = serializers.SerializerMethodField()
    class_amounts = serializers.SerializerMethodField()
    niveau_amounts = serializers.SerializerMethodField()
    # Write-only nested (création / maj pension)
    installments_data = FeeInstallmentSerializer(
        many=True, required=False, write_only=True,
    )
    class_amounts_data = FeeClassAmountSerializer(
        many=True, required=False, write_only=True,
    )
    niveau_amounts_data = FeeNiveauAmountSerializer(
        many=True, required=False, write_only=True,
    )

    class Meta:
        model = FeeType
        fields = [
            'id', 'name', 'display_name', 'amount', 'description',
            'is_active', 'is_recurring', 'category',
            'parent_id', 'parent_name', 'sort_order',
            'is_payable', 'installments', 'installments_data',
            'class_amounts', 'class_amounts_data',
            'niveau_amounts', 'niveau_amounts_data',
            'created_at',
        ]
        read_only_fields = [
            'id', 'created_at', 'display_name', 'is_payable',
            'parent_id', 'parent_name', 'class_amounts', 'niveau_amounts',
        ]

    def get_is_payable(self, obj):
        return obj.is_payable()

    def get_installments(self, obj):
        if obj.parent_id or obj.category != FeeType.CATEGORY_PENSION:
            return []
        children = obj.installments.all().order_by('sort_order', 'name')
        # Prefetch may already filter; include inactive for admin UI
        return [
            {
                'id': c.id,
                'name': c.name,
                'amount': str(c.amount),
                'sort_order': c.sort_order,
                'is_active': c.is_active,
                'is_payable': c.is_payable(),
                'display_name': c.display_name,
                'due_month': c.due_month,
                'due_year': c.due_year,
            }
            for c in children
        ]

    def get_class_amounts(self, obj):
        if obj.parent_id:
            return []
        rows = obj.class_amounts.all()
        return [
            {
                'classe_id': r.classe_id,
                'classe_nom': r.classe.nom if r.classe_id else '',
                'amount': str(r.amount),
            }
            for r in rows
        ]

    def get_niveau_amounts(self, obj):
        if obj.parent_id:
            return []
        rows = obj.niveau_amounts.all()
        return [
            {
                'niveau_id': r.niveau_id,
                'niveau_nom': r.niveau.nom if r.niveau_id else '',
                'amount': str(r.amount),
            }
            for r in rows
        ]

    def validate_amount(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError(_tr(
                "Le montant ne peut pas être négatif.",
                "Amount cannot be negative.",
            ))
        return value

    def to_internal_value(self, data):
        mutable = data.copy() if hasattr(data, 'copy') else dict(data)
        if 'installments' in mutable and 'installments_data' not in mutable:
            mutable['installments_data'] = mutable.pop('installments')
        if 'class_amounts' in mutable and 'class_amounts_data' not in mutable:
            mutable['class_amounts_data'] = mutable.pop('class_amounts')
        if 'niveau_amounts' in mutable and 'niveau_amounts_data' not in mutable:
            mutable['niveau_amounts_data'] = mutable.pop('niveau_amounts')
        return super().to_internal_value(mutable)

    def validate(self, attrs):
        category = attrs.get('category', getattr(self.instance, 'category', FeeType.CATEGORY_STANDARD))
        installments = attrs.get('installments_data')
        amount = attrs.get('amount', getattr(self.instance, 'amount', None))

        if installments is not None:
            if category != FeeType.CATEGORY_PENSION:
                raise serializers.ValidationError({
                    'installments': _tr(
                        "Les tranches ne s'appliquent qu'à une pension.",
                        "Installments only apply to tuition.",
                    ),
                })
            active = [i for i in installments if i.get('is_active', True)]
            if active:
                total = sum(Decimal(str(i['amount'])) for i in active)
                if amount is not None and total != Decimal(str(amount)):
                    raise serializers.ValidationError({
                        'installments': _tr(
                            f"La somme des tranches ({total} FCFA) doit être égale "
                            f"au montant de la pension ({amount} FCFA).",
                            f"Installments total ({total} FCFA) must equal "
                            f"tuition amount ({amount} FCFA).",
                        ),
                    })
        return attrs

    def _sync_nested(self, obj, installments, class_amounts, niveau_amounts):
        if installments is not None:
            if obj.category != FeeType.CATEGORY_PENSION or obj.parent_id:
                raise serializers.ValidationError({
                    'installments': _tr(
                        "Les tranches ne s'appliquent qu'à une pension.",
                        "Installments only apply to tuition.",
                    ),
                })
            try:
                sync_pension_installments(obj, installments)
            except DjangoValidationError as exc:
                raise serializers.ValidationError(
                    {'installments': exc.messages if hasattr(exc, 'messages') else str(exc)}
                ) from exc
        if class_amounts is not None:
            if obj.parent_id or obj.category != FeeType.CATEGORY_PENSION:
                raise serializers.ValidationError({
                    'class_amounts': _tr(
                        "Les montants par classe s'appliquent à une pension.",
                        "Per-class amounts apply to tuition only.",
                    ),
                })
            try:
                sync_fee_class_amounts(obj, class_amounts)
            except DjangoValidationError as exc:
                raise serializers.ValidationError(
                    {'class_amounts': exc.messages if hasattr(exc, 'messages') else str(exc)}
                ) from exc
        if niveau_amounts is not None:
            if obj.parent_id or obj.category != FeeType.CATEGORY_PENSION:
                raise serializers.ValidationError({
                    'niveau_amounts': _tr(
                        "Les montants par niveau s'appliquent à une pension.",
                        "Per-level amounts apply to tuition only.",
                    ),
                })
            try:
                sync_fee_niveau_amounts(obj, niveau_amounts)
            except DjangoValidationError as exc:
                raise serializers.ValidationError(
                    {'niveau_amounts': exc.messages if hasattr(exc, 'messages') else str(exc)}
                ) from exc

    def create(self, validated_data):
        installments = validated_data.pop('installments_data', None)
        class_amounts = validated_data.pop('class_amounts_data', None)
        niveau_amounts = validated_data.pop('niveau_amounts_data', None)
        with db_transaction.atomic():
            obj = FeeType.objects.create(**validated_data)
            self._sync_nested(obj, installments, class_amounts, niveau_amounts)
        return obj

    def update(self, instance, validated_data):
        installments = validated_data.pop('installments_data', None)
        class_amounts = validated_data.pop('class_amounts_data', None)
        niveau_amounts = validated_data.pop('niveau_amounts_data', None)
        # Les tranches ne deviennent pas des pensions via PATCH
        if instance.parent_id and 'category' in validated_data:
            validated_data.pop('category', None)

        with db_transaction.atomic():
            for attr, value in validated_data.items():
                setattr(instance, attr, value)
            instance.save()
            self._sync_nested(instance, installments, class_amounts, niveau_amounts)
            instance.refresh_from_db()
        return instance

class TransactionListSerializer(serializers.ModelSerializer):
    """Serializer léger pour les listes."""
    student_nom     = serializers.CharField(source='student.nom_complet', read_only=True)
    student_matricule = serializers.CharField(source='student.matricule', read_only=True)
    fee_type_nom    = serializers.SerializerMethodField()
    recorded_by_nom = serializers.SerializerMethodField()
    status_display  = serializers.CharField(source='get_status_display', read_only=True)
    payment_method_display = serializers.CharField(source='get_payment_method_display', read_only=True)

    class Meta:
        model  = Transaction
        fields = [
            'id', 'uuid', 'receipt_number', 'tx_type',
            'student', 'student_nom', 'student_matricule',
            'fee_type', 'fee_type_nom',
            'amount', 'payment_method', 'payment_method_display',
            'recorded_by', 'recorded_by_nom',
            'status', 'status_display',
            'academic_year', 'signed_at', 'created_at',
            'reverses_tx', 'cancelled_by_tx',
        ]

    def get_fee_type_nom(self, obj):
        return obj.fee_type.display_name if obj.fee_type_id else ''

    def get_recorded_by_nom(self, obj):
        return obj.recorded_by.get_full_name() or obj.recorded_by.username


class TransactionDetailSerializer(TransactionListSerializer):
    """Serializer complet pour le détail (inclut hash/signature)."""
    class Meta(TransactionListSerializer.Meta):
        fields = TransactionListSerializer.Meta.fields + [
            'previous_hash', 'hash', 'signature', 'payload_json',
            'notes', 'offline_uuid',
        ]


class CreateTransactionSerializer(serializers.Serializer):
    """Serializer pour la création d'une transaction."""
    student_id     = serializers.IntegerField()
    fee_type_id    = serializers.IntegerField()
    amount         = serializers.DecimalField(max_digits=10, decimal_places=2)
    payment_method = serializers.ChoiceField(choices=Transaction.PAYMENT_METHOD_CHOICES)
    notes          = serializers.CharField(required=False, allow_blank=True, default='')
    offline_uuid   = serializers.UUIDField(required=False, allow_null=True)

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Le montant doit être supérieur à 0.")
        return value

    def validate_student_id(self, value):
        request = self.context.get('request')
        school  = getattr(request, 'school', None)
        from students.models import Student
        try:
            Student.objects.for_school(school).get(pk=value, is_active=True)
            return value
        except Student.DoesNotExist:
            raise serializers.ValidationError("Élève introuvable dans cette école.")

    def validate_fee_type_id(self, value):
        request = self.context.get('request')
        school  = getattr(request, 'school', None)
        try:
            fee = FeeType.objects.for_school(school).select_related('parent').get(
                pk=value, is_active=True,
            )
        except FeeType.DoesNotExist:
            raise serializers.ValidationError("Type de frais introuvable dans cette école.")
        if not fee.is_payable():
            raise serializers.ValidationError(
                "Ce type de frais n'est pas encaissable directement. "
                "Sélectionnez une tranche de la pension."
            )
        self.context['_fee_type'] = fee
        return value

    def validate(self, data):
        """Vérifier que le module finances est disponible sur ce plan."""
        request = self.context.get('request')
        school  = getattr(request, 'school', None)
        if school:
            sub = getattr(school, 'subscription', None)
            if sub and not sub.has_finance_module:
                raise serializers.ValidationError(
                    "Le module financier n'est pas disponible sur votre plan. "
                    "Passez au plan Standard ou supérieur."
                )
        return data


class CancelTransactionSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500, required=False, allow_blank=True, default='')
