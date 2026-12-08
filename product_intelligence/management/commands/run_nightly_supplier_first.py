import logging
from datetime import datetime
from pathlib import Path
from django.core.management.base import BaseCommand
from product_intelligence.services.supplier_first_runner import SupplierFirstRunner


class Command(BaseCommand):
    help = 'Execute le traitement nocturne Supplier First'

    def handle(self, *args, **options):
        folder = Path('logs/supplier_first')
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / ('supplier_first_' + datetime.now().strftime('%Y%m%d_%H%M%S_%f') + '.log')
        handler = logging.FileHandler(path, encoding='utf-8')
        handler.setLevel(logging.INFO)
        handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(name)s : %(message)s'))
        root = logging.getLogger()
        previous_level = root.level
        root.setLevel(logging.INFO)
        root.addHandler(handler)
        self.stdout.write(f'Journal continu : {path}')
        try:
            results = SupplierFirstRunner.run()
            for family, items in results.items():
                logging.info('BILAN famille %s : %s acceptes, %s opportunites creees', family, len(items), sum(1 for item in items if item.get('opportunity_id')))
        except Exception:
            logging.exception('ECHEC PIPELINE SUPPLIER FIRST')
            raise
        finally:
            root.removeHandler(handler)
            root.setLevel(previous_level)
            handler.close()
        self.stdout.write('BILAN SUPPLIER FIRST')
        for family, items in results.items():
            created = sum(1 for item in items if item.get('opportunity_id'))
            self.stdout.write(f'Famille {family} : {len(items)} acceptes, {created} opportunites creees')
