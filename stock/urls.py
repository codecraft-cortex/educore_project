"""
EduCore – URLs Stocks
"""
from django.urls import path, include
from rest_framework.routers import SimpleRouter
from .views import ArticleStockViewSet, MouvementStockViewSet, ImportStockArticlesView

router = SimpleRouter()
router.register(r'articles', ArticleStockViewSet, basename='article')
router.register(r'mouvements', MouvementStockViewSet, basename='mouvement')

urlpatterns = [
    path('articles/import/', ImportStockArticlesView.as_view(), name='stock-articles-import'),
] + router.urls
