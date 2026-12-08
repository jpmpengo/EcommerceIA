from decimal import Decimal
from types import SimpleNamespace


class SupplierFirstOfferAdapter:

    @staticmethod
    def build(candidate, shipping):
        price = candidate.get('selected_variant_price')
        currency = candidate.get('supplier_currency')
        if price is None or not currency or not shipping or shipping.get('cost') is None:
            raise ValueError('Donnees financieres fournisseur incompletes')
        if currency != shipping.get('currency'):
            raise ValueError('Devises achat et transport differentes')
        return SimpleNamespace(pk=None, supplier=SimpleNamespace(name='CJdropshipping', country='CN'), product_name=candidate['product_name'], product_description=candidate.get('functional_description'), purchase_price=Decimal(str(price)), currency=currency, shipping_cost=Decimal(str(shipping['cost'])), shipping_days=shipping.get('shipping_days'), shipping_country=shipping.get('shipping_country'), shipping_method=shipping.get('method'), customs_included=shipping.get('customs_included'), free_shipping=Decimal(str(shipping['cost'])) == 0, stock=candidate.get('supplier_stock'), stock_country='CN', shipping_weight_grams=candidate.get('selected_variant_weight_grams'), supplier_product_id=candidate.get('selected_variant_id'), supplier_parent_product_id=candidate.get('supplier_product_id'), supplier_sku=candidate.get('selected_variant_sku'), product_url=candidate.get('supplier_product_url'), variant_features=candidate.get('selected_variant_features') or {})


    @classmethod
    def persist(cls, result):
        from product_intelligence.models import Supplier, SupplierOffer
        from products.services.category_validation import CategoryValidationService
        if result.get("decision") != "ACCEPT" or not CategoryValidationService.validate(result.get("category_path")) or not (result.get("category_reason") or "").strip():
            raise ValueError("Offre non acceptee ou categorie invalide")
        candidate = result["candidate"]
        data = vars(cls.build(candidate, result["shipping"]))
        data.pop("pk")
        data["supplier"] = Supplier.objects.get(name="CJdropshipping", country="CN")
        for field in ("product_description", "shipping_country", "shipping_method", "supplier_sku", "product_url"):
            data[field] = data.get(field) or ""
        for field in ("documentation", "safety", "compliance"):
            data["functional_" + field + "_uncertainty"] = candidate.get(field + "_uncertainty")
        data["image_url"] = candidate.get("image_url") or ""
        return SupplierOffer.objects.create(**data)
