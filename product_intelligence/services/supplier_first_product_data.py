from product_intelligence.services.variant_features import VariantFeaturesService
from product_intelligence.services.cj_supplier_offer import CJSupplierOfferService


class SupplierFirstProductDataService:

    def __init__(self, client):
        self.client = client

    def retrieve(self, candidate):
        product_id = candidate['supplier_product_id']
        detail = self.client.get_product_detail(product_id=product_id)
        if not detail:
            raise ValueError('Produit CJ introuvable')
        product = self.client.normalize_product(detail)
        variants = self.client.get_product_variants(product_id=product_id)
        return product, variants

    def retrieve_prepared(self, candidate, offer_service=None):
        product, variants = self.retrieve(candidate)
        variant_id = candidate.get('selected_variant_id')
        variant = next((v for v in variants if variant_id and str(v.get('vid')) == str(variant_id)), None)
        if variant is None:
            raise ValueError('Variante CJ non identifiee')
        stock = self.client.get_variant_stock(variant_id=variant['vid'], country_code='CN')
        service = offer_service or CJSupplierOfferService(variant_features_service=VariantFeaturesService())
        return service.prepare_variant_data(product, variant, stock, stock_country='CN')
