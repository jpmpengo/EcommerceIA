from typing import Literal
from pydantic import BaseModel, Field

class FunctionalMatchResult(BaseModel):
    candidate_id: str
    selected_variant_id: str | None = None
    decision: Literal["match", "reject", "uncertain"]
    reason: str
    documentation_uncertainty: bool
    safety_uncertainty: bool
    compliance_uncertainty: bool
    missing_features: list[str] = Field(default_factory=list)

class FunctionalMatchResponse(BaseModel):
    results: list[FunctionalMatchResult] = Field(default_factory=list)

class SupplierFunctionalMatchingService:
    INSTRUCTIONS = "En te basant uniquement sur les descriptions disponibles, le produit fournisseur peut-il satisfaire les besoins et attentes essentiels des clients auxquels s adresse le produit de reference, meme si ses caracteristiques techniques ou ses fonctionnalites different ? Evalue le resultat concret obtenu par le client plutot que la correspondance exacte des fonctionnalites. Respecte les besoins essentiels et les exclusions explicites de l idee. Accepte les solutions fonctionnellement equivalentes. Ne suppose aucune fonctionnalite non documentee et distingue une fonction explicitement absente d une fonction simplement non mentionnee. Reponds match si toutes les exigences essentielles sont suffisamment documentees. Reponds reject si une incompatibilite essentielle est etablie. Reponds uncertain si le produit est potentiellement conforme mais que des informations essentielles manquent. Une absence de documentation ne constitue pas une preuve d absence de fonctionnalite. Dans la justification, distingue les incompatibilites etablies des fonctionnalites non documentees. Ne recherche pas sur le Web. Pour chaque candidat, examine les variantes disponibles et leurs caracteristiques documentees. Retourne selected_variant_id avec le vid exact d une variante conforme aux besoins essentiels lorsque decision vaut match. Si aucune variante ne peut etre confirmee conforme faute de documentation suffisante, retourne uncertain et selected_variant_id avec le vid exact de la variante potentiellement compatible la mieux documentee, sans incompatibilite essentielle etablie. Conserve dans reason et missing_features les incertitudes propres a cette variante. Ne selectionne jamais une variante arbitrairement. Retourne selected_variant_id null si aucune variante potentiellement compatible ne peut etre identifiee. Retourne reject et selected_variant_id null si toutes les variantes sont manifestement incompatibles. Ne deduis jamais une fonctionnalite d une variante uniquement a partir des caracteristiques generales du produit parent. Distingue obligatoirement trois types d incertitude. documentation_uncertainty vaut true si une fonctionnalite essentielle reste insuffisamment documentee. safety_uncertainty vaut true si la securite du produit pour son usage prevu reste incertaine. compliance_uncertainty vaut true si la conformite aux exigences reglementaires obligatoires applicables reste non etablie. Ces indicateurs sont independants et peuvent etre vrais simultanement. Une documentation manquante concernant la securite ou les normes obligatoires doit activer les indicateurs correspondants. Ne suppose jamais une conformite sur la seule absence de risque signale ou la presence d un logo. Une non-conformite ou un danger etabli impose reject. Une incertitude de securite ou de conformite impose uncertain, sauf motif de rejet etabli. Justifie chaque incertitude dans reason. Retourne candidate_id, selected_variant_id, decision, reason, missing_features, documentation_uncertainty, safety_uncertainty et compliance_uncertainty. Justifie brievement ta decision."
    def __init__(self, client):
        self.client = client

    @staticmethod
    def collect_candidate_images(candidate):
        import json
        from html.parser import HTMLParser
        from product_intelligence.services.visual_image_accessibility import VisualImageAccessibilityService

        urls = {}

        def add(url, label):
            if isinstance(url, str) and url.startswith("https://"):
                labels = urls.setdefault(url, [])
                if label not in labels:
                    labels.append(label)

        detail = candidate.get("product_detail") or {}
        add(detail.get("bigImage"), "Image principale")
        for key in ("productImageSet", "productImage"):
            gallery = detail.get(key) or []
            if isinstance(gallery, str):
                try:
                    gallery = json.loads(gallery)
                except ValueError:
                    gallery = [gallery]
            if isinstance(gallery, str):
                gallery = [gallery]
            if isinstance(gallery, list):
                for url in gallery:
                    add(url, "Galerie generale du produit")

        class ImageParser(HTMLParser):
            def handle_starttag(self, tag, attrs):
                if tag == "img":
                    add(dict(attrs).get("src"), "Description generale du produit")

        ImageParser().feed(candidate.get("description") or "")
        for variant in candidate.get("variants") or []:
            add(variant.get("variantImage"), "Variante VID " + str(variant.get("vid") or "inconnu"))

        images = []
        total_bytes = 0
        max_bytes = 40 * 1024 * 1024
        for index, (url, labels) in enumerate(list(urls.items())[:40], 1):
            data = VisualImageAccessibilityService.fetch_image_data_url(url)
            if data:
                image_bytes = len(data.encode("ascii"))
                if total_bytes + image_bytes > max_bytes:
                    continue
                total_bytes += image_bytes
                images.append({"label": "IMAGE " + str(index) + " : " + " ; ".join(labels), "image_url": data})
        return images

    def compare(self, product_idea, candidates, second_review=False):
        items = list(candidates)
        if not items:
            return {"results": []}
        expected = [str(item["candidate_id"]) for item in items]
        if len(set(expected)) != len(expected):
            raise ValueError("Identifiants candidats dupliques")
        context = {"idea": {"name": product_idea.name, "customer_problem": product_idea.customer_problem, "reason_to_study": product_idea.reason_to_study, "target_customer": product_idea.target_customer, "supplier_search_keywords": product_idea.supplier_search_keywords,
            "functional_requirements": getattr(product_idea, "functional_requirements", {}) or {}, "category_path": product_idea.category_path}, "candidates": items}
        options = {}
        instructions = self.INSTRUCTIONS
        if second_review:
            if len(items) != 1:
                raise ValueError("Un seul candidat par examen complementaire")
            images = self.collect_candidate_images(items[0])
            if not images:
                return {"results": [{"candidate_id": expected[0], "selected_variant_id": None, "decision": "uncertain", "reason": "Aucune image complementaire accessible", "missing_features": []}]}
            options["images"] = images
            instructions += " DEUXIEME EXAMEN FONCTIONNEL : examine conjointement les descriptions et les images disponibles. Recherche les preuves documentaires manquantes. Respecte strictement les alternatives OU sans les transformer en exigences cumulatives ET. Distingue les fonctions confirmees, explicitement absentes et non documentees. Cite les numeros des images justificatives. Ne deduis pas une fonction de la seule apparence. Ne transfere aucune caracteristique entre variantes. Ne suppose aucune conformite reglementaire. Maintiens uncertain si une exigence essentielle reste non documentee."
        result = self.client.generate(instructions=instructions, context=context, response_model=FunctionalMatchResponse, use_web_search=False, **options)
        received = [str(item["candidate_id"]) for item in result["results"]]
        if len(received) != len(expected) or set(received) != set(expected):
            raise ValueError("Resultats fonctionnels incomplets ou dupliques")
        return result
