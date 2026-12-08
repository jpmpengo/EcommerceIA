from product_intelligence.services.supplier_first_product_data import SupplierFirstProductDataService
from product_intelligence.services.supplier_first_offer_adapter import SupplierFirstOfferAdapter
from product_intelligence.services.supplier_first_comparable_summary import SupplierFirstComparableSummaryService
from product_intelligence.services.supplier_offer_analysis_runner import SupplierOfferAnalysisRunner
from product_intelligence.services.supplier_first_decision import SupplierFirstDecisionService


class SupplierFirstQualificationService:

    def __init__(self, logistics, engine, comparable_search):
        self.comparable_search = comparable_search
        self.logistics = logistics
        self.financial = SupplierOfferAnalysisRunner()
        self.decision = SupplierFirstDecisionService(engine)

    def qualify(self, candidate):
        result = dict(candidate=candidate, shipping=None, financial=None, decision='REJECT', reason=None)
        candidate = dict(candidate)
        try:
            variant_id, data = SupplierFirstProductDataService(self.logistics.client).retrieve_prepared(candidate)
        except ValueError as exc:
            result['reason'] = str(exc)
            return result
        candidate.update(image_url=data.get("image_url") or "", selected_variant_id=variant_id, selected_variant_price=data['purchase_price'], supplier_currency=data['currency'], selected_variant_weight_grams=data['shipping_weight_grams'], selected_variant_sku=data['supplier_sku'], selected_variant_features=data['variant_features'], functional_description=data['product_description'], supplier_product_url=data['product_url'], supplier_stock=data['stock'], supplier_free_shipping=data['free_shipping'])
        candidate['competitors'] = self.comparable_search.search(candidate)
        result['candidate'] = candidate
        shipping = self.logistics.estimate_selected_variant(candidate, 'FR', free_shipping=candidate.get('supplier_free_shipping'))
        result['shipping'] = shipping
        try:
            offer = SupplierFirstOfferAdapter.build(candidate, shipping)
        except ValueError as exc:
            result['reason'] = str(exc)
            return result
        financial = self.financial.process(offer, create=False, summary_service=SupplierFirstComparableSummaryService(candidate.get('competitors', [])))
        result['financial'] = financial
        result.update(self.decision.decide(candidate, financial))
        return result
