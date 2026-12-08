import logging
import os
import ssl
import httpx
import truststore
from openai import OpenAI
from product_intelligence.services.openai_client import OpenAIClient
from product_intelligence.services.ai_recommendation_engine import AIRecommendationEngine
from product_intelligence.services.cj_auth_client import CJAuthClient
from product_intelligence.services.cj_client import CJClient
from product_intelligence.services.supplier_first_discovery import SupplierFirstDiscoveryService
from product_intelligence.services.supplier_first_logistics import SupplierFirstLogisticsService
from product_intelligence.services.supplier_first_comparable_search import SupplierFirstComparableSearchService
from product_intelligence.services.supplier_first_qualification import SupplierFirstQualificationService
from product_intelligence.services.supplier_first_orchestrator import SupplierFirstOrchestratorService


class SupplierFirstRunner:
    @classmethod
    def run(cls, exploration_context=None):
        api_key = os.getenv('CJ_API_KEY')
        if not api_key:
            raise ValueError('CJ_API_KEY absente')
        logging.info('Supplier First - Initialisation SSL')
        ssl_context = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        logging.info('Supplier First - Initialisation HTTP')
        with httpx.Client(verify=ssl_context, timeout=180.0) as http_client:
            logging.info('Supplier First - Initialisation OpenAI')
            sdk = OpenAI(http_client=http_client, timeout=600.0)
            logging.info('Supplier First - Initialisation client decouverte')
            discovery_client = OpenAIClient(client=sdk, model=SupplierFirstDiscoveryService.DEFAULT_MODEL)
            logging.info('Supplier First - Initialisation client qualification')
            qualification_client = OpenAIClient(client=sdk, model=os.getenv('OPENAI_MODEL', 'gpt-5-mini'))
            logging.info('Supplier First - Authentification CJ')
            token = CJAuthClient(api_key=api_key, http_client=http_client).get_access_token()
            logging.info('Supplier First - Authentification CJ terminee')
            cj_client = CJClient(access_token=token, http_client=http_client)
            logging.info('Supplier First - Initialisation MCP CJ')
            discovery = SupplierFirstDiscoveryService(discovery_client, SupplierFirstDiscoveryService.build_mcp_tools())
            logging.info('Supplier First - Initialisation qualification')
            qualification = SupplierFirstQualificationService(SupplierFirstLogisticsService(cj_client), AIRecommendationEngine(client=qualification_client), SupplierFirstComparableSearchService(qualification_client))
            logging.info('Supplier First - Demarrage orchestrateur')
            return SupplierFirstOrchestratorService(discovery, qualification).run(exploration_context or {})
