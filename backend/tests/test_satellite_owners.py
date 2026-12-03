from __future__ import annotations

import unittest

from app.services.satellite_owners import satcat_owner_identity


class SatelliteOwnerIdentityTests(unittest.TestCase):
    def test_country_owner_gets_unicode_flag(self) -> None:
        owner = satcat_owner_identity("US")

        self.assertEqual(owner.name, "United States")
        self.assertEqual(owner.kind, "country")
        self.assertEqual([ord(character) for character in owner.flag_emoji or ""], [0x1F1FA, 0x1F1F8])

    def test_joint_program_gets_both_country_flags(self) -> None:
        owner = satcat_owner_identity("CHBZ")

        self.assertEqual(owner.kind, "joint_program")
        self.assertEqual(len(owner.flag_emoji or ""), 4)

    def test_organization_does_not_get_false_nationality(self) -> None:
        owner = satcat_owner_identity("ESA")

        self.assertEqual(owner.kind, "organization")
        self.assertIsNone(owner.flag_emoji)

    def test_historical_region_does_not_get_modern_country_flag(self) -> None:
        owner = satcat_owner_identity("CIS")

        self.assertEqual(owner.kind, "historical_region")
        self.assertIsNone(owner.flag_emoji)

    def test_unknown_code_remains_explicit(self) -> None:
        owner = satcat_owner_identity("ZZZZ")

        self.assertEqual(owner.kind, "unknown")
        self.assertIn("ZZZZ", owner.name)
        self.assertIsNone(owner.flag_emoji)


if __name__ == "__main__":
    unittest.main()
