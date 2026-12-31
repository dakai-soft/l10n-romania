# Copyright (C) 2026 Dakai Soft SRL
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).


class PickingValuedLocationsCases:
    def _deliver_from_two_locations(self):
        """Sell 8 pieces kept as 5 + 5 in two locations."""
        for location in (self.location_sub_1, self.location_sub_2):
            self.env["stock.quant"]._update_available_quantity(
                self.product_avg, location, 5
            )
        order = self.env["sale.order"].create(
            {
                "partner_id": self.customer_1.id,
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product_avg.id,
                            "product_uom_qty": 8,
                            "price_unit": 150,
                            "tax_ids": [],
                        },
                    )
                ],
            }
        )
        order.action_confirm()
        picking = order.picking_ids
        picking.action_assign()
        self.assertEqual(len(picking.move_line_ids), 2)
        return picking

    def test_price_unit_from_two_locations(self):
        """The line printed the price twice: 300 instead of 150."""
        picking = self._deliver_from_two_locations()
        (line,) = picking.move_line_ids._get_aggregated_product_quantities().values()
        self.assertAlmostEqual(line["l10n_ro_price_unit"], 150)
        self.assertAlmostEqual(line["l10n_ro_price_subtotal"], 1200)
        self.assertAlmostEqual(line["quantity"], 8)

    def test_price_unit_is_averaged(self):
        """Different prices on one printed line: weighted by quantity."""
        picking = self._deliver_from_two_locations()
        first, second = picking.move_line_ids.sorted("quantity")
        first.l10n_ro_price_unit, second.l10n_ro_price_unit = 100, 180
        self.assertEqual((first.quantity, second.quantity), (3, 5))
        self.assertAlmostEqual(
            picking.move_line_ids._get_l10n_ro_average_price_unit(), 150
        )
