# Copyright (C) 2018 - TODAY, Pavlov Media
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import SUPERUSER_ID, api

from . import models
from . import wizards


def uninstall_hook(cr, registry):
    env = api.Environment(cr, SUPERUSER_ID, {})
    agreement_menu = env.ref("agreement.agreement_menu", raise_if_not_found=False)
    if agreement_menu:
        agreement_menu.active = True
