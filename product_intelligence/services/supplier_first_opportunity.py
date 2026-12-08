from product_intelligence.models import OpportunityAIRecommendation
from product_intelligence.services.comparable_price_persistence import ComparablePricePersistenceService
from product_intelligence.services.supplier_first_comparable_summary import SupplierFirstComparableSummaryService
from django.db import transaction
from product_intelligence.services.supplier_first_offer_adapter import SupplierFirstOfferAdapter
from product_intelligence.services.supplier_offer_opportunity import SupplierOfferOpportunityService
from products.services.opportunity_category_assignment import OpportunityCategoryAssignmentService


class SupplierFirstOpportunityService:

    @classmethod
    @transaction.atomic
    def create(cls, result):
        financial = result["financial"]
        if financial.get("status") != "ready_for_opportunity":
            raise ValueError("Analyse financiere non validee")
        offer = SupplierFirstOfferAdapter.persist(result)
        comparables = SupplierFirstComparableSummaryService(result['candidate'].get('competitors', [])).retained_competitors('EUR')
        saved_prices = ComparablePricePersistenceService.save(supplier_offer=offer, results=comparables, search_query=offer.product_name, model_name='', qualification_status='retained')
        batch_id = saved_prices[0].collection_batch_id if saved_prices else None
        dossier = financial["dossier"]
        opportunity = SupplierOfferOpportunityService().create_analyzed_opportunity(offer=offer, decision_price=dossier["decision_price"], base_cost_result=financial["base_cost"], cost_result=financial["cost_analysis"], market_collection_batch_id=batch_id, market_summary=dossier.get("market", {}))
        if opportunity is None:
            raise ValueError("Creation opportunite impossible")
        if not OpportunityCategoryAssignmentService.assign(opportunity, result["category_path"], result["category_reason"]):
            raise ValueError("Affectation categorie impossible")
        OpportunityAIRecommendation.objects.create(opportunity=opportunity, decision='recommend_with_reservations' if result['ai_decision']=='study' else result['ai_decision'], summary=result.get('reason') or '', commercial_name=result.get('commercial_name') or '', commercial_description=result.get('commercial_description') or '', category_path=result['category_path'], category_reason=result['category_reason'])
        opportunity.status = 'review'
        opportunity.save(update_fields=['status'])
        return opportunity
