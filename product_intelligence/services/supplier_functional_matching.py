from typing import Literal
from pydantic import BaseModel, Field

class FunctionalMatchResult(BaseModel):
    candidate_id: str
    selected_variant_id: str | None = None
    decision: Literal["match", "reject"]
    reason: str
    missing_features: list[str] = Field(default_factory=list)

class FunctionalMatchResponse(BaseModel):
    results: list[FunctionalMatchResult] = Field(default_factory=list)

class SupplierFunctionalMatchingService:
    INSTRUCTIONS = "En te basant uniquement sur les descriptions disponibles, le produit fournisseur peut-il satisfaire les besoins et attentes essentiels des clients auxquels s adresse le produit de reference, meme si ses caracteristiques techniques ou ses fonctionnalites different ? Evalue le resultat concret obtenu par le client plutot que la correspondance exacte des fonctionnalites. Respecte les besoins essentiels et les exclusions explicites de l idee. Accepte les solutions fonctionnellement equivalentes. Ne suppose aucune fonctionnalite non documentee et distingue une fonction explicitement absente d une fonction simplement non mentionnee. Reponds match si les informations disponibles permettent raisonnablement de confirmer la satisfaction des attentes essentielles, sinon reject, y compris lorsque les informations sont insuffisantes. Dans la justification, distingue les incompatibilites etablies des fonctionnalites non documentees. Ne recherche pas sur le Web. Pour chaque candidat, examine les variantes disponibles et leurs caracteristiques documentees. Retourne selected_variant_id avec le vid exact d une variante conforme aux besoins essentiels lorsque decision vaut match. Si aucune variante ne peut etre confirmee conforme, retourne reject et selected_variant_id null. Ne deduis jamais une fonctionnalite d une variante uniquement a partir des caracteristiques generales du produit parent. Retourne candidate_id, selected_variant_id, decision, reason et missing_features. Justifie brievement ta decision."
    def __init__(self, client):
        self.client = client

    def compare(self, product_idea, candidates):
        items = list(candidates)
        if not items:
            return {"results": []}
        expected = [str(item["candidate_id"]) for item in items]
        if len(set(expected)) != len(expected):
            raise ValueError("Identifiants candidats dupliques")
        context = {"idea": {"name": product_idea.name, "customer_problem": product_idea.customer_problem, "reason_to_study": product_idea.reason_to_study, "target_customer": product_idea.target_customer, "supplier_search_keywords": product_idea.supplier_search_keywords,
            "functional_requirements": getattr(product_idea, "functional_requirements", {}) or {}, "category_path": product_idea.category_path}, "candidates": items}
        result = self.client.generate(instructions=self.INSTRUCTIONS, context=context, response_model=FunctionalMatchResponse, use_web_search=False)
        received = [str(item["candidate_id"]) for item in result["results"]]
        if len(received) != len(expected) or set(received) != set(expected):
            raise ValueError("Resultats fonctionnels incomplets ou dupliques")
        return result
