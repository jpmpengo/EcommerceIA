from decimal import Decimal
from unittest.mock import Mock, patch
from django.test import TestCase
from product_intelligence.models import ProductIdea, ProductOpportunity, Supplier, SupplierOffer
from product_intelligence.services.opportunity_competition_study_completion import OpportunityCompetitionStudyCompletionService


class OpportunityCompetitionStudyCompletionTests(TestCase):
    def test_updates_saturation_without_changing_economic_data(self):
        idea = ProductIdea.objects.create(name="Produit test", customer_problem="Probleme", target_customer="Client", reason_to_study="Raison", countries=["FR"])
        supplier = Supplier.objects.create(name="Fournisseur test")
        offer = SupplierOffer.objects.create(product_idea=idea, supplier=supplier, product_name="Produit test", purchase_price=Decimal("10.00"), customs_included=True)
        opportunity = ProductOpportunity.objects.create(name="Produit test", source_name="Test", supplier_offer=offer, supplier_price=Decimal("10.00"), market_price=Decimal("30.00"), shipping_cost=Decimal("5.00"), other_costs=Decimal("3.00"), demand_score=65, competition_score=0, status="review")
        service = Mock()
        service.search.return_value = {"level": "moderate", "justification": "Preuves concurrentielles verifiees", "sources": ["https://example.org/produit"]}
        with patch("product_intelligence.services.product_idea_manual_analysis.ProductIdeaManualAnalysisService.build_saturation_service", return_value=service), patch("product_intelligence.services.opportunity_competition_study_completion.ComparablePriceSummaryService.summarize", return_value={"minimum_price": Decimal("25.00"), "median_price": Decimal("30.00"), "commercial_median_price": Decimal("30.00"), "maximum_price": Decimal("35.00"), "retained_count": 3, "source_domain_count": 3, "shipping_comparables": []}):
            result = OpportunityCompetitionStudyCompletionService.run(opportunity)
        opportunity.refresh_from_db()
        self.assertEqual(result["status"], "updated", str(result))
        self.assertEqual(opportunity.saturation_level, "moderate")
        self.assertEqual(opportunity.opportunity_score, 78)
        self.assertEqual(opportunity.supplier_price, Decimal("10.00"))
        self.assertEqual(opportunity.shipping_cost, Decimal("5.00"))
        self.assertEqual(opportunity.market_price, Decimal("30.00"))

    def test_missing_market_reference_triggers_comparable_research(self):
        self._check_missing_market_reference(True)

    def test_missing_market_reference_after_research_is_counted(self):
        self._check_missing_market_reference(False)

    def _check_missing_market_reference(self, resolved):
        idea = Mock(name='Produit test')
        opportunity = Mock(status='review')
        opportunity.supplier_offer.product_idea = idea
        service = Mock()
        service.search.return_value = dict(level='moderate')
        missing = dict(status='incomplete', reason='Reference de prix du marche indisponible : median')
        ready = dict(status='ready', recommended_price=30, other_costs=3, projected_profit=5, projected_margin_rate=20, opportunity_score=78)
        with patch('product_intelligence.services.product_idea_manual_analysis.ProductIdeaManualAnalysisService.build_saturation_service', return_value=service), patch('product_intelligence.services.opportunity_competition_study_completion.ComparablePriceSummaryService.summarize', side_effect=[{}, dict(commercial_median_price=30) if resolved else {}]) as summary, patch('product_intelligence.services.opportunity_competition_study_completion.OpportunityCommercialRecalculationService.calculate', side_effect=[missing, ready if resolved else missing]) as pricing, patch('product_intelligence.services.comparable_price_study_completion.ComparablePriceStudyCompletionService.run') as completion:
            result = OpportunityCompetitionStudyCompletionService.run(opportunity)
        completion.assert_called_once()
        self.assertEqual(completion.call_args.args[0], opportunity.supplier_offer)
        self.assertEqual(completion.call_args.args[1][0]['category'], 'comparable_prices')
        self.assertEqual(summary.call_count, 2)
        self.assertEqual(pricing.call_count, 2)
        self.assertEqual(result['status'], 'updated' if resolved else 'unresolved')
        if resolved:
            opportunity.save.assert_called_once()
        else:
            self.assertTrue(result['verification_performed'])
            opportunity.save.assert_not_called()
