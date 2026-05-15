# -*- coding: utf-8 -*-
from odoo import fields, models


class ChaitanyaAppointmentServiceCategory(models.Model):
    _name = 'chaitanya.appointment.service.category'
    _description = 'Service Category'
    _order = 'sequence, name'

    name = fields.Char(required=True, translate=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    description = fields.Html(translate=True)
    website_published = fields.Boolean(string='Published on website', default=True)

    service_ids = fields.One2many(
        'chaitanya.appointment.service',
        'category_id',
        string='Services',
    )
    service_count = fields.Integer(compute='_compute_service_count')

    def _compute_service_count(self):
        grouped = self.env['chaitanya.appointment.service'].read_group(
            [('category_id', 'in', self.ids)],
            ['category_id'],
            ['category_id'],
        )
        counts = {g['category_id'][0]: g['category_id_count'] for g in grouped}
        for rec in self:
            rec.service_count = counts.get(rec.id, 0)
