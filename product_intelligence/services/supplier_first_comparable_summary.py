from decimal import Decimal
from types import SimpleNamespace

from product_intelligence.services.comparable_price_summary import ComparablePriceSummaryService
from product_intelligence.services.comparable_price_qualification import ComparablePriceQualificationService


class SupplierFirstComparableSummaryService:

    def __init__(self, competitors):
        self.competitors = competitors

    def retained_competitors(self, currency):
        results = []
        observed_urls = set()
        for competitor in self.competitors:
            price = competitor.get('observed_price')
            url = competitor.get('source_url') or ''
            if price is None or price <= 0 or competitor.get('currency') != currency or not url.strip():
                continue
            if not competitor.get('product_name') or not competitor.get('evidence'):
                continue
            normalized_url = ComparablePriceQualificationService._normalize_source_url(url)
            if normalized_url in observed_urls:
                continue
            observed_urls.add(normalized_url)
            results.append(competitor)
        return results

    def summarize(self, supplier_offer, currency):
        items = []
        for competitor in self.retained_competitors(currency):
            price = competitor['observed_price']
            url = competitor['source_url']
            shipping_cost = competitor.get('shipping_cost')
            items.append(SimpleNamespace(observed_price=Decimal(str(price)), currency=currency, source_url=url, commercial_segment=competitor.get('commercial_segment', 'unclassified'), collection_batch_id=None, shipping_days_min=competitor.get('shipping_days_min'), shipping_days_max=competitor.get('shipping_days_max'), shipping_cost=Decimal(str(shipping_cost)) if shipping_cost is not None else None, shipping_currency=competitor.get('shipping_currency'), free_shipping=competitor.get('free_shipping'), shipping_destination_country=competitor.get('shipping_destination_country'), shipping_evidence=competitor.get('shipping_evidence') or ''))
        return ComparablePriceSummaryService.summarize_items(items, currency)
