import logging
from django.conf import settings
from product_intelligence.services.supplier_first_opportunity import SupplierFirstOpportunityService

logger = logging.getLogger(__name__)


class SupplierFirstOrchestratorService:
    def __init__(self, discovery, qualification):
        self.discovery = discovery
        self.qualification = qualification

    def run(self, exploration_context):
        targets = dict(settings.SUPPLIER_FIRST_ACCEPTANCE_TARGETS)
        accepted = {family: [] for family in targets}
        examined = set()
        examined_products = []
        context = dict(exploration_context)
        context['strategic_families'] = {
            'A': 'Innovations technologiques ou applications nouvelles ou emergentes de technologies existantes apportant une reponse significativement differente a un besoin client. Le simple caractere connecte, electronique ou recent ne suffit pas.',
            'B': 'Produits classiques renouveles ou significativement ameliores, presentant un benefice d usage concret par rapport aux solutions actuellement disponibles.',
            'C': 'Produits ingenieux apportant une solution pratique originale a un probleme concret, independamment de leur niveau technologique.',
        }
        context.update(acceptance_targets=targets, objective='Recherche globale des familles strategiques selon les objectifs transmis. Identifie les variantes precises. Execute integralement la recherche maintenant. Ne sacrifie jamais la qualite. Ne lance aucune recherche concurrentielle detaillee.')
        for cycle in range(1, 4):
            remaining = {f: max(0, targets[f]-len(accepted[f])) for f in targets}
            if not any(remaining.values()):
                break
            context = dict(context)
            context.update(acceptance_targets=remaining, examined_product_ids=sorted(examined), examined_products=list(examined_products))
            logger.info('Supplier First - Cycle %s/3, objectifs restants : %s', cycle, remaining)
            logger.info('Supplier First - Debut decouverte globale : %s', remaining)
            try:
                discovery_result = self.discovery.discover(context)
            except Exception as exc:
                logger.exception('Supplier First - Incident decouverte globale : %s', exc)
                continue
            for candidate in discovery_result.get('candidates', []):
                family = candidate.get('family')
                pid = candidate.get('supplier_product_id')
                if family not in targets or not pid or pid in examined or len(accepted[family]) >= targets[family]:
                    continue
                examined.add(pid)
                examined_products.append(dict(supplier_product_id=pid, product_name=candidate.get('product_name', ''), family=family))
                try:
                    result = self.qualification.qualify(candidate)
                except Exception as exc:
                    logger.exception('Supplier First - Incident qualification famille=%s PID=%s : %s', family, pid, exc)
                    continue
                if result.get('decision') == 'ACCEPT':
                    accepted[family].append(result)
                if all(len(accepted[f]) >= targets[f] for f in targets):
                    break
        for family, target in targets.items():
            logger.info('Supplier First - Fin famille %s : %s/%s acceptations', family, len(accepted[family]), target)
        for family, results in accepted.items():
            for result in results:
                try:
                    opportunity = SupplierFirstOpportunityService.create(result)
                    result['opportunity_id'] = opportunity.pk
                except Exception as exc:
                    logger.exception('Supplier First - Incident creation opportunite famille=%s : %s', family, exc)
        return accepted
