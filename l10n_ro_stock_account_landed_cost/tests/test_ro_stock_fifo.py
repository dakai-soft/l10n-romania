# Copyright (C) 2020 Terrabit
# Copyright (C) 2025 NextERP Romania
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

import logging
import os
from contextlib import closing

from odoo.tests import new_test_user

_logger = logging.getLogger(__name__)


class LandedCostFifoCases:
    def test_ro_stock_product_fifo(self):
        module_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        filename = "test_cases_fifo.csv"
        test_cases = self.read_test_cases_from_csv_file(filename, module_dir=module_dir)
        for case in test_cases.values():
            _logger.info(
                "Running test case: %s - %s", case.get("code"), case.get("name")
            )
            with self.subTest(case=case), closing(self.cr.savepoint()):
                self.run_test_case(case)

    def test_button_create_landed_costs(self):
        purchase = self.env["purchase.order"].create(
            {
                "partner_id": self.supplier_1.id,
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product_fifo.id,
                            "product_qty": 1.0,
                            "price_unit": 100.0,
                        },
                    )
                ],
            }
        )
        purchase.button_confirm()
        picking = purchase.picking_ids
        picking.move_ids._set_quantity_done(1.0)
        picking.button_validate()

        invoice = (
            self.env["account.move"]
            .with_context(default_move_type="in_invoice")
            .create(
                {
                    "move_type": "in_invoice",
                    "partner_id": self.supplier_1.id,
                    "invoice_date": purchase.date_order,
                    "invoice_line_ids": [
                        (
                            0,
                            0,
                            {
                                "product_id": self.landed_cost.id,
                                "price_unit": 50.0,
                                "quantity": 1.0,
                                "purchase_line_id": purchase.order_line[0].id,
                            },
                        )
                    ],
                }
            )
        )
        invoice.action_post()

        # Apelăm metoda button_create_landed_costs
        action = invoice.button_create_landed_costs()
        self.assertEqual(action.get("res_model"), "stock.landed.cost")

        landed_cost = self.env["stock.landed.cost"].browse(action.get("res_id"))
        self.assertTrue(landed_cost.exists())
        self.assertEqual(landed_cost.vendor_bill_id, invoice)
        self.assertIn(picking, landed_cost.picking_ids)

        # The warehouse worker, without access to bills and costs, prints the value.
        landed_cost.cost_lines = [
            (
                0,
                0,
                {
                    "product_id": self.landed_cost.id,
                    "price_unit": 50.0,
                    "split_method": "equal",
                    "account_id": self.account_expense.id,
                },
            )
        ]
        landed_cost.button_validate()
        self.assertEqual(landed_cost.state, "done")
        worker = new_test_user(
            self.env,
            login="landed_cost_worker",
            groups="stock.group_stock_user",
            company_id=self.env.company.id,
            company_ids=[(6, 0, self.env.company.ids)],
        )
        move = picking.move_ids.with_user(worker)
        self.assertEqual(move._get_value_from_extra(1.0)["value"], 50.0)
