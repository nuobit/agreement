# Copyright 2026 NuoBiT Solutions SL - Eric Antones <eantones@nuobit.com>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html)

import json
from datetime import timedelta

from lxml import etree

from odoo import fields
from odoo.tests.common import Form, TransactionCase


class TestAgreement(TransactionCase):
    def setUp(self):
        super().setUp()
        self.test_customer = self.env["res.partner"].create({"name": "TestCustomer"})
        self.agreement_type = self.env["agreement.type"].create(
            {"name": "Test Agreement Type", "domain": "sale"}
        )
        self.test_agreement = self.env["agreement"].create(
            {
                "name": "TestAgreement",
                "description": "Test",
                "special_terms": "Test",
                "partner_id": self.test_customer.id,
                "start_date": fields.Date.today(),
                "end_date": fields.Date.today() + timedelta(days=365),
                "state": "active",
            }
        )

    # TEST 01: Set 'Field' for dynamic placeholder, test onchange method
    def test_onchange_copyvalue(self):
        agreement_01 = self.test_agreement
        field_01 = self.env["ir.model.fields"].search(
            [("model", "=", "agreement"), ("name", "=", "active")]
        )
        agreement_01.field_id = field_01.id
        agreement_01.onchange_copyvalue()
        self.assertEqual(agreement_01.copyvalue, "{{object.active or ''}}")

    # TEST 02: Set related 'Field' for dynamic placeholder to
    # test onchange method
    def test_onchange_copyvalue2(self):
        agreement_01 = self.test_agreement
        field_01 = self.env["ir.model.fields"].search(
            [("model", "=", "agreement"), ("name", "=", "agreement_type_id")]
        )
        sub_field_01 = self.env["ir.model.fields"].search(
            [("model", "=", "agreement.type"), ("name", "=", "active")]
        )
        agreement_01.field_id = field_01.id
        agreement_01.onchange_copyvalue()
        self.assertEqual(agreement_01.sub_object_id.model, "agreement.type")
        agreement_01.sub_model_object_field_id = sub_field_01.id
        agreement_01.onchange_copyvalue()
        self.assertEqual(
            agreement_01.copyvalue, "{{object.agreement_type_id.active or ''}}"
        )

    # TEST 03: Create New Version
    def test_create_new_version(self):
        agreement_01 = self.test_agreement
        agreement_01.create_new_version()
        old_agreement = self.env["agreement"].search(
            [("code", "=", agreement_01.code + "-V1"), ("active", "=", False)]
        )
        self.assertEqual(len(old_agreement), 1)
        new_agreement = self.env["agreement"].search(
            [("name", "=", "TestAgreement"), ("version", "=", 2)]
        )
        self.assertEqual(len(new_agreement), 1)

    # TEST 04: Create New Agreement
    def test_create_new_agreement(self):
        agreement_01 = self.test_agreement
        agreement_01.create_new_agreement()
        new_agreement = self.env["agreement"].search([("name", "=", "New")])
        self.assertEqual(len(new_agreement), 1)

    # TEST 05: Test Description Dynamic Field
    def test_compute_dynamic_description(self):
        agreement_01 = self.test_agreement
        agreement_01.description = "{{object.name}}"
        self.assertEqual(agreement_01.dynamic_description, "TestAgreement")

    # TEST 06: Test Parties Dynamic Field
    def test_compute_dynamic_parties(self):
        agreement_01 = self.test_agreement
        agreement_01.parties = "{{object.name}}"
        self.assertEqual(agreement_01.dynamic_parties, "<p>TestAgreement</p>")

    # TEST 07: Test Special Terms Dynamic Field
    def test_compute_dynamic_special_terms(self):
        agreement_01 = self.test_agreement
        agreement_01.special_terms = "{{object.name}}"
        self.assertEqual(agreement_01.dynamic_special_terms, "TestAgreement")

    # The placeholders follow the language of the agreement, not the customer's
    def test_compute_dynamic_lang(self):
        self.env["res.lang"]._activate_lang("nl_NL")
        self.env["res.lang"]._activate_lang("fi_FI")
        country = self.env.ref("base.be")
        country.with_context(lang="nl_NL").name = "België"
        country.with_context(lang="fi_FI").name = "Belgia"
        self.test_customer.write({"country_id": country.id, "lang": "fi_FI"})
        placeholder = "{{object.partner_id.country_id.name}}"
        agreement_01 = self.test_agreement
        agreement_01.write(
            {
                "description": placeholder,
                "parties": placeholder,
                "special_terms": placeholder,
                "lang": "nl_NL",
            }
        )
        self.assertEqual(agreement_01.dynamic_description, "België")
        self.assertEqual(agreement_01.dynamic_parties, "<p>België</p>")
        self.assertEqual(agreement_01.dynamic_special_terms, "België")
        agreement_01.lang = False
        agreement_01.invalidate_recordset()
        self.assertEqual(agreement_01.dynamic_description, "Belgia")
        self.assertEqual(agreement_01.dynamic_parties, "<p>Belgia</p>")
        self.assertEqual(agreement_01.dynamic_special_terms, "Belgia")

    def test_lang_default_one_language(self):
        partners = self.env["res.partner"].search([("lang", "!=", "en_US")])
        partners.lang = "en_US"
        self.env["res.lang"].search([("code", "!=", "en_US")]).active = False
        self.assertEqual(self.env["agreement"].new().lang, "en_US")

    def test_lang_default_several_languages(self):
        self.env["res.lang"]._activate_lang("nl_NL")
        self.assertFalse(self.env["agreement"].new().lang)

    def test_lang_copy(self):
        self.env["res.lang"]._activate_lang("nl_NL")
        agreement_01 = self.test_agreement
        agreement_01.lang = "nl_NL"
        self.assertEqual(agreement_01.copy().lang, "nl_NL")
        agreement_01.create_new_version()
        self.assertEqual(agreement_01.lang, "nl_NL")
        self.assertEqual(agreement_01.previous_version_agreements_ids.lang, "nl_NL")

    # TEST 02: Check Read Stages
    def test_read_group_stage_ids(self):
        agreement_01 = self.test_agreement
        self.assertEqual(
            agreement_01._read_group_stage_ids(self.env["agreement.stage"], [], "id"),
            self.env["agreement.stage"].search(
                [("stage_type", "=", "agreement")], order="id"
            ),
        )

    # Test get_view
    def test_agreement_get_view(self):
        res = self.env["agreement"].get_view(
            view_id=self.ref("agreement_legal.partner_agreement_form_view"),
            view_type="form",
        )
        doc = etree.XML(res["arch"])
        field = doc.xpath("//field[@name='partner_contact_id']")
        self.assertEqual(
            field[0].get("modifiers", ""), '{"readonly": [["readonly", "=", true]]}'
        )

    def test_agreement_get_view_conditions(self):
        res = self.env["agreement"].get_view(
            view_id=self.ref("agreement_legal.partner_agreement_form_view"),
            view_type="form",
        )
        doc = etree.XML(res["arch"])
        start_date = doc.xpath("//field[@name='start_date']")
        self.assertEqual(
            json.loads(start_date[0].get("modifiers")),
            {
                "required": [["is_template", "=", False]],
                "invisible": [["is_template", "=", True]],
                "readonly": [["readonly", "=", True]],
            },
        )
        assigned_user = doc.xpath("//field[@name='assigned_user_id']")
        self.assertEqual(
            json.loads(assigned_user[0].get("modifiers")),
            {
                "invisible": [["is_template", "=", True]],
                "readonly": ["|", ["readonly", "=", True], ["is_template", "=", True]],
            },
        )
        code = doc.xpath("//field[@name='code']")
        self.assertEqual(
            json.loads(code[0].get("modifiers")), {"readonly": True, "required": True}
        )

    def _new_agreement_form(self, **context):
        agreement_form = Form(self.env["agreement"].with_context(**context))
        agreement_form.name = "TestAgreement"
        agreement_form.agreement_type_id = self.agreement_type
        agreement_form.description = "Test"
        return agreement_form

    def test_form_requires_dates(self):
        agreement_form = self._new_agreement_form()
        with self.assertRaisesRegex(AssertionError, "start_date is a required field"):
            agreement_form.save()
        agreement_form.start_date = fields.Date.today()
        with self.assertRaisesRegex(AssertionError, "end_date is a required field"):
            agreement_form.save()
        agreement_form.end_date = fields.Date.today() + timedelta(days=365)
        self.assertTrue(agreement_form.save())

    def test_form_template_without_dates(self):
        agreement_form = self._new_agreement_form(default_is_template=True)
        agreement = agreement_form.save()
        self.assertTrue(agreement.is_template)
        self.assertFalse(agreement.start_date)

    def test_form_requires_lang(self):
        self.env["res.lang"]._activate_lang("nl_NL")
        agreement_form = self._new_agreement_form()
        agreement_form.start_date = fields.Date.today()
        agreement_form.end_date = fields.Date.today() + timedelta(days=365)
        with self.assertRaisesRegex(AssertionError, "lang is a required field"):
            agreement_form.save()
        agreement_form.lang = "nl_NL"
        self.assertEqual(agreement_form.save().lang, "nl_NL")

    def test_form_requires_lang_template(self):
        self.env["res.lang"]._activate_lang("nl_NL")
        agreement_form = self._new_agreement_form(default_is_template=True)
        with self.assertRaisesRegex(AssertionError, "lang is a required field"):
            agreement_form.save()

    # Nobody can choose the language while the stage is read-only
    def test_form_readonly_stage_without_lang(self):
        self.env["res.lang"]._activate_lang("nl_NL")
        stages = self.env["agreement.stage"].create(
            [
                {"name": "Closed", "stage_type": "agreement", "readonly": True},
                {"name": "Filed", "stage_type": "agreement", "readonly": True},
            ]
        )
        self.test_agreement.write(
            {
                "agreement_type_id": self.agreement_type.id,
                "stage_id": stages[0].id,
                "lang": False,
            }
        )
        agreement_form = Form(self.test_agreement)
        agreement_form.stage_id = stages[1]
        agreement_form.save()
        self.assertEqual(self.test_agreement.stage_id, stages[1])

    def test_action_create_new_version(self):
        self.test_agreement.create_new_version()
        self.assertEqual(self.test_agreement.state, "draft")
        self.assertEqual(len(self.test_agreement.previous_version_agreements_ids), 1)

    def test_cron(self):
        self.agreement_type.write(
            {"review_user_id": self.env.user.id, "review_days": 0}
        )
        self.agreement_type.flush_recordset()
        self.test_agreement.write({"agreement_type_id": self.agreement_type.id})
        self.test_agreement.flush_recordset()
        self.test_agreement.invalidate_recordset()
        self.assertFalse(
            self.env["mail.activity"].search_count(
                [
                    ("res_id", "=", self.test_agreement.id),
                    ("res_model", "=", self.test_agreement._name),
                ]
            )
        )
        self.env["agreement"]._alert_to_review_date()
        self.assertFalse(
            self.env["mail.activity"].search_count(
                [
                    ("res_id", "=", self.test_agreement.id),
                    ("res_model", "=", self.test_agreement._name),
                ]
            )
        )
        self.test_agreement.to_review_date = fields.Date.today()
        self.env["agreement"]._alert_to_review_date()
        self.assertTrue(
            self.env["mail.activity"].search_count(
                [
                    ("res_id", "=", self.test_agreement.id),
                    ("res_model", "=", self.test_agreement._name),
                ]
            )
        )

    def test_partner_action(self):
        action = self.test_agreement.partner_id.action_open_agreement()
        self.assertIn(
            self.test_agreement, self.env[action["res_model"]].search(action["domain"])
        )
        self.assertEqual(1, self.test_agreement.partner_id.agreements_count)
