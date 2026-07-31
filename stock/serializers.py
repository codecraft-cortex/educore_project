"""
EduCore – Serializers Stocks
"""
from rest_framework import serializers

from core.serializers import TenantScopedFieldsMixin
from finances.models import Transaction
from .models import ArticleStock, MouvementStock


class ArticleStockSerializer(serializers.ModelSerializer):
    categorie_display = serializers.CharField(source='get_categorie_display', read_only=True)
    en_rupture = serializers.ReadOnlyField()

    class Meta:
        model = ArticleStock
        fields = [
            'id', 'nom', 'reference', 'categorie', 'categorie_display',
            'description', 'quantite_actuelle', 'seuil_alerte', 'en_rupture',
            'prix_achat', 'prix_vente', 'is_active',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Après création, la quantité ne se modifie que via MouvementStock.
        if self.instance is not None:
            self.fields['quantite_actuelle'].read_only = True

    def validate_quantite_actuelle(self, value):
        if value < 0:
            raise serializers.ValidationError("La quantité en stock ne peut pas être négative.")
        return value


class MouvementStockSerializer(TenantScopedFieldsMixin, serializers.ModelSerializer):
    article_nom = serializers.CharField(source='article.nom', read_only=True)
    type_mvt_display = serializers.CharField(source='get_type_mvt_display', read_only=True)
    enregistre_par_nom = serializers.CharField(
        source='enregistre_par.get_full_name', read_only=True, default=None
    )
    tenant_scoped_fields = {
        'article': lambda school: ArticleStock.objects.for_school(school),
        'transaction_liee': lambda school: Transaction.objects.for_school(school),
    }

    class Meta:
        model = MouvementStock
        fields = [
            'id', 'article', 'article_nom', 'type_mvt', 'type_mvt_display',
            'quantite', 'date_mvt', 'motif', 'enregistre_par', 'enregistre_par_nom',
            'transaction_liee', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'enregistre_par', 'date_mvt', 'created_at', 'updated_at']

    def validate_quantite(self, value):
        if value <= 0:
            raise serializers.ValidationError("La quantité doit être strictement positive.")
        return value
