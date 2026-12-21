"""Replace the bundled PNG without overwriting a custom company logo."""

from hashlib import sha256

from odoo import SUPERUSER_ID, api
from odoo.tools import file_open
from odoo.tools.binary import BinaryBytes

BUNDLED_PNG_SHA256 = "a9901700ffea9200d4192c80c9c542cef1c41d7090d1f5c32643d3b8a50804c0"


def migrate(cr, version):
    # Module upgrades install trusted SVG assets as the system user.
    company = api.Environment(cr, SUPERUSER_ID, {}).ref("base.main_company")
    if company.logo and sha256(company.logo.content).hexdigest() == BUNDLED_PNG_SHA256:
        with file_open("itdw_branding/static/src/img/itdw_logo.svg", "rb") as logo:
            company.logo = BinaryBytes(logo.read())
