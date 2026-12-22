# Copyright 2026 NuoBiT Solutions SL - Eric Antones <eantones@nuobit.com>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html)

from lxml import html

from odoo.tests.common import TransactionCase


class TestAgreementReport(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env["res.lang"]._activate_lang("nl_NL")
        cls.env["res.lang"]._activate_lang("fi_FI")
        cls.env.ref(
            "agreement_legal.report_agreement_document"
        ).update_field_translations(
            "arch_db",
            {"nl_NL": {"Parties": "Partijen"}, "fi_FI": {"Parties": "Osapuolet"}},
        )
        cls.country = cls.env.ref("base.be")
        cls.country.with_context(lang="nl_NL").name = "België"
        cls.country.with_context(lang="fi_FI").name = "Belgia"
        cls.test_customer = cls.env["res.partner"].create(
            {"name": "TestCustomer", "country_id": cls.country.id, "lang": "fi_FI"}
        )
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

    def test_language_whoever_prints(self):
        self.test_agreement.lang = "nl_NL"
        for user_lang in ["en_US", "nl_NL", "fi_FI"]:
            agreement = self.test_agreement.with_context(lang=user_lang)
            self.assertEqual(
                self._print_headings(agreement),
                ["Partijen", "Agreement", "Signatures"],
            )
            page = self._print_pages(agreement)[0]
            self.assertIn("België", page.text_content())

    def test_language_of_each_agreement(self):
        self.test_agreement.lang = "nl_NL"
        other_agreement = self.test_agreement.copy({"lang": "fi_FI"})
        self.assertEqual(
            self._print_headings(self.test_agreement + other_agreement),
            [
                "Partijen",
                "Agreement",
                "Signatures",
                "Osapuolet",
                "Agreement",
                "Signatures",
            ],
        )

    def test_no_language(self):
        self.assertFalse(self.test_agreement.lang)
        for user_lang, heading in [("en_US", "Parties"), ("fi_FI", "Osapuolet")]:
            agreement = self.test_agreement.with_context(lang=user_lang)
            self.assertEqual(
                self._print_headings(agreement),
                [heading, "Agreement", "Signatures"],
            )
