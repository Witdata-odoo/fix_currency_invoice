# -*- coding: utf-8 -*-
import logging

from odoo import models, fields, api, _

_logger = logging.getLogger(__name__)


class AccountMove(models.Model):
    _inherit = 'account.move'

    @api.onchange('currency_id')
    def _onchange_currency_convert_prices(self):
        # 1. Solo ejecutar esto en facturas y notas de crédito de clientes
        if self.move_type not in ['out_invoice', 'out_refund']:
            return

        # 2. Obtener la moneda guardada en base de datos (_origin) y la de la pantalla
        base_currency = self._origin.currency_id
        target_currency = self.currency_id

        # 3. Solo actuar si la factura ya tiene un origen guardado (evita errores al crear manual)
        if base_currency and target_currency:
            
            # Usar la fecha de la factura para buscar la cotización, o la de hoy
            date = self.invoice_date or fields.Date.context_today(self)
            company = self.company_id or self.env.company

            # 4. Obtener la tasa de conversión nativa de Odoo
            # Si target_currency vuelve a ser USD, rate será automáticamente 1.0
            rate = self.env['res.currency']._get_conversion_rate(
                base_currency, target_currency, company, date
            )

            # 5. Aplicar la conversión a las líneas
            for line in self.invoice_line_ids.filtered(lambda l: l.product_id):
                
                # Siempre partimos del precio en la base de datos (Ej: los 1000 originales)
                precio_original = line._origin.price_unit if line._origin else line.price_unit
                
                # Multiplicamos: Si es a ARS será * 1425. Si vuelve a USD será * 1.
                line.price_unit = precio_original * rate