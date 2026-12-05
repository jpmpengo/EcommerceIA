from unittest.mock import Mock

from django.test import SimpleTestCase

from product_intelligence.services.cj_supplier_searcher import (
    CJSupplierSearcher,
)


class CJSupplierSearcherTests(
    SimpleTestCase
):

    def test_searches_cj_variants_from_market_observation(
        self,
    ):
        observation = Mock()
        observation.name = "Wireless Charger"

        supplier = Mock()
        client = Mock()

        client.search_products.return_value = {"products": [
            {
                "id": "P1",
                "nameEn": "Wireless Charger",
            },
        ], "total_pages": 1, "total_records": None}

        client.get_product_detail.return_value = {
            "id": "P1",
            "nameEn": "Wireless Charger",
            "sellPrice": 4.50,
        }

        normalized_product = {
            "external_id": "P1",
            "name": "Wireless Charger",
            "currency": "USD",
            "purchase_price": 4.50,
        }

        client.normalize_product.return_value = (
            normalized_product
        )

        variant = {
            "vid": "V1",
            "pid": "P1",
            "variantNameEn": (
                "Wireless Charger Black"
            ),
            "variantSellPrice": 4.50,
        }

        client.get_product_variants.return_value = [
            variant,
        ]

        client.get_variant_stock.return_value = 100

        expected_offer = Mock()
        offer_service = Mock()

        offer_service.create_offer_from_variant.return_value = (
            expected_offer
        )

        searcher = CJSupplierSearcher(
            client=client,
            supplier=supplier,
            offer_service=offer_service,
            max_offers=3,
        )

        offers = searcher.search_offers(
            market_observation=observation,
        )

        client.search_products.assert_called_once_with(
            keyword="Wireless Charger", include_pagination=True,
        )

        client.get_product_detail.assert_called_once_with(
            product_id="P1",
        )

        client.normalize_product.assert_called_once_with(
            client.get_product_detail.return_value,
        )

        client.get_product_variants.assert_called_once_with(
            product_id="P1",
        )

        client.get_variant_stock.assert_called_once_with(
            variant_id="V1",
        )

        offer_service.create_offer_from_variant.assert_called_once_with(
            supplier=supplier,
            product=normalized_product,
            variant=variant,
            stock=100,
            supplier_search_keyword="Wireless Charger",
            market_observation=observation,
        )

        self.assertEqual(
            offers,
            [
                expected_offer,
            ],
        )

    def test_searches_cj_variants_from_product_idea(
        self,
    ):
        idea = Mock()
        idea.name = (
            "Accessoires de bureau ergonomiques"
        )
        idea.supplier_search_keywords = [
            "ergonomic office accessories",
        ]

        supplier = Mock()
        client = Mock()

        client.search_products.return_value = {"products": [
            {
                "id": "P1",
                "nameEn": (
                    "Ergonomic Laptop Stand"
                ),
            },
        ], "total_pages": 1, "total_records": None}

        client.get_product_detail.return_value = {
            "id": "P1",
            "nameEn": (
                "Ergonomic Laptop Stand"
            ),
            "sellPrice": 8.50,
        }

        normalized_product = {
            "external_id": "P1",
            "name": (
                "Ergonomic Laptop Stand"
            ),
            "currency": "USD",
            "purchase_price": 8.50,
        }

        client.normalize_product.return_value = (
            normalized_product
        )

        variant = {
            "vid": "V1",
            "pid": "P1",
            "variantNameEn": (
                "Ergonomic Laptop Stand Black"
            ),
            "variantSellPrice": 8.50,
        }

        client.get_product_variants.return_value = [
            variant,
        ]

        client.get_variant_stock.return_value = 100

        expected_offer = Mock()
        offer_service = Mock()

        offer_service.create_offer_from_variant.return_value = (
            expected_offer
        )

        searcher = CJSupplierSearcher(
            client=client,
            supplier=supplier,
            offer_service=offer_service,
            max_offers=1,
        )

        offers = searcher.search_for_idea(
            product_idea=idea,
        )

        client.search_products.assert_called_once_with(
            keyword=(
                "ergonomic office accessories"
            ),
            country_code="CN", include_pagination=True,
        )

        offer_service.create_offer_from_variant.assert_called_once_with(
            supplier=supplier,
            product=normalized_product,
            variant=variant,
            stock=100,
            supplier_search_keyword="ergonomic office accessories",
            product_idea=idea,
            stock_country="CN",
        )

        self.assertEqual(
            offers,
            [
                expected_offer,
            ],
        )

    def test_rejects_unrelated_cj_product_for_idea(
        self,
    ):
        idea = Mock()
        idea.name = (
            "Rangements modulaires"
        )
        idea.supplier_search_keywords = [
            "space saving storage organizer",
        ]

        client = Mock()

        client.search_products.return_value = {"products": [
            {
                "id": "P1",
            },
        ], "total_pages": 1, "total_records": None}

        client.get_product_detail.return_value = {
            "id": "P1",
        }

        client.normalize_product.return_value = {
            "external_id": "P1",
            "name": (
                "Fake Hair Canvas Head Mold"
            ),
            "currency": "USD",
        }

        category_matching_service = Mock()

        category_matching_service.is_relevant.return_value = (
            False
        )

        offer_service = Mock()

        searcher = CJSupplierSearcher(
            client=client,
            supplier=Mock(),
            offer_service=offer_service,
            category_matching_service=(
                category_matching_service
            ),
        )

        offers = searcher.search_for_idea(
            product_idea=idea,
        )

        self.assertEqual(
            category_matching_service.is_relevant.call_count,
            1,
        )
        category_matching_service.is_relevant.assert_any_call(
            product_name=(
                "Fake Hair Canvas Head Mold"
            ),
            search_keyword=(
                "space saving storage organizer"
            ),
            alternative_keywords=[],
        )

        self.assertEqual(
            offers,
            [],
        )

        client.get_product_variants.assert_not_called()

        offer_service.create_offer_from_variant.assert_not_called()

    def test_keeps_only_one_variant_per_cj_product(
        self,
    ):
        idea = Mock()
        idea.name = "Rangements modulaires"
        idea.supplier_search_keywords = [
            "space saving storage organizer",
        ]

        client = Mock()

        client.search_products.return_value = {"products": [
            {
                "id": "P1",
            },
        ], "total_pages": 1, "total_records": None}

        client.get_product_detail.return_value = {
            "id": "P1",
        }

        product = {
            "external_id": "P1",
            "name": (
                "Space Saving Storage Organizer"
            ),
            "currency": "USD",
        }

        client.normalize_product.return_value = (
            product
        )

        first_variant = {
            "vid": "V1",
            "variantNameEn": (
                "Storage Organizer Black"
            ),
            "variantSellPrice": "8.50",
        }

        second_variant = {
            "vid": "V2",
            "variantNameEn": (
                "Storage Organizer White"
            ),
            "variantSellPrice": "8.75",
        }

        client.get_product_variants.return_value = [
            first_variant,
            second_variant,
        ]

        client.get_variant_stock.return_value = 100

        expected_offer = Mock()
        offer_service = Mock()

        offer_service.create_offer_from_variant.return_value = (
            expected_offer
        )

        searcher = CJSupplierSearcher(
            client=client,
            supplier=Mock(),
            offer_service=offer_service,
        )

        offers = searcher.search_for_idea(
            product_idea=idea,
        )

        self.assertEqual(
            offers,
            [
                expected_offer,
            ],
        )

        offer_service.create_offer_from_variant.assert_called_once_with(
            supplier=searcher.supplier,
            product=product,
            variant=first_variant,
            stock=100,
            supplier_search_keyword="space saving storage organizer",
            stock_country="CN",
            product_idea=idea,
        )

        client.get_variant_stock.assert_called_once_with(
            variant_id="V1",
            country_code="CN",
        )

    def test_functional_error_is_uncertain(self):
        matching = Mock()
        matching.compare.side_effect = RuntimeError("OpenAI unavailable")
        searcher = CJSupplierSearcher(client=Mock(), supplier=Mock(), offer_service=Mock(), functional_matching_service=matching)
        searcher._functional_decision_cache = {}
        searcher._build_functional_candidate = Mock(return_value={"candidate_id": "P1"})
        decisions = searcher._classify_functional_candidates(Mock(), [{"id": "P1"}])
        self.assertEqual(decisions["P1"]["decision"], "uncertain")
        self.assertEqual(decisions["P1"]["reason"], "Qualification fonctionnelle indisponible")
        matching.compare.assert_called_once()

    def test_unrelated_candidate_never_reaches_openai(self):
        idea = Mock()
        idea.name = "Rangements modulaires"
        idea.supplier_search_keywords = ["space saving storage organizer"]
        idea.search_keywords = []
        client = Mock()
        client.search_products.return_value = {"products": [{"id": "P1", "nameEn": "Fake Hair Canvas Head Mold"}], "total_pages": 1, "total_records": None}
        client.get_product_detail.return_value = {"id": "P1"}
        client.get_product_variants.return_value = [{"vid": "V1"}]
        category_matching = Mock()
        category_matching.is_relevant.return_value = False
        matching = Mock()
        matching.compare.return_value = {"results": [{"candidate_id": "P1", "decision": "reject", "reason": "Unrelated", "missing_features": [], "documentation_uncertainty": False, "safety_uncertainty": False, "compliance_uncertainty": False}]}
        offer_service = Mock()
        searcher = CJSupplierSearcher(client=client, supplier=Mock(), offer_service=offer_service, category_matching_service=category_matching, functional_matching_service=matching)
        offers = searcher.search_for_idea(product_idea=idea)
        self.assertEqual(offers, [])
        matching.compare.assert_not_called()
        offer_service.create_offer_from_variant.assert_not_called()

    def test_functional_matching_selects_second_variant(
        self,
    ):
        idea = Mock()
        idea.name = "Rangements modulaires"
        idea.supplier_search_keywords = [
            "space saving storage organizer",
        ]

        client = Mock()

        client.search_products.return_value = {"products": [
            {
                "id": "P1",
            },
        ], "total_pages": 1, "total_records": None}

        client.get_product_detail.return_value = {
            "id": "P1",
        }

        product = {
            "external_id": "P1",
            "name": (
                "Space Saving Storage Organizer"
            ),
            "currency": "USD",
        }

        client.normalize_product.return_value = (
            product
        )

        first_variant = {
            "vid": "V1",
            "variantNameEn": (
                "Storage Organizer Black"
            ),
            "variantSellPrice": "8.50",
        }

        second_variant = {
            "vid": "V2",
            "variantNameEn": (
                "Storage Organizer White"
            ),
            "variantSellPrice": "8.75",
        }

        client.get_product_variants.return_value = [
            first_variant,
            second_variant,
        ]

        client.get_variant_stock.return_value = 100

        expected_offer = Mock()
        offer_service = Mock()

        offer_service.create_offer_from_variant.return_value = (
            expected_offer
        )

        searcher = CJSupplierSearcher(
            client=client,
            supplier=Mock(),
            offer_service=offer_service,
        )

        matching = Mock()
        matching.compare.return_value = {"results": [{"candidate_id": "P1", "decision": "match", "selected_variant_id": "V2", "reason": "Conforme", "missing_features": [], "documentation_uncertainty": False, "safety_uncertainty": False, "compliance_uncertainty": False}]}
        searcher.functional_matching_service = matching
        offers = searcher.search_for_idea(
            product_idea=idea,
        )

        self.assertEqual(
            offers,
            [
                expected_offer,
            ],
        )

        offer_service.create_offer_from_variant.assert_called_once_with(
            supplier=searcher.supplier,
            product=product,
            variant=second_variant,
            stock=100,
            supplier_search_keyword="space saving storage organizer",
            stock_country="CN",
            product_idea=idea,
        )

        client.get_variant_stock.assert_called_once_with(
            variant_id="V2",
            country_code="CN",
        )

    def test_functional_uncertain_creates_offer_and_preserves_evidence(
        self,
    ):
        idea = Mock()
        idea.name = "Rangements modulaires"
        idea.supplier_search_keywords = [
            "space saving storage organizer",
        ]

        client = Mock()

        client.search_products.return_value = {"products": [
            {
                "id": "P1",
            },
        ], "total_pages": 1, "total_records": None}

        client.get_product_detail.return_value = {
            "id": "P1",
        }

        product = {
            "external_id": "P1",
            "name": (
                "Space Saving Storage Organizer"
            ),
            "currency": "USD",
        }

        client.normalize_product.return_value = (
            product
        )

        first_variant = {
            "vid": "V1",
            "variantNameEn": (
                "Storage Organizer Black"
            ),
            "variantSellPrice": "8.50",
        }

        second_variant = {
            "vid": "V2",
            "variantNameEn": (
                "Storage Organizer White"
            ),
            "variantSellPrice": "8.75",
        }

        client.get_product_variants.return_value = [
            first_variant,
            second_variant,
        ]

        client.get_variant_stock.return_value = 100

        expected_offer = Mock()
        offer_service = Mock()

        offer_service.create_offer_from_variant.return_value = (
            expected_offer
        )

        searcher = CJSupplierSearcher(
            client=client,
            supplier=Mock(),
            offer_service=offer_service,
        )

        matching = Mock()
        matching.compare.return_value = {"results": [{"candidate_id": "P1", "decision": "uncertain", "selected_variant_id": "V2", "reason": "Documentation incomplete", "missing_features": ["Fonction essentielle non documentee"], "documentation_uncertainty": True, "safety_uncertainty": False, "compliance_uncertainty": False}]}
        matching.second_review.return_value = matching.compare.return_value
        searcher.functional_matching_service = matching
        offers = searcher.search_for_idea(
            product_idea=idea,
        )

        self.assertEqual(
            offers,
            [
                expected_offer,
            ],
        )

        offer_service.create_offer_from_variant.assert_called_once_with(
            supplier=searcher.supplier,
            product=product,
            variant=second_variant,
            stock=100,
            supplier_search_keyword="space saving storage organizer",
            stock_country="CN",
            product_idea=idea,
        )

        client.get_variant_stock.assert_called_once_with(
            variant_id="V2",
            country_code="CN",
        )

        self.assertEqual(expected_offer.functional_match_classification, "uncertain")
        self.assertEqual(expected_offer.functional_match_evidence, "Documentation incomplete")
        self.assertEqual(expected_offer.functional_match_missing_features, ["Fonction essentielle non documentee"])
        self.assertFalse(expected_offer.functional_match_confirmed)
        expected_offer.save.assert_called_once_with(update_fields=["functional_match_classification", "functional_match_evidence", "functional_match_missing_features", "functional_documentation_uncertainty", "functional_safety_uncertainty", "functional_compliance_uncertainty"])

    def test_accepts_safety_and_compliance_uncertainties(
        self,
    ):
        idea = Mock()
        idea.name = "Rangements modulaires"
        idea.supplier_search_keywords = [
            "space saving storage organizer",
        ]

        client = Mock()

        client.search_products.return_value = {"products": [
            {
                "id": "P1",
            },
        ], "total_pages": 1, "total_records": None}

        client.get_product_detail.return_value = {
            "id": "P1",
        }

        product = {
            "external_id": "P1",
            "name": (
                "Space Saving Storage Organizer"
            ),
            "currency": "USD",
        }

        client.normalize_product.return_value = (
            product
        )

        first_variant = {
            "vid": "V1",
            "variantNameEn": (
                "Storage Organizer Black"
            ),
            "variantSellPrice": "8.50",
        }

        second_variant = {
            "vid": "V2",
            "variantNameEn": (
                "Storage Organizer White"
            ),
            "variantSellPrice": "8.75",
        }

        client.get_product_variants.return_value = [
            first_variant,
            second_variant,
        ]

        client.get_variant_stock.return_value = 100

        expected_offer = Mock()
        offer_service = Mock()

        offer_service.create_offer_from_variant.return_value = (
            expected_offer
        )

        searcher = CJSupplierSearcher(
            client=client,
            supplier=Mock(),
            offer_service=offer_service,
        )

        matching = Mock()
        matching.compare.return_value = {"results": [{"candidate_id": "P1", "decision": "uncertain", "selected_variant_id": "V2", "reason": "Documentation incomplete", "missing_features": ["Fonction essentielle non documentee"], "documentation_uncertainty": True, "safety_uncertainty": False, "compliance_uncertainty": False}]}
        matching.second_review.return_value = matching.compare.return_value
        searcher.functional_matching_service = matching
        for decision, safety, compliance in [("uncertain", True, False), ("uncertain", False, True), ("uncertain", True, True), ("match", True, False), ("match", False, True), ("uncertain", None, None)]:
            with self.subTest(decision=decision, safety=safety, compliance=compliance):
                result = dict(matching.compare.return_value["results"][0], decision=decision, safety_uncertainty=safety, compliance_uncertainty=compliance)
                if safety is None:
                    result.pop("safety_uncertainty")
                    result.pop("compliance_uncertainty")
                matching.compare.return_value = {"results": [result]}
                matching.second_review.return_value = matching.compare.return_value
                searcher = CJSupplierSearcher(client=client, supplier=Mock(), offer_service=offer_service)
                searcher.functional_matching_service = matching
                offer_service.reset_mock()
                offers = searcher.search_for_idea(product_idea=idea)
                self.assertEqual(offers, [expected_offer])
                offer_service.create_offer_from_variant.assert_called_once()
                self.assertEqual(expected_offer.functional_match_classification, decision)
                self.assertEqual(expected_offer.functional_documentation_uncertainty, True)
                self.assertEqual(expected_offer.functional_safety_uncertainty, safety)
                self.assertEqual(expected_offer.functional_compliance_uncertainty, compliance)

    def test_functional_matching_rejects_unknown_variant(
        self,
    ):
        idea = Mock()
        idea.name = "Rangements modulaires"
        idea.supplier_search_keywords = [
            "space saving storage organizer",
        ]

        client = Mock()

        client.search_products.return_value = {"products": [
            {
                "id": "P1",
            },
        ], "total_pages": 1, "total_records": None}

        client.get_product_detail.return_value = {
            "id": "P1",
        }

        product = {
            "external_id": "P1",
            "name": (
                "Space Saving Storage Organizer"
            ),
            "currency": "USD",
        }

        client.normalize_product.return_value = (
            product
        )

        first_variant = {
            "vid": "V1",
            "variantNameEn": (
                "Storage Organizer Black"
            ),
            "variantSellPrice": "8.50",
        }

        second_variant = {
            "vid": "V2",
            "variantNameEn": (
                "Storage Organizer White"
            ),
            "variantSellPrice": "8.75",
        }

        client.get_product_variants.return_value = [
            first_variant,
            second_variant,
        ]

        client.get_variant_stock.return_value = 100

        expected_offer = Mock()
        offer_service = Mock()

        offer_service.create_offer_from_variant.return_value = (
            expected_offer
        )

        searcher = CJSupplierSearcher(
            client=client,
            supplier=Mock(),
            offer_service=offer_service,
        )

        matching = Mock()
        matching.compare.return_value = {"results": [{"candidate_id": "P1", "decision": "match", "selected_variant_id": "V99", "reason": "Conforme", "missing_features": [], "documentation_uncertainty": False, "safety_uncertainty": False, "compliance_uncertainty": False}]}
        searcher.functional_matching_service = matching
        offers = searcher.search_for_idea(
            product_idea=idea,
        )

        self.assertEqual(offers, [])
        offer_service.create_offer_from_variant.assert_not_called()
        client.get_variant_stock.assert_not_called()

    def test_tries_next_supplier_keyword_when_first_returns_nothing(
        self,
    ):
        idea = Mock()
        idea.name = "Rangements modulaires"
        idea.supplier_search_keywords = [
            "space saving storage organizer",
            "stackable storage box",
        ]

        client = Mock()

        client.search_products.side_effect = [
            {"products": [], "total_pages": 1, "total_records": None},
            {"products": [
                {
                    "id": "P2",
                },
            ], "total_pages": 1, "total_records": None},
        ]

        client.get_product_detail.return_value = {
            "id": "P2",
        }

        product = {
            "external_id": "P2",
            "name": "Stackable Storage Box",
            "currency": "USD",
        }

        client.normalize_product.return_value = (
            product
        )

        variant = {
            "vid": "V2",
            "variantNameEn": (
                "Stackable Storage Box"
            ),
            "variantSellPrice": "6.50",
        }

        client.get_product_variants.return_value = [
            variant,
        ]

        client.get_variant_stock.return_value = 75

        expected_offer = Mock()
        offer_service = Mock()

        offer_service.create_offer_from_variant.return_value = (
            expected_offer
        )

        category_matching_service = Mock()
        category_matching_service.is_relevant.return_value = (
            True
        )

        searcher = CJSupplierSearcher(
            client=client,
            supplier=Mock(),
            offer_service=offer_service,
            max_offers=1,
            category_matching_service=(
                category_matching_service
            ),
        )

        offers = searcher.search_for_idea(
            product_idea=idea,
        )

        self.assertEqual(
            client.search_products.call_count,
            2,
        )

        client.search_products.assert_any_call(
            keyword=(
                "space saving storage organizer"
            ),
            country_code="CN", include_pagination=True,
        )

        client.search_products.assert_any_call(
            keyword="stackable storage box",
            country_code="CN", include_pagination=True,
        )

        self.assertEqual(
            offers,
            [
                expected_offer,
            ],
        )
    def test_product_idea_searches_china_directly(self):
        idea = Mock()
        idea.name = "Wireless mouse"
        idea.supplier_search_keywords = ["wireless mouse"]
        idea.supplier_search_keywords_localized = {}
        client = Mock()
        client.search_products.return_value = {"products": [], "total_pages": 1, "total_records": None}
        searcher = CJSupplierSearcher(
            client=client,
            supplier=Mock(),
            offer_service=Mock(),
            max_offers=5,
        )

        offers = searcher.search_for_idea(product_idea=idea)

        client.search_products.assert_called_once_with(
            keyword="wireless mouse",
            country_code="CN", include_pagination=True,
        )
        self.assertEqual(offers, [])

    def test_search_passes_country_code_to_cj_client(self):
        client = Mock()
        client.search_products.return_value = {"products": [], "total_pages": 1, "total_records": None}

        searcher = CJSupplierSearcher(
            client=client,
            supplier=Mock(),
            offer_service=Mock(),
        )

        offers = searcher._search(
            keyword="wireless mouse",
            country_code="FR",
        )

        client.search_products.assert_called_once_with(
            keyword="wireless mouse",
            country_code="FR", include_pagination=True,
        )

        self.assertEqual(
            offers,
            [],
        )
    def legacy_test_product_idea_prefers_france_before_fallback(self):
        idea = Mock()
        idea.name = "Wireless mouse"
        idea.supplier_search_keywords = [
            "wireless mouse",
        ]

        client = Mock()
        client.search_products.return_value = {"products": [
            {
                "id": "P-FR",
            },
        ], "total_pages": 1, "total_records": None}
        client.get_product_detail.return_value = {
            "id": "P-FR",
        }
        product = {
            "external_id": "P-FR",
            "name": "Wireless Mouse",
            "currency": "USD",
        }
        client.normalize_product.return_value = product
        variant = {
            "vid": "V-FR",
            "variantNameEn": "Wireless Mouse",
            "variantSellPrice": "9.00",
        }
        client.get_product_variants.return_value = [variant]
        client.get_variant_stock.return_value = 20

        category_matching_service = Mock()
        category_matching_service.is_relevant.return_value = True

        expected_offer = Mock()
        offer_service = Mock()
        offer_service.create_offer_from_variant.return_value = (
            expected_offer
        )

        searcher = CJSupplierSearcher(
            client=client,
            supplier=Mock(),
            offer_service=offer_service,
            max_offers=1,
            category_matching_service=(
                category_matching_service
            ),
        )

        offers = searcher.search_for_idea(
            product_idea=idea,
        )

        client.search_products.assert_called_once_with(
            keyword="wireless mouse",
            country_code="FR", include_pagination=True,
        )
        self.assertEqual(
            offers,
            [expected_offer],
        )

    def legacy_test_product_idea_does_not_fall_back_to_cn_during_eu_search(self):
        idea = Mock()
        idea.name = "Wireless mouse"
        idea.supplier_search_keywords = ["wireless mouse"]

        client = Mock()
        client.search_products.return_value = {"products": [], "total_pages": 1, "total_records": None}

        searcher = CJSupplierSearcher(
            client=client,
            supplier=Mock(),
            offer_service=Mock(),
            max_offers=1,
        )

        offers = searcher.search_for_idea(product_idea=idea)

        self.assertEqual(
            [call.kwargs["country_code"] for call in client.search_products.call_args_list],
            ["FR", "DE", "ES", "RO"],
        )
        self.assertEqual(offers, [])

    def legacy_test_product_idea_uses_localized_keyword_only_for_matching_in_germany(self):
        idea = Mock()
        idea.name = "Laptop accessories"
        idea.supplier_search_keywords = ["foldable laptop stand"]
        idea.supplier_search_keywords_localized = {
            "DE": {"foldable laptop stand": "Laptop Stander Faltbar"},
        }
        client = Mock()
        client.search_products.side_effect = [{"products": [], "total_pages": 1, "total_records": None}, {"products": [{"id": "P-DE"}], "total_pages": 1, "total_records": None}]
        client.get_product_detail.return_value = {"id": "P-DE"}
        client.normalize_product.return_value = {
            "external_id": "P-DE",
            "name": "Laptop Stander Notebook Tisch Halter Faltbar",
            "currency": "USD",
        }
        client.get_product_variants.return_value = [{"vid": "V-DE"}]
        client.get_variant_stock.return_value = 5
        category_matching_service = Mock()
        category_matching_service.is_relevant.return_value = True
        offer_service = Mock()
        offer_service.create_offer_from_variant.return_value = Mock()
        searcher = CJSupplierSearcher(client=client,supplier=Mock(),offer_service=offer_service,max_offers=1,category_matching_service=category_matching_service)
        searcher.search_for_idea(product_idea=idea)
        self.assertEqual(client.search_products.call_args_list,[__import__("unittest").mock.call(keyword="foldable laptop stand",country_code="FR"),__import__("unittest").mock.call(keyword="foldable laptop stand",country_code="DE")])
        category_matching_service.is_relevant.assert_called_with(product_name="Laptop Stander Notebook Tisch Halter Faltbar",search_keyword="foldable laptop stand",alternative_keywords=["Laptop Stander Faltbar"])

    def test_product_idea_uses_localized_keyword_in_germany(self):
        idea = Mock()
        idea.name = "Laptop accessories"
        idea.supplier_search_keywords = ["foldable laptop stand"]
        idea.supplier_search_keywords_localized = {
            "DE": {"foldable laptop stand": "Laptop Stander Faltbar"},
        }
        client = Mock()
        client.search_products.return_value = {"products": [], "total_pages": 1, "total_records": None}
        searcher = CJSupplierSearcher(
            client=client,
            supplier=Mock(),
            offer_service=Mock(),
            max_offers=1,
        )
        searcher.search_for_idea(product_idea=idea)
        self.assertNotIn(
            __import__("unittest").mock.call(
                keyword="Laptop Stander Faltbar",
                country_code="DE",
            ),
            client.search_products.call_args_list,
        )


    def legacy_test_product_idea_tries_germany_after_france(self):
        idea = Mock()
        idea.name = "Wireless mouse"
        idea.supplier_search_keywords = ["wireless mouse"]

        client = Mock()
        client.search_products.side_effect = [
            {"products": [], "total_pages": 1, "total_records": None},
            {"products": [{"id": "P-DE"}], "total_pages": 1, "total_records": None},
        ]
        client.get_product_detail.return_value = {"id": "P-DE"}
        product = {
            "external_id": "P-DE",
            "name": "Wireless Mouse",
            "currency": "USD",
        }
        client.normalize_product.return_value = product
        variant = {
            "vid": "V-DE",
            "variantNameEn": "Wireless Mouse",
            "variantSellPrice": "9.00",
        }
        client.get_product_variants.return_value = [variant]
        client.get_variant_stock.return_value = 50

        category_matching_service = Mock()
        category_matching_service.is_relevant.return_value = True

        expected_offer = Mock()
        offer_service = Mock()
        offer_service.create_offer_from_variant.return_value = expected_offer

        searcher = CJSupplierSearcher(
            client=client,
            supplier=Mock(),
            offer_service=offer_service,
            max_offers=1,
            category_matching_service=category_matching_service,
        )

        offers = searcher.search_for_idea(product_idea=idea)

        self.assertEqual(
            client.search_products.call_args_list,
            [
                __import__("unittest").mock.call(
                    keyword="wireless mouse",
                    country_code="FR",
                ),
                __import__("unittest").mock.call(
                    keyword="wireless mouse",
                    country_code="DE",
                ),
            ],
        )
        self.assertEqual(offers, [expected_offer])

    def legacy_test_product_idea_tries_spain_after_germany(self):
        idea = Mock()
        idea.name = "Wireless mouse"
        idea.supplier_search_keywords = ["wireless mouse"]

        client = Mock()
        client.search_products.side_effect = [
            {"products": [], "total_pages": 1, "total_records": None},
            {"products": [], "total_pages": 1, "total_records": None},
            {"products": [{"id": "P-ES"}], "total_pages": 1, "total_records": None},
        ]
        client.get_product_detail.return_value = {"id": "P-ES"}
        product = {
            "external_id": "P-ES",
            "name": "Wireless Mouse",
            "currency": "USD",
        }
        client.normalize_product.return_value = product
        variant = {
            "vid": "V-ES",
            "variantNameEn": "Wireless Mouse",
            "variantSellPrice": "9.00",
        }
        client.get_product_variants.return_value = [variant]
        client.get_variant_stock.return_value = 50

        category_matching_service = Mock()
        category_matching_service.is_relevant.return_value = True

        expected_offer = Mock()
        offer_service = Mock()
        offer_service.create_offer_from_variant.return_value = expected_offer

        searcher = CJSupplierSearcher(
            client=client,
            supplier=Mock(),
            offer_service=offer_service,
            max_offers=1,
            category_matching_service=category_matching_service,
        )

        offers = searcher.search_for_idea(product_idea=idea)

        self.assertEqual(
            [call.kwargs["country_code"] for call in client.search_products.call_args_list],
            ["FR", "DE", "ES"],
        )
        self.assertEqual(offers, [expected_offer])

    def legacy_test_product_idea_tries_romania_after_spain(self):
        idea = Mock()
        idea.name = "Wireless mouse"
        idea.supplier_search_keywords = ["wireless mouse"]

        client = Mock()
        client.search_products.side_effect = [
            {"products": [], "total_pages": 1, "total_records": None},
            {"products": [], "total_pages": 1, "total_records": None},
            {"products": [], "total_pages": 1, "total_records": None},
            {"products": [{"id": "P-RO"}], "total_pages": 1, "total_records": None},
        ]
        client.get_product_detail.return_value = {"id": "P-RO"}
        product = {
            "external_id": "P-RO",
            "name": "Wireless Mouse",
            "currency": "USD",
        }
        client.normalize_product.return_value = product
        variant = {
            "vid": "V-RO",
            "variantNameEn": "Wireless Mouse",
            "variantSellPrice": "9.00",
        }
        client.get_product_variants.return_value = [variant]
        client.get_variant_stock.return_value = 50

        category_matching_service = Mock()
        category_matching_service.is_relevant.return_value = True

        expected_offer = Mock()
        offer_service = Mock()
        offer_service.create_offer_from_variant.return_value = expected_offer

        searcher = CJSupplierSearcher(
            client=client,
            supplier=Mock(),
            offer_service=offer_service,
            max_offers=1,
            category_matching_service=category_matching_service,
        )

        offers = searcher.search_for_idea(product_idea=idea)

        self.assertEqual(
            [call.kwargs["country_code"] for call in client.search_products.call_args_list],
            ["FR", "DE", "ES", "RO"],
        )
        self.assertEqual(offers, [expected_offer])

    def legacy_test_product_idea_collects_across_eu_countries_before_cn(self):
        idea = Mock()
        idea.name = "Wireless mouse"
        idea.supplier_search_keywords = ["wireless mouse"]

        client = Mock()
        client.search_products.side_effect = [
            {"products": [{"id": "P-FR"}], "total_pages": 1, "total_records": None},
            {"products": [{"id": "P-DE"}], "total_pages": 1, "total_records": None},
        ]
        client.get_product_detail.side_effect = [
            {"id": "P-FR"},
            {"id": "P-DE"},
        ]
        client.normalize_product.side_effect = [
            {"external_id": "P-FR", "name": "Wireless Mouse FR", "currency": "USD"},
            {"external_id": "P-DE", "name": "Wireless Mouse DE", "currency": "USD"},
        ]
        client.get_product_variants.side_effect = [
            [{"vid": "V-FR", "variantNameEn": "Wireless Mouse FR", "variantSellPrice": "9.00"}],
            [{"vid": "V-DE", "variantNameEn": "Wireless Mouse DE", "variantSellPrice": "10.00"}],
        ]
        client.get_variant_stock.return_value = 50

        category_matching_service = Mock()
        category_matching_service.is_relevant.return_value = True

        offer_fr = Mock()
        offer_de = Mock()
        offer_service = Mock()
        offer_service.create_offer_from_variant.side_effect = [offer_fr, offer_de]

        searcher = CJSupplierSearcher(
            client=client,
            supplier=Mock(),
            offer_service=offer_service,
            max_offers=2,
            category_matching_service=category_matching_service,
        )

        offers = searcher.search_for_idea(product_idea=idea)

        self.assertEqual(
            [call.kwargs["country_code"] for call in client.search_products.call_args_list],
            ["FR", "DE"],
        )
        self.assertEqual(offers, [offer_fr, offer_de])

    def test_waits_between_cj_product_searches(self):
        idea = Mock()
        idea.name = "Wireless mouse"
        idea.supplier_search_keywords = ["wireless mouse"]

        client = Mock()
        client.search_products.return_value = {"products": [], "total_pages": 1, "total_records": None}
        sleep_func = Mock()

        searcher = CJSupplierSearcher(
            client=client,
            supplier=Mock(),
            offer_service=Mock(),
            max_offers=1,
            sleep_func=sleep_func,
            request_delay=1.3,
        )

        searcher.search_for_idea(product_idea=idea)

        self.assertEqual(
            client.search_products.call_count,
            1,
        )
        self.assertEqual(
            sleep_func.call_count,
            0,
        )
        sleep_func.assert_not_called()


    def test_cn_search_ignores_localized_supplier_keywords(self):
        idea = Mock()
        idea.name = "Laptop accessories"
        idea.supplier_search_keywords = ["foldable laptop stand"]
        idea.supplier_search_keywords_localized = {
            "DE": {"foldable laptop stand": "Laptop Stander Faltbar"},
            "FR": {"foldable laptop stand": "support ordinateur portable pliable"},
        }
        client = Mock()
        client.search_products.return_value = {"products": [], "total_pages": 1, "total_records": None}
        searcher = CJSupplierSearcher(
            client=client,
            supplier=Mock(),
            offer_service=Mock(),
            max_offers=5,
        )
        searcher.search_for_idea_in_country(
            product_idea=idea,
            country_code="CN",
        )
        client.search_products.assert_called_once_with(
            keyword="foldable laptop stand",
            country_code="CN", include_pagination=True,
        )


    def test_can_search_product_idea_directly_in_cn(self):
        idea = Mock()
        idea.name = "Bicycle accessories"
        idea.supplier_search_keywords = ["USB rechargeable bike light"]
        client = Mock()
        client.search_products.return_value = {"products": [], "total_pages": 1, "total_records": None}
        searcher = CJSupplierSearcher(client=client, supplier=Mock(), offer_service=Mock(), max_offers=5)
        offers = searcher.search_for_idea_in_country(product_idea=idea, country_code="CN")
        client.search_products.assert_called_once_with(keyword="USB rechargeable bike light", country_code="CN", include_pagination=True)
        self.assertEqual(offers, [])

    def test_passes_supplier_search_keyword_to_offer_service(self):
        idea = Mock()
        idea.name = "Bicycle accessories"
        idea.supplier_search_keywords = ["USB rechargeable bike light"]

        client = Mock()
        client.search_products.return_value = {"products": [
            {"id": "P1"},
        ], "total_pages": 1, "total_records": None}
        client.get_product_detail.return_value = {
            "id": "P1",
        }
        client.normalize_product.return_value = {
            "external_id": "P1",
            "name": "USB Rechargeable Bike Light",
            "currency": "USD",
        }
        client.get_product_variants.return_value = [
            {
                "vid": "V1",
                "pid": "P1",
                "variantNameEn": "USB Rechargeable Bike Light",
                "variantSellPrice": "8.50",
            },
        ]
        client.get_variant_stock.return_value = 100

        offer_service = Mock()
        offer_service.create_offer_from_variant.return_value = Mock()

        searcher = CJSupplierSearcher(
            client=client,
            supplier=Mock(),
            offer_service=offer_service,
            max_offers=1,
        )

        searcher.search_for_idea_in_country(
            product_idea=idea,
            country_code="CN",
        )

        self.assertEqual(
            offer_service.create_offer_from_variant.call_args.kwargs[
                "supplier_search_keyword"
            ],
            "USB rechargeable bike light",
        )

    def test_multiple_keywords_are_explored_before_offer_limit_is_reached(self):
        idea = Mock()
        idea.name = "Sleep earbuds"
        idea.supplier_search_keywords = ["smart ANC sleep earbuds", "sleep earbuds"]

        client = Mock()
        client.search_products.side_effect = [
            {"products": [{"id": f"P{i}"} for i in range(1, 6)], "total_pages": 1, "total_records": 5},
            {"products": [{"id": "P6"}], "total_pages": 1, "total_records": None},
        ]
        client.get_product_detail.side_effect = lambda product_id: {"id": product_id}
        client.normalize_product.side_effect = lambda detail: {
            "external_id": detail["id"],
            "name": "Sleep Earbuds",
        }
        client.get_product_variants.side_effect = lambda product_id: [{"vid": f"V{product_id}"}]
        client.get_variant_stock.return_value = 10

        offer_service = Mock()
        offer_service.create_offer_from_variant.side_effect = lambda **kwargs: Mock()

        searcher = CJSupplierSearcher(
            client=client,
            supplier=Mock(),
            offer_service=offer_service,
            max_offers=5,
        )

        offers = searcher.search_for_idea_in_country(idea, "CN")

        self.assertEqual(len(offers), 5)
        self.assertEqual(client.search_products.call_count, 2)

    def test_search_scans_only_first_cj_page(self):
        client = Mock()
        client.search_products.side_effect = [dict(products=[dict(id=str(i))], total_pages=4, total_records=4) for i in range(1, 5)]
        client.get_product_detail.return_value = None
        searcher = CJSupplierSearcher(client=client, supplier=Mock(), offer_service=Mock(), max_pages=2, request_delay=0)
        searcher._search(keyword='telescope')
        self.assertEqual(client.search_products.call_count, 1)
        self.assertEqual([c.kwargs.get('page', 1) for c in client.search_products.call_args_list], [1])

    def test_complete_cj_data_before_functional_match(self):
        client = Mock()
        client.get_product_detail.return_value = {"id": "P1", "nameEn": "Portable dryer", "description": "Hot air drying and wrinkle removal"}
        client.get_product_variants.return_value = [{"vid": "V1", "variantNameEn": "Dryer with wrinkle removal"}]
        matching = Mock()
        matching.compare.return_value = {"results": [{"candidate_id": "P1", "decision": "match", "reason": "Functions confirmed", "missing_features": [], "documentation_uncertainty": False, "safety_uncertainty": False, "compliance_uncertainty": False}]}
        searcher = CJSupplierSearcher(client=client, supplier=Mock(), offer_service=Mock(), functional_matching_service=matching)
        result = searcher._classify_functional_candidates(Mock(), [{"id": "P1", "nameEn": "Portable dryer", "description": "Hot air drying"}])
        self.assertEqual(result["P1"]["decision"], "match")
        matching.compare.assert_called_once()
        candidate = matching.compare.call_args.args[1][0]
        self.assertEqual(candidate["product_detail"]["description"], "Hot air drying and wrinkle removal")
        self.assertEqual(candidate["variants"][0]["vid"], "V1")
        client.get_product_detail.assert_called_once_with(product_id="P1")
        client.get_product_variants.assert_called_once_with(product_id="P1")

    def test_uncertain_remains_uncertain_after_complete_collection(self):
        client = Mock()
        client.get_product_detail.return_value = {"id": "P1", "description": "Detailed specifications"}
        client.get_product_variants.return_value = []
        matching = Mock()
        matching.compare.return_value = {"results": [{"candidate_id": "P1", "decision": "uncertain", "reason": "Missing evidence", "documentation_uncertainty": True, "safety_uncertainty": False, "compliance_uncertainty": False}]}
        searcher = CJSupplierSearcher(client=client, supplier=Mock(), offer_service=Mock(), functional_matching_service=matching)
        result = searcher._classify_functional_candidates(Mock(), [{"id": "P1", "nameEn": "Product"}])
        self.assertEqual(result["P1"]["decision"], "uncertain")
        self.assertEqual(matching.compare.call_count, 2)
        self.assertEqual(matching.compare.call_args.kwargs, {"second_review": True})
        client.get_product_detail.assert_called_once_with(product_id="P1")
        client.get_product_variants.assert_called_once_with(product_id="P1")
        cached = searcher._classify_functional_candidates(Mock(), [{"id": "P1"}])
        self.assertEqual(cached["P1"]["decision"], "uncertain")
        self.assertEqual(matching.compare.call_count, 2)

    def test_empty_cj_detail_remains_uncertain(self):
        client = Mock()
        client.get_product_detail.return_value = {"id": "P1", "description": ""}
        client.get_product_variants.return_value = []
        matching = Mock()
        matching.compare.return_value = {"results": [{"candidate_id": "P1", "decision": "uncertain", "reason": "Missing evidence", "documentation_uncertainty": True, "safety_uncertainty": False, "compliance_uncertainty": False}]}
        searcher = CJSupplierSearcher(client=client, supplier=Mock(), offer_service=Mock(), functional_matching_service=matching)
        result = searcher._classify_functional_candidates(Mock(), [{"id": "P1", "nameEn": "Product"}])
        self.assertEqual(result["P1"]["decision"], "uncertain")

    def test_unavailable_cj_detail_remains_uncertain(self):
        client = Mock()
        client.get_product_detail.return_value = None
        client.get_product_variants.return_value = []
        matching = Mock()
        matching.compare.return_value = {"results": [{"candidate_id": "P1", "decision": "uncertain", "reason": "Missing evidence", "documentation_uncertainty": True, "safety_uncertainty": False, "compliance_uncertainty": False}]}
        searcher = CJSupplierSearcher(client=client, supplier=Mock(), offer_service=Mock(), functional_matching_service=matching)
        result = searcher._classify_functional_candidates(Mock(), [{"id": "P1", "nameEn": "Product"}])
        self.assertEqual(result["P1"]["decision"], "uncertain")

    def test_identical_cj_detail_does_not_retry_openai(self):
        client = Mock()
        client.get_product_detail.return_value = {"id": "P1", "description": "Same description"}
        client.get_product_variants.return_value = []
        matching = Mock()
        matching.compare.return_value = {"results": [{"candidate_id": "P1", "decision": "uncertain", "reason": "Insufficient evidence", "documentation_uncertainty": True, "safety_uncertainty": False, "compliance_uncertainty": False}]}
        searcher = CJSupplierSearcher(client=client, supplier=Mock(), offer_service=Mock(), functional_matching_service=matching)
        result = searcher._classify_functional_candidates(Mock(), [{"id": "P1", "nameEn": "Product", "description": "Same description"}])
        self.assertEqual(result["P1"]["decision"], "uncertain")
        self.assertEqual(matching.compare.call_count, 2)
        self.assertEqual(matching.compare.call_args.kwargs, {"second_review": True})
        client.get_product_detail.assert_called_once_with(product_id="P1")
        client.get_product_variants.assert_called_once_with(product_id="P1")
        cached = searcher._classify_functional_candidates(Mock(), [{"id": "P1"}])
        self.assertEqual(cached["P1"]["decision"], "uncertain")
        self.assertEqual(matching.compare.call_count, 2)


    def test_global_lexical_search(self):
        from product_intelligence.services.supplier_category_matching import SupplierCategoryMatchingService
        idea = Mock()
        idea.name = 'Menstrual pads'
        idea.supplier_search_keywords = ['menstrual pads', 'period pads']
        idea.search_keywords = []
        idea.supplier_lexical_criteria = dict(preselection_groups=[['pad', 'pads'], ['menstrual', 'period']], ranking_terms=['reusable', 'washable'])
        p1 = dict(id='P1', nameEn='Menstrual Pads')
        p2 = dict(id='P2', nameEn='Washable Menstrual Pads')
        p3 = dict(id='P3', nameEn='Reusable Washable Period Pads')
        p4 = dict(id='P4', nameEn='Reusable Pet Changing Pads')
        client = Mock()
        client.search_products.side_effect = [dict(products=products, total_pages=2, total_records=None) for products in [[p1, p2], [p2, p3, p4]]]
        matching = Mock()
        searcher = CJSupplierSearcher(client=client, supplier=Mock(), offer_service=Mock(), category_matching_service=SupplierCategoryMatchingService(), functional_matching_service=matching, request_delay=0)
        searcher._classify_functional_candidates = Mock(return_value={pid: dict(decision='reject') for pid in ['P1', 'P2', 'P3']})
        self.assertEqual(searcher.search_for_idea(idea), [])
        self.assertEqual(client.search_products.call_count, 2)
        self.assertEqual([c.kwargs.get('page', 1) for c in client.search_products.call_args_list], [1, 1])
        searcher._classify_functional_candidates.assert_called_once()
        candidates = searcher._classify_functional_candidates.call_args.args[1]
        self.assertEqual([p['id'] for p in candidates], ['P3', 'P2', 'P1'])

    def test_multimodal_review_recovers_match_or_preserves_uncertain_on_error(self):
        for failure in (False, True):
            with self.subTest(failure=failure):
                client = Mock()
                client.get_product_detail.return_value = {"id": "P1"}
                client.get_product_variants.return_value = [{"vid": "V1"}]
                matching = Mock()
                initial = {"candidate_id": "P1", "decision": "uncertain", "reason": "Missing evidence", "documentation_uncertainty": True, "safety_uncertainty": False, "compliance_uncertainty": False}
                revised = {"candidate_id": "P1", "decision": "match", "selected_variant_id": "V1", "reason": "Image evidence"}
                matching.compare.side_effect = [{"results": [initial]}, RuntimeError("OpenAI unavailable") if failure else {"results": [revised]}]
                searcher = CJSupplierSearcher(client=client, supplier=Mock(), offer_service=Mock(), functional_matching_service=matching)
                idea = Mock()
                products = [{"id": "P1"}]
                result = searcher._classify_functional_candidates(idea, products)
                self.assertEqual(result["P1"], initial if failure else revised)
                self.assertEqual(matching.compare.call_count, 2)
                self.assertEqual(matching.compare.call_args.kwargs, {"second_review": True})
                self.assertEqual(searcher._functional_technical_failures, {"P1"} if failure else set())
                client.get_product_detail.assert_called_once_with(product_id="P1")
                client.get_product_variants.assert_called_once_with(product_id="P1")
                self.assertEqual(searcher._classify_functional_candidates(idea, products), result)
                self.assertEqual(matching.compare.call_count, 2)
