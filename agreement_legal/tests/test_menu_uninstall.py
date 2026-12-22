# Copyright 2026 NuoBiT Solutions SL - Eric Antones <eantones@nuobit.com>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html)

from odoo.tests.common import TransactionCase

from odoo.addons.agreement_legal import uninstall_hook


class TestAgreementLegalMenuUninstall(TransactionCase):
    def test_agreement_menu_not_replaced_by_legal_root(self):
        """agreement_legal must use its own root menu, not agreement.agreement_menu."""
        legal_root = self.env.ref("agreement_legal.agreement_legal_menu_root")
        agreement_menu = self.env.ref("agreement.agreement_menu")
        dashboard = self.env.ref("agreement_legal.agreement_dashboard")
        self.assertTrue(legal_root.active)
        self.assertFalse(legal_root.parent_id)
        self.assertEqual(dashboard.parent_id, legal_root)
        self.assertFalse(agreement_menu.active)
        self.assertFalse(agreement_menu.web_icon)
        self.assertEqual(
            agreement_menu.parent_id, self.env.ref("agreement.agreement_menu_root")
        )
        self.assertEqual(
            agreement_menu.action, self.env.ref("agreement.agreement_action")
        )

    def test_uninstall_hook_restores_agreement_menu(self):
        """uninstall_hook must show the menu of agreement again."""
        agreement_menu = self.env.ref("agreement.agreement_menu")
        self.assertFalse(agreement_menu.active)
        uninstall_hook(self.env.cr, self.env.registry)
        self.assertTrue(agreement_menu.active)
