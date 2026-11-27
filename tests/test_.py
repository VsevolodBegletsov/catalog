import json
import os
import shutil
import tempfile
import unittest

from src.catalog import errors, main


class BaseTest(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.out = os.path.join(self.tmp, "REPORT.json")
        self.items = [
            {
                "item_id": "AAAAAA",
                "name": "Wing",
                "category": "Wings",
                "year": 1986,
                "material": "Iron",
                "price": 7546845,
                "country": "Russia",
            },
            {
                "item_id": "BBBBBB",
                "name": "Engine",
                "category": "Engines",
                "year": 2013,
                "material": "Iron",
                "price": 54634,
                "country": "USA",
            },
        ]

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def make_file(self, name, items, format_version):
        path = os.path.join(self.tmp, name)
        data = {"format_version": format_version, "items": [item for item in items]}
        with open(path, "w") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
        return path

    def read_file(self):
        with open(self.out, "r", encoding="utf-8") as f:
            return json.load(f)


class TestCatalog(BaseTest):

    def test_create_entity(self):
        item = main.AviationPart(
            "AAAAAA", "Wing", "Wings", 1986, "Iron", 7546845, "Russia"
        )
        self.assertIsInstance(item, main.AviationPart)

    def test_create_invalid_item(self):
        with self.assertRaises(errors.InvalidEntityError):
            main.AviationPart("AAAAAA", "", "Wings", 1986, "Iron", 7546845, "Russia")

    def test_catalog_get(self):
        path = self.make_file("test.json", self.items, 2)
        catalog = main.Catalog(2, path)
        item = catalog.get("AAAAAA")
        self.assertEqual(item.item_id, "AAAAAA")

    def test_catalog_add(self):
        item = main.AviationPart(
            "CCCCCC", "Wing", "Wings", 2013, "Iron", 54634, "Russia"
        )
        path = self.make_file("test.json", self.items, 2)
        catalog = main.Catalog(2, path)
        catalog.add(item)

        self.assertEqual(catalog.get(item.item_id), item)

    def test_catalog_add_duplicate(self):
        item = main.AviationPart(
            "BBBBBB", "Wing", "Wings", 2013, "Iron", 54634, "Russia"
        )
        path = self.make_file("test.json", self.items, 2)
        catalog = main.Catalog(2, path)
        with self.assertRaises(errors.DuplicateIDError):
            catalog.add(item)

    def test_find_by_category(self):
        path = self.make_file("test.json", self.items, 2)
        catalog = main.Catalog(2, path)
        item = catalog.get("AAAAAA")
        self.assertEqual(catalog.find_by_category(item.category)[0], item)

    def test_find_by_name(self):
        path = self.make_file("test.json", self.items, 2)
        catalog = main.Catalog(2, path)
        item = catalog.get("AAAAAA")
        self.assertEqual(catalog.find_by_name(item.name)[0], item)

    def test_iter(self):
        path = self.make_file("test.json", self.items, 2)
        catalog = main.Catalog(2, path)
        for counter, item in enumerate(catalog.items, start=0):
            if counter == 0:
                self.assertEqual(
                    catalog.find_by_name(catalog.items[item].name)[0].item_id, "AAAAAA"
                )
            if counter == 1:
                self.assertEqual(
                    catalog.find_by_name(catalog.items[item].name)[0].item_id, "BBBBBB"
                )

    def test_json_round_trip(self):
        path = self.make_file("test.json", self.items, 2)
        original = main.AviationPart(
            "CCCCCC", "Wing", "Wings", 1986, "Iron", 7546845, "Russia"
        )
        catalog = main.Catalog(2, path)
        catalog.add(original)
        with open(path, "r") as f:
            print(json.load(f))
        # print(catalog.items)
        loaded_catalog = main.Catalog(2, path)
        restored = loaded_catalog.get("CCCCCC")
        self.assertEqual(restored, original)

    def test_damaged_json(self):
        items = [
            {
                "item_id": 56,
                "name": "Wing",
                "category": "Wings",
                "year": 1987,
                "material": "Iron",
                "price": 5765763,
                "country": "Russia",
            },
            {
                "item_id": "B96AG",
                "name": "Wing",
                "category": "Wings",
                "year": 1987,
                "material": "Iron",
                "price": 5765763,
                "country": "USA",
            },
        ]
        path = self.make_file("test.json", items, 2)
        print(path)
        # with self.assertRaises(errors.DamagedFileError):
        #    catalog = main.Catalog(2, path)

    def test_invalid_version_format(self):
        path = self.make_file("test.json", self.items, 3)
        with self.assertRaises(errors.InvalidVersionFormatError):
            main.Catalog(2, path)

    def test_no_partial_changes_after_load_error(self):
        path = self.make_file("test.json", self.items, 2)
        catalog = main.Catalog(2, path)

        try:
            broken_items = {
                "CCCCCC": main.AviationPart(
                    "AAAAAA", "Wing", "Wings", 1986, "Iron", 7546845, "Russia"
                ),
                "": main.AviationPart(
                    "", "Engine", "Engines", 2013, "Iron", "324", "Russia"
                ),
            }
            path = self.make_file("broken.json", broken_items, 2)
            catalog = main.Catalog(2, path)
        except errors.InvalidEntityError:
            pass

        self.assertEqual(len(catalog), 2)
        self.assertIn("AAAAAA", catalog)
        self.assertIn("BBBBBB", catalog)
        self.assertNotIn("CCCCCC", catalog)
