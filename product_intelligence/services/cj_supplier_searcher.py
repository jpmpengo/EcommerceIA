class CJSupplierSearcher:

    def __init__(
        self,
        client,
        supplier,
        offer_service,
        max_offers=5,
        category_matching_service=None,
        sleep_func=None,
        request_delay=1.3,
        max_pages=10,
        semantic_matching_service=None,
        functional_matching_service=None,
    ):
        self.client = client
        self.supplier = supplier
        self.offer_service = offer_service
        self.max_offers = max_offers
        self.category_matching_service = (
            category_matching_service
        )
        self.sleep_func = sleep_func
        self.request_delay = request_delay
        self.max_pages = max_pages
        self.semantic_matching_service = semantic_matching_service
        self.functional_matching_service = functional_matching_service
        self._functional_decision_cache = {}
        self._functional_technical_failures = set()

    @staticmethod
    def _collect_search_keywords(product_idea):
        keywords = []
        seen = set()

        def add(value):
            if not isinstance(value, str):
                return
            value = value.strip()
            key = value.casefold()
            if value and key not in seen:
                seen.add(key)
                keywords.append(value)

        for value in (product_idea.supplier_search_keywords if isinstance(product_idea.supplier_search_keywords, (list, tuple)) else []):
            add(value)
        for value in (product_idea.search_keywords if isinstance(product_idea.search_keywords, (list, tuple)) else []):
            add(value)

        if not keywords:
            add(product_idea.name)

        return keywords

    def can_handle(
        self,
        market_observation,
    ):
        return bool(
            market_observation
            and market_observation.name
        )

    def search_offers(
        self,
        market_observation,
    ):
        return self._search(
            keyword=market_observation.name,
            market_observation=(
                market_observation
            ),
        )

    def search_for_idea(
        self,
        product_idea,
    ):
        self._functional_decision_cache.clear()
        self._functional_technical_failures.clear()
        supplier_keywords = self._collect_search_keywords(product_idea)
        if getattr(product_idea, "supplier_lexical_criteria", None) and self.functional_matching_service is not None:
            candidates = self._collect_all_candidates(supplier_keywords, "CN")
            offers = self._search(keyword=supplier_keywords[0], alternative_keywords=supplier_keywords[1:], product_idea=product_idea, country_code="CN", collected_candidates=candidates) if supplier_keywords else []
            self._log_global_functional_summary(offers)
            return offers

        offers = []
        seen_product_ids = set()
        search_count = 0

        localized = getattr(
            product_idea,
            "supplier_search_keywords_localized",
            {},
        )
        if not isinstance(localized, dict):
            localized = {}

        def search_country(country_code):
            nonlocal search_count
            localized_by_country = localized.get(country_code, {})
            for keyword_index, keyword in enumerate(supplier_keywords):
                remaining_offers = self.max_offers

                if (
                    search_count > 0
                    and self.sleep_func is not None
                    and self.request_delay > 0
                ):
                    self.sleep_func(
                        self.request_delay
                    )

                localized_keyword = localized_by_country.get(keyword)
                alternative_keywords = (
                    [localized_keyword]
                    if localized_keyword
                    else []
                )

                keyword_offers = self._search(
                    keyword=keyword,
                    product_idea=product_idea,
                    max_offers=remaining_offers,
                    seen_product_ids=(
                        seen_product_ids
                    ),
                    country_code=country_code,
                    alternative_keywords=alternative_keywords,
                )

                search_count += 1

                offers.extend(
                    keyword_offers
                )

        search_country("CN")


        self._log_global_functional_summary(offers)
        return offers

    def search_for_idea_in_country(
        self,
        product_idea,
        country_code,
    ):
        self._functional_decision_cache.clear()
        self._functional_technical_failures.clear()
        supplier_keywords = self._collect_search_keywords(product_idea)
        if getattr(product_idea, "supplier_lexical_criteria", None) and self.functional_matching_service is not None:
            candidates = self._collect_all_candidates(supplier_keywords, country_code)
            offers = self._search(keyword=supplier_keywords[0], alternative_keywords=supplier_keywords[1:], product_idea=product_idea, country_code=country_code, collected_candidates=candidates) if supplier_keywords else []
            self._log_global_functional_summary(offers)
            return offers

        offers = []
        seen_product_ids = set()
        search_count = 0

        for keyword_index, keyword in enumerate(supplier_keywords):
            remaining_offers = (
                self.max_offers
                - len(offers)
                - min(len(supplier_keywords) - keyword_index - 1, self.max_offers - 1)
            )

            if remaining_offers <= 0:
                break

            if (
                search_count > 0
                and self.sleep_func is not None
                and self.request_delay > 0
            ):
                self.sleep_func(
                    self.request_delay
                )

            keyword_offers = self._search(
                keyword=keyword,
                product_idea=product_idea,
                max_offers=remaining_offers,
                seen_product_ids=seen_product_ids,
                country_code=country_code,
            )

            search_count += 1
            offers.extend(keyword_offers)

        self._log_global_functional_summary(offers)
        return offers

    def _log_global_functional_summary(self, offers):
        from collections import Counter
        import logging
        decisions=self._functional_decision_cache
        counts=Counter(v.get("decision") for v in decisions.values())
        errors=len({pid for pid,v in decisions.items() if v.get("reason")=="Qualification fonctionnelle indisponible"} | self._functional_technical_failures)
        logging.getLogger(__name__).warning("BILAN GLOBAL CJ : candidats=%s match=%s reject=%s uncertain=%s erreurs_techniques=%s offres=%s",len(decisions),counts["match"],counts["reject"],counts["uncertain"],errors,len(offers))
        for pid, result in decisions.items():
            logging.getLogger(__name__).warning("DETAIL FONCTIONNEL CJ : candidat=%s decision=%s raison=%s fonctions_manquantes=%s documentation_uncertainty=%s safety_uncertainty=%s compliance_uncertainty=%s", pid, result.get("decision"), result.get("reason"), result.get("missing_features", []), result.get("documentation_uncertainty"), result.get("safety_uncertainty"), result.get("compliance_uncertainty"))

    def _build_functional_candidate(self, product):
        product_id = product.get("id") or product.get("pid")
        if not product_id:
            return None

        detail = self.client.get_product_detail(product_id=product_id)
        variants = self.client.get_product_variants(product_id=product_id)

        return {
            "candidate_id": str(product_id),
            "name": str(
                (detail or {}).get("nameEn")
                or (detail or {}).get("productNameEn")
                or product.get("nameEn")
                or product.get("productNameEn")
                or ""
            ),
            "description": str(
                (detail or {}).get("description")
                or product.get("description")
                or ""
            ),
            "search_data": product,
            "product_detail": detail if isinstance(detail, dict) else {},
            "variants": variants if isinstance(variants, list) else [],
        }

    def _classify_functional_candidates(self, product_idea, candidates):
        if self.functional_matching_service is None:
            return None
        items = []
        seen = set()
        for product in candidates:
            product_id = product.get("id") or product.get("pid")
            if not product_id or str(product_id) in seen:
                continue
            seen.add(str(product_id))
            item = self._build_functional_candidate(product)
            if item is not None:
                items.append(item)
        if not items:
            return {}
        cache = self._functional_decision_cache
        pending = [item for item in items if item["candidate_id"] not in cache]
        for start in range(0, len(pending), 10):
            batch = pending[start:start + 10]
            import time
            started_at = time.perf_counter()
            try:
                result = self.functional_matching_service.compare(product_idea, batch)
                import logging
                logging.getLogger(__name__).warning("Qualification fonctionnelle CJ : %s candidats en %.2f secondes (succes)", len(batch), time.perf_counter() - started_at)
            except Exception as exc:
                import logging
                logging.getLogger(__name__).warning("Qualification fonctionnelle CJ : %s candidats en %.2f secondes (echec)", len(batch), time.perf_counter() - started_at)
                import logging
                logging.getLogger(__name__).warning("Qualification fonctionnelle CJ indisponible : %s", exc)
                result = {"results": [{"candidate_id": item["candidate_id"], "decision": "uncertain", "reason": "Qualification fonctionnelle indisponible", "missing_features": []} for item in batch]}
            candidates_by_id = {item["candidate_id"]: item for item in batch}
            for index, decision in enumerate(result["results"]):
                if decision.get("decision") != "uncertain" or decision.get("reason") == "Qualification fonctionnelle indisponible" or decision.get("safety_uncertainty") is not False or decision.get("compliance_uncertainty") is not False:
                    continue
                candidate_id = str(decision["candidate_id"])
                try:
                    review = self.functional_matching_service.compare(product_idea, [candidates_by_id[candidate_id]], second_review=True)
                    revised = review["results"][0]
                    if revised.get("reason") == "Aucune image complementaire accessible":
                        continue
                    result["results"][index] = revised
                    logging.getLogger(__name__).warning("Examen multimodal CJ : candidat=%s decision=%s raison=%s", candidate_id, revised.get("decision"), revised.get("reason"))
                except Exception as exc:
                    self._functional_technical_failures.add(candidate_id)
                    logging.getLogger(__name__).warning("Examen multimodal CJ indisponible : candidat=%s erreur=%s", candidate_id, exc)
            cache.update({str(item["candidate_id"]): item for item in result["results"]})
        decisions={item["candidate_id"]: cache[item["candidate_id"]] for item in items}
        from collections import Counter
        counts=Counter(v.get("decision") for v in decisions.values())
        errors=sum(v.get("reason")=="Qualification fonctionnelle indisponible" for pid,v in decisions.items())
        import logging
        logging.getLogger(__name__).warning("Bilan fonctionnel CJ : match=%s reject=%s uncertain=%s erreurs_techniques=%s",counts["match"],counts["reject"],counts["uncertain"],errors)
        return decisions

    def _rank_candidates(self, candidates, keyword, alternative_keywords=None, product_idea=None):
        if self.category_matching_service is None:
            return list(candidates)
        lexical_criteria = getattr(product_idea, "supplier_lexical_criteria", None) or {}
        matched = []
        unmatched = []
        for product in candidates:
            name = str(product.get("nameEn") or "")
            description = str(product.get("description") or "")
            if not (name.strip() or description.strip()):
                matched.append(product)
                continue
            if self.category_matching_service.is_relevant(product_name=name + " " + description, search_keyword=keyword, alternative_keywords=alternative_keywords or [], **(dict(lexical_criteria=lexical_criteria) if lexical_criteria else {})):
                matched.append(product)
            else:
                unmatched.append(product)
        if product_idea is not None and self.functional_matching_service is not None:
            if lexical_criteria:
                matched.sort(key=lambda product: self.category_matching_service.ranking_score(str(product.get("nameEn") or "") + " " + str(product.get("description") or ""), lexical_criteria), reverse=True)
            print(f"CJ PRESELECTION : recus={len(candidates)} retenus={len(matched)} elimines={len(unmatched)}", flush=True)
            return matched
        if not unmatched or self.semantic_matching_service is None:
            return matched + unmatched
        remaining_unmatched = []
        requirements = (getattr(product_idea, "functional_requirements", None) or {}) if product_idea is not None else {}
        description = requirements.get("product_description", "") if isinstance(requirements, dict) else ""
        functions = requirements.get("essential_functions", []) if isinstance(requirements, dict) else []
        functions = functions if isinstance(functions, list) else []
        functional_reference = " ".join([str(getattr(product_idea, "name", "") or ""), str(description or ""), *[str(value) for value in functions if isinstance(value, str)]]) if product_idea is not None else ""
        reference = functional_reference.strip() or " ".join([keyword, *(alternative_keywords or [])])
        all_candidates = matched + unmatched
        texts = [str(p.get("nameEn") or "") + " " + str(p.get("description") or "") for p in all_candidates]
        try:
            scores = self.semantic_matching_service.compare(reference, texts)
        except Exception as exc:
            import logging
            logging.getLogger(__name__).warning("Comparaison semantique CJ indisponible : %s", exc)
            return matched + unmatched + remaining_unmatched
        ranked = sorted(zip(scores, all_candidates), key=lambda item: item[0] if item[0] is not None else -1, reverse=True)
        return [dict(product, _semantic_selected=True) for score, product in ranked if score is not None and score >= 0.55] + [product for score, product in ranked if score is None or score < 0.55]

    def _collect_all_candidates(self, supplier_keywords, country_code=None):
        unique_candidates = {}
        total_collected = 0
        for index, keyword in enumerate(supplier_keywords):
            if index > 0 and self.sleep_func is not None and self.request_delay > 0:
                self.sleep_func(self.request_delay)
            for candidate in self._collect_candidates(keyword, country_code):
                total_collected += 1
                product_id = candidate.get("id") or candidate.get("pid")
                if product_id:
                    unique_candidates.setdefault(str(product_id), candidate)
        print(f"CJ COLLECTE GLOBALE : collectes={total_collected} uniques={len(unique_candidates)}", flush=True)
        return list(unique_candidates.values())

    def _collect_candidates(self, keyword, country_code=None):
        candidates = []
        search_kwargs = {
            "keyword": keyword,
        }

        if country_code:
            search_kwargs["country_code"] = (
                country_code
            )

        page = 0
        total_pages = 1
        while page < min(total_pages, 1):
            page += 1
            if page > 1:
                search_kwargs["page"] = page
                if self.sleep_func is not None and self.request_delay > 0:
                    self.sleep_func(self.request_delay)

            result = self.client.search_products(**search_kwargs, include_pagination=True)
            if not isinstance(result, dict):
                raise RuntimeError(f"Recherche CJ interrompue a la page {page}")

            if page == 1:
                try:
                    total_pages = max(1, int(result["total_pages"]))
                except (KeyError, TypeError, ValueError) as exc:
                    raise RuntimeError("Pagination CJ indisponible") from exc

            products = result.get("products")
            if not isinstance(products, list):
                raise RuntimeError(f"Resultats CJ invalides a la page {page}")
            candidates.extend(products)
        return candidates

    def _search(
        self,
        keyword,
        market_observation=None,
        product_idea=None,
        max_offers=None,
        seen_product_ids=None,
        country_code=None,
        alternative_keywords=None,
        collected_candidates=None,
    ):
        offers = []
        candidates = []

        offer_limit = (
            max_offers
            if max_offers is not None
            else self.max_offers
        )
        if offer_limit <= 0:
            return []


        if seen_product_ids is None:
            seen_product_ids = set()

        candidates = self._collect_candidates(keyword, country_code) if collected_candidates is None else list(collected_candidates)


        if product_idea is not None and self.category_matching_service is not None:
            candidates = self._rank_candidates(candidates, keyword, alternative_keywords, product_idea=product_idea)

        if product_idea is not None and self.functional_matching_service is not None:
            available = [candidate for candidate in candidates if (candidate.get("id") or candidate.get("pid")) not in seen_product_ids]
            candidates = available
            print(f"CJ SELECTION OPENAI : disponibles={len(available)} selectionnes={len(candidates)}", flush=True)
        functional_decisions = {}
        functional_batch_size = 10

        for candidate_index, product_data in enumerate(candidates):
            if len(offers) >= offer_limit:
                break

            if product_idea is not None and self.functional_matching_service is not None:
                product_id_for_match = product_data.get("id") or product_data.get("pid")
                if product_id_for_match and str(product_id_for_match) not in functional_decisions:
                    batch = candidates[candidate_index:candidate_index + functional_batch_size]
                    functional_decisions.update(self._classify_functional_candidates(product_idea, batch))
                decision = functional_decisions.get(str(product_id_for_match), {}).get("decision")
                if decision not in {"match", "uncertain"} or functional_decisions.get(str(product_id_for_match), {}).get("reason") == "Qualification fonctionnelle indisponible" or str(product_id_for_match) in self._functional_technical_failures or functional_decisions.get(str(product_id_for_match), {}).get("safety_uncertainty") is not False or functional_decisions.get(str(product_id_for_match), {}).get("compliance_uncertainty") is not False:
                    continue
            product_id = (
                product_data.get("id")
                or product_data.get("pid")
            )

            if (
                not product_id
                or product_id
                in seen_product_ids
            ):
                continue

            product_detail = (
                self.client.get_product_detail(
                    product_id=product_id,
                )
            )

            if not product_detail:
                continue

            product = (
                self.client.normalize_product(
                    product_detail,
                )
            )

            if (
                product_idea is not None
                and self.category_matching_service
                is not None
                and self.functional_matching_service is None
            ):
                is_relevant = (
                    self.category_matching_service
                    .is_relevant(
                        product_name=(
                            product["name"]
                        ),
                        search_keyword=keyword,
                        alternative_keywords=(
                            alternative_keywords or []
                        ),
                    )
                )

                if self.functional_matching_service is None and not is_relevant and not product_data.get("_semantic_selected", False):
                    continue

            variants = (
                self.client.get_product_variants(
                    product_id=product_id,
                )
            )

            selected_variant_id = (functional_decisions.get(str(product_id), {}).get("selected_variant_id") if product_idea is not None and self.functional_matching_service is not None else None)
            if product_idea is not None and self.functional_matching_service is not None:
                variants = [v for v in variants if selected_variant_id and str(v.get("vid")) == str(selected_variant_id)]

            for variant in variants:
                variant_id = variant.get(
                    "vid"
                )

                if not variant_id:
                    continue

                stock_kwargs = {
                    "variant_id": variant_id,
                }

                if country_code:
                    stock_kwargs["country_code"] = (
                        country_code
                    )

                stock = (
                    self.client.get_variant_stock(
                        **stock_kwargs
                    )
                )

                offer_context = {
                    "supplier_search_keyword": keyword,
                }

                if market_observation is not None:
                    offer_context[
                        "market_observation"
                    ] = market_observation

                if product_idea is not None:
                    offer_context[
                        "product_idea"
                    ] = product_idea

                if country_code:
                    offer_context[
                        "stock_country"
                    ] = country_code

                offer = (
                    self.offer_service
                    .create_offer_from_variant(
                        supplier=self.supplier,
                        product=product,
                        variant=variant,
                        stock=stock,
                        **offer_context,
                    )
                )

                if product_idea is not None and self.functional_matching_service is not None:
                    functional_result = functional_decisions.get(str(product_id), {})
                    offer.functional_match_classification = functional_result.get("decision") or ""
                    offer.functional_match_evidence = functional_result.get("reason") or ""
                    offer.functional_match_missing_features = functional_result.get("missing_features") or []
                    offer.functional_documentation_uncertainty = functional_result.get("documentation_uncertainty")
                    offer.functional_safety_uncertainty = functional_result.get("safety_uncertainty")
                    offer.functional_compliance_uncertainty = functional_result.get("compliance_uncertainty")
                    offer.save(update_fields=["functional_match_classification", "functional_match_evidence", "functional_match_missing_features", "functional_documentation_uncertainty", "functional_safety_uncertainty", "functional_compliance_uncertainty"])
                    offer.functional_match_confirmed = offer.functional_match_classification == "match"
                    offer.visual_review_variant = dict(variant)

                offers.append(
                    offer
                )

                seen_product_ids.add(
                    product_id
                )

                break


        return offers