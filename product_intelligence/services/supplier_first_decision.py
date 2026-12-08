class SupplierFirstDecisionService:

    INSTRUCTIONS = 'Qualification Supplier First. Utilise les donnees financieres calculees par EcommerceIA, les donnees de la concurrence, les signaux de demande, la differentiation commerciale et les conditions logistiques. Ne calcule aucun score. Ne demande aucune recherche complementaire. Retourne uniquement decision (recommend, study ou reject) et summary (justification factuelle concise), category_path, category_reason, commercial_name et commercial_description. Pour les decisions recommend et study, renseigne aussi commercial_name et commercial_description, sans inventer de caracteristiques. Ne genere aucun plan de completion. Ne fabrique aucune donnee.'

    def __init__(self, engine):
        self.engine = engine

    def decide(self, candidate, financial_result):
        if financial_result.get('status') != 'ready_for_opportunity':
            return dict(decision='REJECT', reason='; '.join(financial_result.get('blockers', [])) or financial_result.get('status'))
        from products.models import Category
        categories = Category.objects.select_related("parent", "parent__parent").order_by("id")
        paths = [[c.parent.parent.name, c.parent.name, c.name] if c.parent and c.parent.parent else ([c.parent.name, c.name] if c.parent else [c.name]) for c in categories]
        context = dict(product=dict(candidate, existing_category_paths=paths), financial_analysis=financial_result)
        result = self.engine.recommend(context, additional_instructions=self.INSTRUCTIONS, qualification_only=True)
        decision = result.get('decision')
        if decision not in ('recommend', 'study', 'reject'):
            raise ValueError('Decision OpenAI invalide')
        from products.services.category_validation import CategoryValidationService
        if decision in ("recommend", "study") and (not CategoryValidationService.validate(result.get("category_path", [])) or not isinstance(result.get("category_reason"), str) or not result["category_reason"].strip()):
            return dict(decision="REJECT", reason="Categorisation absente ou invalide")
        return dict(ai_decision=decision, commercial_name=result.get('commercial_name'), commercial_description=result.get('commercial_description'), decision='ACCEPT' if decision in ('recommend', 'study') else 'REJECT', reason=result.get('summary'), category_path=result.get('category_path', []), category_reason=result.get('category_reason', ''))
