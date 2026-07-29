"""
Gescole – Modèles Stocks
Gestion des uniformes, fournitures, etc.
"""
from django.db import models
from core.models import TenantModel


class ArticleStock(TenantModel):
    """
    Article géré en stock.
    """
    CATEGORIE_CHOICES = [
        ('uniforme', 'Uniforme / Tenue'),
        ('livre',    'Livre / Manuel'),
        ('materiel', 'Matériel didactique'),
        ('fourniture','Fourniture de bureau'),
        ('autre',    'Autre'),
    ]

    nom         = models.CharField(max_length=150, verbose_name="Nom de l'article")
    reference   = models.CharField(max_length=50, blank=True, verbose_name="Référence")
    categorie   = models.CharField(max_length=20, choices=CATEGORIE_CHOICES, default='uniforme')
    description = models.TextField(blank=True)
    
    # Gestion du stock
    quantite_actuelle = models.IntegerField(default=0, verbose_name="Quantité en stock")
    seuil_alerte      = models.PositiveIntegerField(default=10, verbose_name="Seuil d'alerte (rupture)")
    
    # Tarification
    prix_achat  = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Prix d'achat unitaire")
    prix_vente  = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Prix de vente unitaire")

    is_active   = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Article"
        verbose_name_plural = "Articles"
        ordering = ['nom']
        unique_together = [('school', 'nom', 'reference')]

    def __str__(self):
        return f"{self.nom} (Réf: {self.reference}) - Stock: {self.quantite_actuelle}"
        
    @property
    def en_rupture(self):
        return self.quantite_actuelle <= self.seuil_alerte


class MouvementStock(TenantModel):
    """
    Entrée ou sortie de stock.
    """
    TYPE_MOUVEMENT_CHOICES = [
        ('entree', 'Entrée (Achat/Don)'),
        ('sortie', 'Sortie (Vente/Perte/Utilisation)'),
        ('retour', 'Retour'),
    ]
    
    article     = models.ForeignKey(ArticleStock, on_delete=models.CASCADE, related_name='mouvements')
    type_mvt    = models.CharField(max_length=15, choices=TYPE_MOUVEMENT_CHOICES, default='entree', verbose_name="Type de mouvement")
    quantite    = models.PositiveIntegerField(verbose_name="Quantité")
    date_mvt    = models.DateTimeField(auto_now_add=True, verbose_name="Date du mouvement")
    motif       = models.CharField(max_length=200, blank=True, verbose_name="Motif / Observations")
    enregistre_par = models.ForeignKey(
        'accounts.CustomUser', on_delete=models.SET_NULL, null=True,
        related_name='mouvements_stock', verbose_name="Enregistré par"
    )
    
    # Lien éventuel avec une transaction financière (ex: vente d'uniforme)
    transaction_liee = models.ForeignKey(
        'finances.Transaction', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='mouvements_stock', verbose_name="Transaction financière liée"
    )

    class Meta:
        verbose_name = "Mouvement de stock"
        verbose_name_plural = "Mouvements de stock"
        ordering = ['-date_mvt']

    def __str__(self):
        return f"{self.get_type_mvt_display()} - {self.quantite}x {self.article.nom}"

    def save(self, *args, **kwargs):
        is_new = self.pk is None
        super().save(*args, **kwargs)
        
        # Mettre à jour la quantité de l'article si c'est un nouveau mouvement
        if is_new:
            if self.type_mvt in ['entree', 'retour']:
                self.article.quantite_actuelle += self.quantite
            elif self.type_mvt == 'sortie':
                self.article.quantite_actuelle -= self.quantite
            self.article.save(update_fields=['quantite_actuelle'])
