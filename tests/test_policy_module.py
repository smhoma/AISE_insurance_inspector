from __future__ import annotations

import unittest

from policy_module import build_policy_context
from tests.helpers import finding, rule, vision_with_findings


class PolicyModuleTests(unittest.TestCase):
    def test_policy_rules_for_rust_vandalism_glass_and_unrelated_damage(self):
        rust_context = build_policy_context(
            "یک شاخه روی سقف ماشین افتاد",
            [vision_with_findings([finding(part="roof", damage_type="rust", pre_existing=True)])],
        )
        self.assertTrue(rule(rust_context, "PRE_EXISTING_RUST").triggered)
        self.assertIn("pre_existing_rust_or_corrosion", rust_context.exclusions)

        vandalism_context = build_policy_context(
            "یکی با کلید در ماشین را خط انداخته و آینه را دزدیده",
            [vision_with_findings([finding(part="mirror", damage_type="missing part")])],
        )
        self.assertTrue(rule(vandalism_context, "VANDALISM_THEFT").triggered)
        self.assertIn("police_report_or_vandalism_confirmation", vandalism_context.required_documents)

        glass_context = build_policy_context(
            "شیشه جلو پودر شد",
            [vision_with_findings([finding(part="windshield", damage_type="broken glass")])],
        )
        self.assertTrue(rule(glass_context, "GLASS_DAMAGE").triggered)

        unrelated_context = build_policy_context(
            "به سپر جلو و چراغ جلو ضربه خورد",
            [vision_with_findings([finding(part="rear bumper", damage_type="dent")])],
        )
        self.assertTrue(rule(unrelated_context, "UNRELATED_DAMAGE").triggered)

    def test_multi_part_same_area_damage_is_not_automatically_unrelated(self):
        context = build_policy_context(
            "از پشت کامیون به من زد و صندوق عقب و سپر عقب آسیب دید",
            [
                vision_with_findings(
                    [
                        finding(part="rear bumper", damage_type="dent"),
                        finding(part="trunk", damage_type="dent"),
                        finding(part="rear panel", damage_type="scratch"),
                    ]
                )
            ],
        )

        self.assertFalse(rule(context, "UNRELATED_DAMAGE").triggered)


if __name__ == "__main__":
    unittest.main()
