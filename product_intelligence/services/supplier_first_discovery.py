from typing import Literal

from pydantic import BaseModel, Field


class SupplierFirstPrecursorProduct(BaseModel):
    product_name: str
    market: str
    innovation: str
    commercial_maturity: str
    source_url: str


class SupplierFirstDemandSignal(BaseModel):
    type: Literal["direct", "trend", "need", "contextual"]
    markets: list[str]
    role: Literal["precursor", "target_market"]
    strength: Literal["weak", "moderate", "strong"]
    metric: str
    value: str
    source_url: str
    observed_at: str | None


class SupplierFirstCompetitor(BaseModel):
    product_name: str
    merchant_name: str
    country: Literal["FR", "BE", "ES"]
    price: float | None
    currency: str | None
    shipping_cost: float | None
    delivery_days_min: int | None
    delivery_days_max: int | None
    functional_description: str
    source_url: str
    delivery_source_url: str | None
    commercial_segment: Literal["direct", "different_segment", "unclassified"] = "unclassified"
    commercial_segment_reason: str = ""


class SupplierFirstCommercialEvidence(BaseModel):
    title: str
    url: str
    evidence: str


class SupplierFirstCandidate(BaseModel):
    supplier_product_id: str
    supplier_sku: str
    product_name: str
    category_id: str
    category_name: str
    family: Literal["A", "B", "C"]
    customer_need: str
    traditional_solution_limits: str
    added_value: str
    supporting_evidence: list[str] = Field(default_factory=list)
    uncertainties: list[str] = Field(default_factory=list)
    supplier_product_url: str = Field(...)
    supplier_price_min: float | None = Field(...)
    supplier_price_max: float | None = Field(...)
    supplier_currency: str | None = Field(...)
    functional_description: str = Field(...)
    selected_variant_id: str | None = Field(...)
    selected_variant_sku: str | None = Field(...)
    selected_variant_name: str | None = Field(...)
    selected_variant_price: float | None = Field(...)
    selected_variant_weight_grams: float | None = Field(...)
    selected_variant_features: str = Field(...)
    documentation_uncertainty: bool = Field(...)
    safety_uncertainty: bool = Field(...)
    compliance_uncertainty: bool = Field(...)
    precursor_products: list[SupplierFirstPrecursorProduct] = Field(default_factory=list)
    demand_signals: list[SupplierFirstDemandSignal] = Field(default_factory=list)
    competitors: list[SupplierFirstCompetitor] = Field(default_factory=list)
    commercial_evidence: list[SupplierFirstCommercialEvidence] = Field(default_factory=list)
    commercial_maturity: str = Field(default="")
    target_market_differentiation: str = Field(default="")
    competitive_saturation: Literal["low", "moderate", "high", "unknown"] = "unknown"
    competitive_saturation_reason: str = Field(default="")
    commercial_uncertainties: list[str] = Field(default_factory=list)


class SupplierFirstDiscoveryResponse(BaseModel):
    candidates: list[SupplierFirstCandidate] = Field(default_factory=list)
    explored_categories: list[str] = Field(default_factory=list)
    exploration_summary: str
    exploration_modes: list[str] = Field(default_factory=list)
    retrieved_reference_count: int | None = Field(default=None, ge=0)
    duplicate_count: int | None = Field(default=None, ge=0)
    rejection_reasons: list[str] = Field(default_factory=list)
    unmet_targets: list[str] = Field(default_factory=list)
    exploration_strategy: str = Field(default='')


class SupplierFirstDiscoveryService:
    DEFAULT_MODEL = "gpt-5.6-luna"

    INSTRUCTIONS = 'MISSION. Explore directement le catalogue reel CJ via MCP. Tu es entierement responsable de la strategie d exploration. Ne genere aucune idee produit avant exploration du catalogue. AUTONOMIE. Explore librement l organisation et le contenu du catalogue CJ en utilisant les outils disponibles. Determine toi-meme la strategie d exploration la plus pertinente pour atteindre les objectifs transmis. Distingue les familles commerciales CJ, les categories et les sous-categories des familles strategiques A, B et C. Choisis librement les branches a explorer. Aucun univers commercial, aucune categorie, aucun produit, aucun mot-cle et aucune periode ne sont preselectionnes par une intervention humaine. METHODES. Interroge principalement le catalogue par categoryId, lv2categoryList ou lv3categoryList. Regroupe les petites sous-categories et explore individuellement les branches volumineuses lorsque cela est pertinent. Utilise les mots-cles uniquement pour approfondir une decouverte issue du catalogue. Adapte librement les modes standard, Trending, New, tri par creation et filtres timeStart et timeEnd. Les filtres temporels sont des moyens d orientation et non des criteres d exclusion. Elargis progressivement les periodes ou supprime les restrictions temporelles si necessaire. APPROVISIONNEMENT. Utilise systematiquement countryCode CN dans search_products. Ne transmets pas isWarehouse, productType, verifiedWarehouse, startWarehouseInventory ou endWarehouseInventory. Tout produit retourne est considere disponible au stade de la decouverte. Aucune verification complementaire de stock ni exclusion pour stock nul, inconnu ou non verifie. FAMILLES STRATEGIQUES. Applique les definitions des familles strategiques transmises en entree. Une nouveaute catalogue ne constitue pas une preuve d innovation commerciale. EXPLORATION. Utilise enable_category et enable_description. Adapte pageSize sans depasser 100. Pagine lorsque les resultats le justifient. Approfondis les candidats prometteurs avec get_product_detail et get_product_variants. Exploite les descriptions, caracteristiques, variantes et images effectivement accessibles. Ne pretends pas avoir analyse une image si elle ne t est pas accessible. VALEUR AJOUTEE. Identifie le besoin client, les limites des solutions traditionnelles, les ameliorations concretes, l innovation, l ingeniosite, les benefices d usage, la differentiation et les preuves disponibles. Distingue les faits documentes, les affirmations commerciales et les incertitudes. Ne retiens pas un produit uniquement parce qu il est recent, connecte ou presente comme innovant. ADAPTATION. Adapte tes recherches aux resultats, aux objectifs restants, au volume des branches et a l historique. Lorsque les objectifs d une famille sont atteints, concentre progressivement tes recherches sur les familles restantes tout en conservant les autres decouvertes pertinentes. Change de branche lorsque son rendement est insuffisant. Evite les recherches redondantes. CONTINUITE. Exploite l historique fourni par EcommerceIA. Evite de recommencer systematiquement par les memes categories. Identifie les nouvelles references. Revisite intelligemment les branches lorsque cela presente un interet. Evite les doublons exacts et fonctionnels, y compris avec Idea First. Une reference differente ne garantit pas un produit different. Une amelioration significative ou une evolution commerciale substantielle peut justifier un nouvel examen. EXCLUSIONS. Exclus les produits exigeant une personnalisation client obligatoire ou un service tiers impose pour leurs fonctions essentielles. Accepte les fonctions autonomes, les connexions standard librement choisies et les services complementaires facultatifs. Signale les dependances incertaines. Exclus les dangers, non-conformites et incompatibilites etablis. INCERTITUDES. L insuffisance documentaire ne constitue pas un motif d elimination d un produit presentant une valeur ajoutee potentielle. Signale separement les incertitudes documentaires, de securite et de conformite. Poursuis sa qualification financiere, logistique et commerciale ulterieure. Ne multiplie pas les recherches dans le seul but de completer la documentation fournisseur. Aucune publication ne doit intervenir sans les controles de securite et de conformite requis. OBJECTIFS. Respecte les objectifs quantitatifs et les limites techniques et budgetaires transmis. Ne retiens jamais un produit mediocre pour remplir artificiellement un quota. Evite toute boucle infinie. RESULTATS. Retourne uniquement des references CJ reellement observees. Pour chaque candidat indique identifiant, SKU, nom, categorie, famille strategique, besoin client, limites traditionnelles, valeur ajoutee, preuves et incertitudes. Indique egalement dans les resultats les URL CJ, prix et caracteristiques fonctionnelles disponibles. BILAN. Justifie a posteriori tes choix d exploration sans solliciter de validation humaine intermediaire. Indique les branches explorees, les modes utilises, le nombre de references recuperees, les doublons, les principaux motifs de rejet, les resultats par famille et les objectifs non atteints. Ne rien inventer.'

    INSTRUCTIONS += ' RADAR COMMERCIAL V4. Pour chaque produit CJ prometteur, utilise la recherche Web comme radar commercial. Recherche prioritairement les produits precurseurs et les innovations comparables aux Etats-Unis, au Japon et en Coree du Sud. Les autres marches restent admissibles si les preuves sont solides. Identifie les besoins clients documentes, les nouveaux usages, les signaux de demande, la croissance, l adoption et la maturite commerciale. La simple existence du produit ne constitue pas une preuve de demande. Renseigne precursor_products, demand_signals, commercial_maturity et commercial_evidence. Pour chaque candidat, quelle que soit sa famille A, B ou C, obtiens au moins un signal precursor de type direct ou trend et de force moderate ou strong, appuye par une source publique pertinente. Chaque signal commercial doit etre directement lie au besoin client ou a la valeur ajoutee specifique du produit. La croissance generale d un secteur ne suffit pas a justifier un candidat. Attribue a chaque signal uniquement les marches effectivement documentes par sa source. Distingue les marches precurseurs des marches cibles FR, BE et ES. Si cette exigence n est pas satisfaite, ecarte le produit et poursuis la recherche d un autre produit dans la meme famille. Distingue les signaux precurseurs des signaux de demande FR/BE/ES. La recherche detaillee des concurrents, leurs prix, leurs conditions de livraison, la saturation concurrentielle et leur classification commerciale seront traitees ulterieurement par EcommerceIA. Ne lance aucune recherche concurrentielle FR BE ES a ce stade. Laisse competitors vide et competitive_saturation a unknown. CONSERVATION. Conserve toutes les informations commerciales pertinentes dans les champs structures prevus. Distingue les faits documentes, les hypotheses et les incertitudes. Utilise null pour les valeurs inconnues lorsque le champ le permet. Ne fabrique aucun prix, delai, chiffre de vente, indicateur ou URL. Evite les recherches redondantes. Ne realise pas encore la decision financiere et concurrentielle finale, qui necessite les couts reels calcules par EcommerceIA. Ne sacrifie jamais la qualite pour atteindre les objectifs quantitatifs.'



    INSTRUCTIONS += ' IDENTIFICATION DE LA VARIANTE. Pour appeler get_product_detail ou get_product_variants, utilise exclusivement le parametre pid avec le PID du produit parent CJ. Ne transmets jamais un VID ou un SKU dans pid. N utilise pas productSku ni variantSku pour ces appels. Pour chaque produit retenu, exploite prioritairement la liste variants retournee par get_product_detail. Identifie la variante exacte sur laquelle repose la proposition commerciale et restitue son VID, son SKU, son nom, son prix exact, son poids en grammes et ses caracteristiques specifiques dans les champs selected_variant prevus. Ne melange pas les donnees de plusieurs variantes. Utilise get_product_variants uniquement si les informations necessaires sont absentes de la fiche produit. Utilise null pour les valeurs inconnues et signale les incertitudes.'

    INSTRUCTIONS += ' Poursuis l exploration pour atteindre les objectifs quantitatifs transmis pour chaque famille. Si les objectifs ne peuvent pas etre atteints dans les limites imparties, retourne les candidats effectivement qualifies et justifie les objectifs non atteints. Ne complete jamais artificiellement les quotas. Classe les candidats de chaque famille par potentiel commercial decroissant.'

    INSTRUCTIONS += ' MODE AUTONOME OBLIGATOIRE : tu executes un traitement nocturne sans interlocuteur humain. Tous les appels fournisseurs et web necessaires sont prealablement autorises. Execute integralement la mission maintenant, dans cette meme requete. Ne demande jamais de confirmation ou autorisation intermediaire. Ne retourne pas de plan de travail futur ni de proposition de poursuivre. Effectue les recherches et identifie les variantes avant de produire la reponse finale. Renseigne candidates avec les candidats effectivement qualifies. Si un objectif ne peut pas etre atteint, renseigne explicitement unmet_targets avec les objectifs manquants et leurs raisons. Ne fabrique aucune donnee et ne sacrifie jamais la qualite pour atteindre les quotas. Un produit dont la variante precise n a pas ete identifiee ne peut pas etre considere comme un candidat. Un produit ne peut etre comptabilise dans les objectifs quantitatifs que s il satisfait aux exigences de sa famille strategique, a l identification de sa variante precise et aux exigences du radar commercial. Une reference fournisseur decouverte ou une variante identifiee ne suffit pas a constituer un candidat. Avant chaque appel a un outil fournisseur, verifie la definition de ses parametres obligatoires et utilise les identifiants correspondants issus des donnees du catalogue. Ne substitue jamais un type d identifiant a un autre. Respecte les limites de frequence imposees par chaque fournisseur lors des appels a ses outils. Si une limite est atteinte, respecte le delai d attente requis avant de renouveler l appel. Restitue les URL brutes dans les champs prevus et respecte strictement le schema JSON.'

    def __init__(self, client, mcp_tools):
        self.client = client
        self.mcp_tools = mcp_tools

    def discover(self, exploration_context):
        return self.client.generate(
            instructions=self.INSTRUCTIONS,
            context=exploration_context,
            response_model=SupplierFirstDiscoveryResponse,
            mcp_tools=self.mcp_tools,
            use_web_search=True,
        )

    @staticmethod
    def build_mcp_tools():
        import os
        return [{
            "type": "mcp",
            "server_label": "cj",
            "server_url": os.environ["CJ_MCP_SERVER_URL"],
            "allowed_tools": [
                "get_category_tree",
                "search_products",
                "get_product_detail",
                "get_product_variants",
            ],
            "require_approval": "never",
        }]
