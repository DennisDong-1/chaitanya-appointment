# -*- coding: utf-8 -*-
from odoo import fields, models


class ChaitanyaAppointmentProvider(models.Model):
    _name = 'chaitanya.appointment.provider'
    _description = 'Therapist / Provider'
    _order = 'name'

    name = fields.Char(required=True)
    active = fields.Boolean(default=True)
    partner_id = fields.Many2one('res.partner', string='Linked contact')
    bio = fields.Html(translate=True, string='Profile')

    service_ids = fields.Many2many(
        'chaitanya.appointment.service',
        'chaitanya_appointment_provider_service_rel',
        'provider_id',
        'service_id',
        string='Services offered',
    )
    working_day_ids = fields.One2many(
        'chaitanya.appointment.working_day',
        'provider_id',
        string='Working hours',
    )
