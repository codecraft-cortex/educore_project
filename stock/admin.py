"""
EduCore – Admin Stocks
"""
from django.contrib import admin
from .models import ArticleStock, MouvementStock


@admin.register(ArticleStock)
class ArticleStockAdmin(admin.ModelAdmin):
    list_display = ('nom', 'reference', 'categorie', 'quantite_actuelle', 'prix_vente', 'is_active', 'school')
    list_filter = ('categorie', 'is_active', 'school')
    search_fields = ('nom', 'reference', 'school__name')


@admin.register(MouvementStock)
class MouvementStockAdmin(admin.ModelAdmin):
    list_display = ('article', 'type_mvt', 'quantite', 'date_mvt', 'enregistre_par', 'school')
    list_filter = ('type_mvt', 'school')
    search_fields = ('article__nom', 'enregistre_par__username', 'school__name')
