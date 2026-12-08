from django.test import TestCase
from products.models import Category
from products.services.category_hierarchy import CategoryHierarchyService


class CategoryHierarchyServiceTests(TestCase):
    def test_reuses_existing_leaf_under_different_parent(self):
        existing = CategoryHierarchyService.create_approved_path(['Jardin', 'Arrosage du jardin', 'Arroseurs pour pots'])
        result = CategoryHierarchyService.create_approved_path(['Jardin', 'Accessoires de jardin', 'Arroseurs pour pots'])
        self.assertEqual(result.pk, existing.pk)
        self.assertEqual(result.parent.name, 'Arrosage du jardin')
        self.assertEqual(Category.objects.count(), 3)
