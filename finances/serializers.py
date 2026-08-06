"""
EduCore – Serializers Finances
"""
from rest_framework import serializers
from .models import FeeType, Transaction


class FeeTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model  = FeeType
        fields = ['id', 'name', 'amount', 'description', 'is_active', 'is_recurring', 'created_at']
        read_only_fields = ['id', 'created_at']


class TransactionListSerializer(serializers.ModelSerializer):
    """Serializer léger pour les listes."""
    student_nom     = serializers.CharField(source='student.nom_complet', read_only=True)
    student_matricule = serializers.CharField(source='student.matricule', read_only=True)
    fee_type_nom    = serializers.CharField(source='fee_type.name', read_only=True)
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
            student = Student.objects.for_school(school).get(pk=value, is_active=True)
            return value
        except Student.DoesNotExist:
            raise serializers.ValidationError("Élève introuvable dans cette école.")

    def validate_fee_type_id(self, value):
        request = self.context.get('request')
        school  = getattr(request, 'school', None)
        try:
            FeeType.objects.for_school(school).get(pk=value, is_active=True)
            return value
        except FeeType.DoesNotExist:
            raise serializers.ValidationError("Type de frais introuvable dans cette école.")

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
