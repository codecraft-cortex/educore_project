"""
EduCore – Tests P3 : intégrité stock (JWT)
"""
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings

from core.tests.helpers import auth_client, make_school, make_user
from stock.models import ArticleStock, MouvementStock
from stock.services import (
    apply_mouvement_create,
    apply_mouvement_update,
    apply_mouvement_delete,
)


class StockIntegrityServiceTests(TestCase):
    def setUp(self):
        self.school = make_school('École Stock', 'stock-p3')
        self.user = make_user('stock_acc', school=self.school, role='accountant')
        self.article = ArticleStock.objects.create(
            school=self.school, nom='Blouse', reference='BL-01',
            quantite_actuelle=10,
        )

    def test_sortie_refuse_stock_negatif(self):
        mvt = MouvementStock(
            school=self.school, article=self.article,
            type_mvt='sortie', quantite=15, enregistre_par=self.user,
        )
        with self.assertRaises(ValidationError):
            apply_mouvement_create(mvt)
        self.article.refresh_from_db()
        self.assertEqual(self.article.quantite_actuelle, 10)

    def test_entree_augmente_stock(self):
        mvt = MouvementStock(
            school=self.school, article=self.article,
            type_mvt='entree', quantite=5, enregistre_par=self.user,
        )
        apply_mouvement_create(mvt)
        self.article.refresh_from_db()
        self.assertEqual(self.article.quantite_actuelle, 15)

    def test_update_reverse_ancien_delta(self):
        mvt = MouvementStock(
            school=self.school, article=self.article,
            type_mvt='sortie', quantite=3, enregistre_par=self.user,
        )
        apply_mouvement_create(mvt)
        previous = {
            'article_id': mvt.article_id,
            'type_mvt': mvt.type_mvt,
            'quantite': mvt.quantite,
        }
        mvt.quantite = 1
        apply_mouvement_update(mvt, previous=previous)
        self.article.refresh_from_db()
        self.assertEqual(self.article.quantite_actuelle, 9)

    def test_delete_restaure_stock(self):
        mvt = MouvementStock(
            school=self.school, article=self.article,
            type_mvt='entree', quantite=4, enregistre_par=self.user,
        )
        apply_mouvement_create(mvt)
        apply_mouvement_delete(mvt)
        self.article.refresh_from_db()
        self.assertEqual(self.article.quantite_actuelle, 10)
        self.assertFalse(MouvementStock.objects.filter(pk=mvt.pk).exists())


@override_settings(ALLOWED_HOSTS=['*'])
class StockAPITests(TestCase):
    def setUp(self):
        self.school = make_school('École Stock API', 'stock-api')
        self.admin = make_user('stock_admin', school=self.school, role='admin')
        self.accountant = make_user('stock_acc_api', school=self.school, role='accountant')
        self.article = ArticleStock.objects.create(
            school=self.school, nom='Cahier', reference='CA-01',
            quantite_actuelle=5,
        )
        self.client = auth_client(self.admin, school=self.school, role='admin')
        self.acc_client = auth_client(
            self.accountant, school=self.school, role='accountant',
        )

    def test_api_refuse_sortie_excessive(self):
        response = self.client.post(
            '/api/stock/mouvements/',
            {'article': self.article.id, 'type_mvt': 'sortie', 'quantite': 20},
            format='json',
        )
        self.assertEqual(response.status_code, 400)
        self.article.refresh_from_db()
        self.assertEqual(self.article.quantite_actuelle, 5)

    def test_api_quantite_actuelle_readonly_on_update(self):
        response = self.client.patch(
            f'/api/stock/articles/{self.article.id}/',
            {'quantite_actuelle': 999},
            format='json',
        )
        self.assertEqual(response.status_code, 200)
        self.article.refresh_from_db()
        self.assertEqual(self.article.quantite_actuelle, 5)

    def test_accountant_can_read_but_not_write(self):
        read = self.acc_client.get('/api/stock/articles/')
        self.assertEqual(read.status_code, 200)
        write = self.acc_client.post(
            '/api/stock/mouvements/',
            {'article': self.article.id, 'type_mvt': 'entree', 'quantite': 1},
            format='json',
        )
        self.assertEqual(write.status_code, 403)
