# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html)

from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install_l10n", "post_install", "-at_install")
class TestInvoiceReport(AccountTestInvoicingCommon):
    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        super().setUpClass()
        cls.env.company.display_invoice_tax_company_currency = True
        cls.eur = cls.setup_other_currency("EUR", rates=[("2026-01-01", 1 / 5.0905)])

    def _render(self, currency):
        invoice = self.env["account.move"].create(
            {
                "move_type": "out_invoice",
                "partner_id": self.partner_a.id,
                "currency_id": currency.id,
                "invoice_date": "2026-02-01",
                "invoice_line_ids": [
                    (0, 0, {"product_id": self.product_a.id, "price_unit": 1000})
                ],
            }
        )
        invoice.action_post()
        html, _type = self.env["ir.actions.report"]._render_qweb_html(
            "account.report_invoice", invoice.ids
        )
        # The decimal separator depends on the language of the partner.
        return " ".join(html.decode().split()).replace(",", ".")

    def test_exchange_rate(self):
        """The rate is printed as the value of one unit of the invoice currency."""
        html = self._render(self.eur)
        self.assertIn("l10n_ro_company_currency_heading", html)
        self.assertIn("5.0905", html)
        self.assertNotIn("0.1964", html)
        self.assertNotIn("tax_computation_company_currency", html)

    def test_no_amounts_in_company_currency(self):
        html = self._render(self.env.company.currency_id)
        self.assertNotIn("l10n_ro_company_currency_heading", html)
