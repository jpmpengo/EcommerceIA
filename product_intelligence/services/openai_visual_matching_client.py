import json
from html.parser import HTMLParser

from typing import Literal

from pydantic import BaseModel, Field

from product_intelligence.services.visual_image_accessibility import VisualImageAccessibilityService


class VisualMatchResult(BaseModel):
    offer_id: int
    visual_score: int = Field(ge=0, le=100)
    same_product_probability: int = Field(ge=0, le=100)
    classification: Literal[
        "strong",
        "probable",
        "weak",
        "rejected",
    ]
    evidence: str
    differences: list[str] = Field(default_factory=list)


class VisualMatchingResponse(BaseModel):
    matches: list[VisualMatchResult] = Field(default_factory=list)


class OpenAIVisualMatchingClient:

    def __init__(
        self,
        client,
        model,
        image_detail="low",
    ):
        self.client = client
        self.model = model
        self.image_detail = image_detail

    def match(
        self,
        references,
        candidates,
        product_idea_name=None,
        second_review=False,
    ):
        content = [
            {
                "type": "input_text",
                "text": (
                    "Compare visuellement les références comme des repères visuels du type de produit recherché. Pour chaque candidat fournisseur, évalue s il appartient bien au même type de produit et remplit la même fonction générale que les références. Les références ne sont pas des modèles exacts à reproduire. Ne rejette pas un candidat uniquement à cause d une différence de marque, de couleur, de forme, de design ou de composition exacte du lot si le type de produit et la fonction restent conformes. Rejette uniquement lorsqu il s agit clairement d un autre type de produit, d une autre fonction ou d un accessoire non équivalent. Retourne un score visuel, une probabilité de correspondance de type, une classification strong/probable/weak/rejected, une justification factuelle et les différences visibles. N invente aucune caractéristique non visible."                ),
            },
        ]

        if product_idea_name:
            content.append({"type": "input_text", "text": "IDEE PRODUIT RECHERCHEE : " + product_idea_name + ". Tiens compte des caracteristiques explicitement demandees dans cette idee et signale toute incompatibilite visible avec un critere indispensable. Ne deduis pas une caracteristique invisible."})

        if second_review:
            content.append({"type": "input_text", "text": "DEUXIEME EXAMEN VISUEL : le matching fonctionnel a deja ete positif. Examine la nature et la fonction du produit a partir de toutes les images et des descriptions disponibles. Ne recherche pas une identite esthetique. Ne rejette pas une fonction documentee uniquement parce quelle est invisible sur une photo. Les images generales du produit ne prouvent pas que toutes les fonctions appartiennent a la variante selectionnee. Ne transfere aucune caracteristique dune autre variante. Distingue les observations visuelles, les caracteristiques documentees et les incertitudes. Signale toute incompatibilite reelle avec le besoin client. Le matching fonctionnel positif ne garantit pas une classification visuelle positive."})

        usable_references = 0
        usable_candidates = set()

        for reference in references:
            image_data = VisualImageAccessibilityService.fetch_image_data_url(reference["image_url"])
            if not image_data:
                continue
            usable_references += 1
            content.append({"type": "input_text", "text": "REFERENCE RETAIL - " + reference["product_name"]})
            content.append({"type": "input_image", "image_url": image_data, "detail": self.image_detail})

        for candidate in candidates:
            image_data = VisualImageAccessibilityService.fetch_image_data_url(candidate["image_url"])
            if not image_data:
                continue
            usable_candidates.add(candidate["offer_id"])
            content.append({"type": "input_text", "text": "CANDIDAT FOURNISSEUR " + str(candidate["offer_id"]) + " - " + candidate["product_name"]})
            content.append({"type": "input_image", "image_url": image_data, "detail": self.image_detail})

            if second_review:
                context = {key: candidate.get(key) for key in ("product_description", "variant_features", "selected_variant", "customer_problem", "functional_requirements")}
                content.append({"type": "input_text", "text": "DONNEES DU CANDIDAT : " + json.dumps(context, ensure_ascii=False, default=str)})
                image_urls = []
                class ImageParser(HTMLParser):
                    def handle_starttag(self, tag, attrs):
                        if tag == "img":
                            url = dict(attrs).get("src")
                            if url and url.startswith(("https://", "http://")):
                                image_urls.append(url)
                ImageParser().feed(candidate.get("product_description") or "")
                seen_urls = {candidate["image_url"]}
                for url in image_urls:
                    if url in seen_urls:
                        continue
                    seen_urls.add(url)
                    extra_image = VisualImageAccessibilityService.fetch_image_data_url(url)
                    if extra_image:
                        content.append({"type": "input_text", "text": "IMAGE COMPLEMENTAIRE GENERALE DU PRODUIT"})
                        content.append({"type": "input_image", "image_url": extra_image, "detail": self.image_detail})

        if not usable_references or not usable_candidates:
            return {"matches": []}

        response = self.client.responses.parse(
            model=self.model,
            input=[
                {
                    "role": "user",
                    "content": content,
                },
            ],
            text_format=VisualMatchingResponse,
        )

        for output in response.output:
            if output.type != "message":
                continue

            for item in output.content:
                if item.type != "output_text":
                    continue

                if item.parsed is None:
                    continue

                result = item.parsed.model_dump()
                result["matches"] = [m for m in result.get("matches", []) if m.get("offer_id") in usable_candidates]
                return result

        raise ValueError(
            "La reponse visuelle structuree est introuvable."
        )
