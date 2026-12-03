from __future__ import annotations

import unittest

from app.services.satellite_layer import _catalog_key


class SatelliteCatalogJoinTests(unittest.TestCase):
    def test_legacy_tle_catalog_padding_is_removed_for_satcat_join(self) -> None:
        self.assertEqual(_catalog_key("00694"), "694")

    def test_unpadded_catalog_id_is_unchanged(self) -> None:
        self.assertEqual(_catalog_key("25544"), "25544")


if __name__ == "__main__":
    unittest.main()
