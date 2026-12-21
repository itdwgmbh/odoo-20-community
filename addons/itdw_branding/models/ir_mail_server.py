import re

from odoo import api, models, tools


class IrMailServer(models.Model):
    _inherit = "ir.mail_server"

    @api.model
    def _build_email__(self, email_from, email_to, subject, body, **kwargs):
        # mail.mail renders a text alternative already. Supplying only that part
        # keeps SMTP and Microsoft Graph on the same plain-text message.
        alternative = kwargs.pop("body_alternative", None)
        if kwargs.get("subtype") == "html":
            body = re.sub(r"\n{3,}", "\n\n", alternative or tools.html2plaintext(body))
            kwargs["subtype"] = "plain"
        return super()._build_email__(email_from, email_to, subject, body, **kwargs)
