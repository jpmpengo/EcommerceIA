from types import SimpleNamespace
from product_intelligence.services.comparable_price_search import ComparablePriceSearchService


class SupplierFirstComparableSearchService:

    def __init__(self, client):
        self.search_service = ComparablePriceSearchService(client)

    def search(self, candidate):
        features = candidate.get('selected_variant_features') or {}
        if not isinstance(features, dict):
            features = {'description': features}
        offer = SimpleNamespace(product_name=candidate['product_name'], product_description=candidate.get('functional_description') or '', variant_features=features, product_idea=SimpleNamespace(name=candidate['product_name'], countries=['FR', 'BE', 'ES']))
        return self.search_service.search(offer).get('comparables', [])
