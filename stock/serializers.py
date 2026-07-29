"""
Gescole – Serializers Stocks
"""
from rest_framework import serializers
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


class MouvementStockSerializer(serializers.ModelSerializer):
    article_nom = serializers.CharField(source='article.nom', read_only=True)
    type_mvt_display = serializers.CharField(source='get_type_mvt_display', read_only=True)
    enregistre_par_nom = serializers.CharField(
        source='enregistre_par.get_full_name', read_only=True, default=None
    )

    class Meta:
        model = MouvementStock
        fields = [
            'id', 'article', 'article_nom', 'type_mvt', 'type_mvt_display',
            'quantite', 'date_mvt', 'motif', 'enregistre_par', 'enregistre_par_nom',
            'transaction_liee', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'enregistre_par', 'date_mvt', 'created_at', 'updated_at']
