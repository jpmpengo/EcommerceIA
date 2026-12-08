from types import SimpleNamespace

from product_intelligence.services.cj_shipping_estimator import CJShippingEstimator


class SupplierFirstLogisticsService:
    def __init__(self, client):
        self.client = client
        self.shipping_estimator = CJShippingEstimator(client=client, origin_country='CN')

    def get_variants(self, candidate):
        return self.client.get_product_variants(product_id=candidate['supplier_product_id'])

    def estimate_shipping(self, candidate, variant, destination_country, free_shipping=None):
        offer = SimpleNamespace(
            supplier=SimpleNamespace(name='CJdropshipping'),
            supplier_product_id=variant['vid'],
            supplier_parent_product_id=candidate['supplier_product_id'],
            stock_country='CN',
            shipping_weight_grams=variant.get('variantWeight'),
            free_shipping=free_shipping,
        )
        return self.shipping_estimator.estimate(offer=offer, destination_country=destination_country, quantity=1)

    def estimate_selected_variant(self, candidate, destination_country, free_shipping=None):
        if not candidate.get("selected_variant_id"):
            return None
        variant = {
            "vid": candidate["selected_variant_id"],
            "variantWeight": candidate.get("selected_variant_weight_grams"),
        }
        return self.estimate_shipping(candidate, variant, destination_country, free_shipping=free_shipping)
