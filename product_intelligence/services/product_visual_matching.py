class ProductVisualMatchingService:

    def __init__(
        self,
        client,
    ):
        self.client = client

    def match(
        self,
        references,
        supplier_offers,
        product_idea_name=None,
        second_review=False,
    ):
        usable_references = [
            reference
            for reference in references
            if reference.get("image_url")
        ]

        candidates = [
            {
                "offer_id": offer.id,
                "product_name": offer.product_name,
                "image_url": offer.image_url,
            }
            for offer in supplier_offers
            if offer.image_url
        ]

        if not usable_references or not candidates:
            return {
                "matches": [],
            }

        if second_review:
            offers_by_id = {offer.id: offer for offer in supplier_offers}
            for candidate in candidates:
                offer = offers_by_id[candidate["offer_id"]]
                candidate.update({
                    "product_description": offer.product_description or "",
                    "variant_features": offer.variant_features or {},
                    "selected_variant": getattr(offer, "visual_review_variant", {}),
                    "customer_problem": offer.product_idea.customer_problem,
                    "functional_requirements": offer.product_idea.functional_requirements or {},
                })

        kwargs = dict(references=usable_references, candidates=candidates)
        if second_review:
            kwargs["second_review"] = True
        if product_idea_name is not None:
            kwargs["product_idea_name"] = product_idea_name
        return self.client.match(**kwargs)
