# Copyright 2026 NuoBiT Solutions SL - Eric Antones <eantones@nuobit.com>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html)

from lxml import html

from odoo.tests.common import TransactionCase


class TestAgreementReport(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.test_customer = cls.env["res.partner"].create({"name": "TestCustomer"})
        cls.test_agreement = cls.env["agreement"].create(
            {
                "name": "TestAgreement",
                "description": "Test",
                "partner_id": cls.test_customer.id,
            }
        )

    def _print_pages(self, agreements):
        report = "agreement_legal.partner_agreement_contract_document"
        content = agreements.env["ir.actions.report"]._render_qweb_html(
            report, agreements.ids
        )[0]
        return html.fromstring(content).xpath("//div[@class='page']")

    # The text of the second level headings, in order
    def _print_headings(self, agreements):
        headings = []
        for page in self._print_pages(agreements):
            headings += [heading.text_content() for heading in page.xpath(".//h2")]
        return headings

    def test_special_terms(self):
        self.test_agreement.special_terms = "Pay {{object.name}} in advance"
        self.assertEqual(
            self._print_headings(self.test_agreement),
            ["Parties", "Agreement", "Special Terms", "Signatures"],
        )
        page = self._print_pages(self.test_agreement)[0]
        self.assertIn("Pay TestAgreement in advance", page.text_content())

    def test_no_special_terms(self):
        self.assertEqual(
            self._print_headings(self.test_agreement),
            ["Parties", "Agreement", "Signatures"],
        )
