from decimal import Decimal

from product_intelligence.models import (
    SupplierOffer,
)


class CJSupplierOfferService:

    def __init__(
        self,
        variant_features_service=None,
    ):
        self.variant_features_service = (
            variant_features_service
        )

    def create_offer(
        self,
        supplier,
        product,
    ):
        return SupplierOffer.objects.create(
            supplier=supplier,
            supplier_product_id=product.get(
                "external_id",
                "",
            ),
            product_name=product["name"],
            product_description=product.get("product_description") or "",
            purchase_price=Decimal(
                str(product["purchase_price"])
            ),
            shipping_cost=(
                Decimal(
                    str(
                        product[
                            "shipping_cost"
                        ]
                    )
                )
                if product.get(
                    "shipping_cost"
                ) is not None
                else None
            ),
            free_shipping=product.get(
                "free_shipping"
            ),
            currency=(
                product.get("currency")
                or "EUR"
            ),
            stock=product.get("stock"),
            stock_country=product.get(
                "stock_country",
                "",
            ),
            product_url=product.get(
                "product_url",
                "",
            ),
            image_url=product.get(
                "image_url",
                "",
            ),
        )

    def create_offer_from_variant(
        self,
        supplier,
        product,
        variant,
        stock,
        stock_country="",
        market_observation=None,
        product_idea=None,
        supplier_search_keyword="",
    ):
        variant_id, defaults = self.prepare_variant_data(product, variant, stock, stock_country, supplier_search_keyword)

        lookup = {
            "supplier": supplier,
            "supplier_product_id": variant_id,
        }

        if market_observation is not None:
            lookup["market_observation"] = (
                market_observation
            )

        if product_idea is not None:
            lookup["product_idea"] = (
                product_idea
            )

        offer, _ = (
            SupplierOffer.objects.update_or_create(
                **lookup,
                defaults=defaults,
            )
        )

        return offer

    def prepare_variant_data(self, product, variant, stock, stock_country='', supplier_search_keyword=''):
        variant_features = {}

        if self.variant_features_service is not None:
            extracted_features = (
                self.variant_features_service.extract(
                    variant=variant,
                )
            )

            variant_features = {
                key: (
                    list(value)
                    if isinstance(value, tuple)
                    else value
                )
                for key, value
                in extracted_features.items()
                if value is not None
            }

        variant_id = (
            variant.get("vid")
            or variant.get("pid")
            or product.get("external_id")
            or ""
        )

        return variant_id, {
                    "product_description": product.get("product_description") or "",
                    "product_name": (
                        variant.get(
                            "variantNameEn"
                        )
                        or product["name"]
                    ),
                    "purchase_price": Decimal(
                        str(
                            variant[
                                "variantSellPrice"
                            ]
                        )
                    ),
                    "shipping_cost": None,
                    "free_shipping": product.get(
                        "free_shipping"
                    ),
                    "currency": (
                        product.get("currency")
                        or "USD"
                    ),
                    "stock": stock,
                    "supplier_parent_product_id": (
                        variant.get("pid")
                        or product.get("external_id")
                        or ""
                    ),
                    "supplier_sku": (
                        variant.get("variantSku")
                        or ""
                    ),
                    "shipping_weight_grams": (
                        int(variant["variantWeight"])
                        if variant.get("variantWeight") is not None
                        else None
                    ),
                    "supplier_parent_product_id": (
                        variant.get("pid")
                        or product.get("external_id")
                        or ""
                    ),
                    "supplier_sku": (
                        variant.get("variantSku")
                        or ""
                    ),
                    "shipping_weight_grams": (
                        int(variant["variantWeight"])
                        if variant.get("variantWeight") is not None
                        else None
                    ),
                    "supplier_parent_product_id": (
                        variant.get("pid")
                        or product.get("external_id")
                        or ""
                    ),
                    "supplier_sku": (
                        variant.get("variantSku")
                        or ""
                    ),
                    "shipping_weight_grams": (
                        int(variant["variantWeight"])
                        if variant.get("variantWeight") is not None
                        else None
                    ),
                    "supplier_parent_product_id": (
                        variant.get("pid")
                        or product.get("external_id")
                        or ""
                    ),
                    "supplier_sku": (
                        variant.get("variantSku")
                        or ""
                    ),
                    "shipping_weight_grams": (
                        int(variant["variantWeight"])
                        if variant.get("variantWeight") is not None
                        else None
                    ),
                    "stock_country": stock_country,
                    "supplier_search_keyword": supplier_search_keyword,
                    "product_url": product.get(
                        "product_url",
                        "",
                    ),
                    "image_url": (
                        variant.get(
                            "variantImage"
                        )
                        or product.get(
                            "image_url",
                            "",
                        )
                    ),
                    "variant_features": (
                        variant_features
                    ),
                }
