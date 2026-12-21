from lxml import etree
from odoo.tests import HttpCase, tagged


@tagged("post_install", "-at_install")
class TestCompanyLogo(HttpCase):
    def test_svg_logos_and_neutralization(self):
        admin = self.env.ref("base.user_admin")
        params = self.env["ir.config_parameter"].with_user(admin)
        company = self.env.ref("base.main_company").with_user(admin)
        self.assertEqual(company.logo.mimetype, "image/svg+xml")
        module = self.env.ref("base.module_itdw_branding").with_user(admin)
        self.assertEqual(module.icon_image.mimetype, "image/svg+xml")
        self.authenticate(None, None)  # Select the database as an anonymous visitor.

        login = etree.HTML(self.url_open("/web/login").content)
        self.assertEqual(login.xpath("//img[@alt='Logo']/@src")[0].split("?")[0], "/logo.svg")
        self.assertEqual(self.url_open(f"/logo.png?company={company.id}").status_code, 404)
        for neutralized in (False, True):
            params.set_bool("database.is_neutralized", neutralized)
            for url in ("/web/binary/company_logo", "/logo.svg", f"/logo.svg?company={company.id}"):
                with self.subTest(neutralized=neutralized, url=url):
                    response = self.url_open(url)
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response.headers["Content-Type"].split(";")[0], "image/svg+xml")
                    logo = etree.fromstring(response.content)
                    self.assertEqual(logo.tag, "{http://www.w3.org/2000/svg}svg")
                    self.assertIsNone(logo.find(".//{*}image"))
                    self.assertEqual("TEST" in "".join(logo.itertext()), neutralized)
