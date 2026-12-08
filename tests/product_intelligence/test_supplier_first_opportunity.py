from decimal import Decimal
from django.test import TestCase
from product_intelligence.models import Supplier
from product_intelligence.services.supplier_first_opportunity import SupplierFirstOpportunityService


class SupplierFirstOpportunityTests(TestCase):

    def setUp(self):
        Supplier.objects.create(name='CJdropshipping', country='CN')

    def build_result(self, decision):
        return dict(decision='ACCEPT', ai_decision=decision, reason='Analyse favorable', commercial_name='Produit commercial', commercial_description='Description commerciale', category_path=['Maison & Cuisine', 'Ustensiles', 'Accessoires'], category_reason='Categorie adaptee', candidate=dict(product_name='Produit test', supplier_product_id='PID123', selected_variant_id='VID123', selected_variant_price=10, supplier_currency='EUR', supplier_stock=100, supplier_product_url='https://example.com/product', competitors=[]), shipping=dict(cost=2, currency='EUR', shipping_days=8), financial=dict(status='ready_for_opportunity', dossier=dict(decision_price=Decimal('30.00'), market={}), base_cost=dict(purchase_converted=Decimal('10.00'), shipping_converted=Decimal('2.00')), cost_analysis=dict(vat_amount=Decimal('5.00'), import_duty=Decimal('0.00'), payment_fee=Decimal('0.70'), return_reserve=Decimal('1.50'), safety_reserve=Decimal('1.50'), projected_profit=Decimal('9.30'), projected_margin_rate=Decimal('31.00'))))

    def test_creates_recommended_opportunity(self):
        opportunity = SupplierFirstOpportunityService.create(self.build_result('recommend'))
        opportunity.refresh_from_db()
        self.assertEqual(opportunity.status, 'review')
        self.assertEqual(opportunity.ai_recommendation.decision, 'recommend')
        self.assertEqual(opportunity.supplier_offer.supplier_product_id, 'VID123')
        self.assertEqual(opportunity.category.name, 'Accessoires')
        self.assertEqual(opportunity.ai_recommendation.commercial_name, 'Produit commercial')

    def test_creates_opportunity_with_reservations(self):
        opportunity = SupplierFirstOpportunityService.create(self.build_result('study'))
        opportunity.refresh_from_db()
        self.assertEqual(opportunity.status, 'review')
        self.assertEqual(opportunity.ai_recommendation.decision, 'recommend_with_reservations')
        self.assertIsNotNone(opportunity.category)

    def test_orchestrator_creates_ten_opportunities(self):
        from unittest.mock import Mock
        from product_intelligence.models import ProductOpportunity
        from product_intelligence.services.supplier_first_orchestrator import SupplierFirstOrchestratorService
        candidates = [dict(family=f, supplier_product_id=f+str(i)) for f,n in [('A',5),('B',3),('C',2)] for i in range(n)]
        discovery = Mock()
        discovery.discover.return_value = dict(candidates=candidates)
        qualification = Mock()
        def qualify(candidate):
            result = self.build_result('study' if candidate['family']=='C' else 'recommend')
            pid = candidate['supplier_product_id']
            result['candidate'].update(supplier_product_id=pid, selected_variant_id='VID'+pid)
            return result
        qualification.qualify.side_effect = qualify
        accepted = SupplierFirstOrchestratorService(discovery, qualification).run({})
        self.assertEqual({f:len(v) for f,v in accepted.items()}, dict(A=5,B=3,C=2))
        self.assertEqual(ProductOpportunity.objects.count(),10)
        self.assertTrue(all(r.get('opportunity_id') for v in accepted.values() for r in v))
        self.assertEqual(qualification.qualify.call_count,10)
        self.assertEqual(discovery.discover.call_count,1)
