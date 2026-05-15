# -*- coding: utf-8 -*-
from odoo import fields, models


class ChaitanyaAppointmentService(models.Model):
    _name = 'chaitanya.appointment.service'
    _description = 'Appointment Service'
    _order = 'category_id, sequence, name'

    name = fields.Char(required=True, translate=True)
    active = fields.Boolean(default=True)
    sequence = fields.Integer(default=10)
    website_published = fields.Boolean(string='Published on website', default=True)

    category_id = fields.Many2one(
        'chaitanya.appointment.service.category',
        string='Category',
        ondelete='restrict',
    )

    duration_minutes = fields.Integer(default=60, required=True)
    slot_step_minutes = fields.Integer(
        default=15,
        string='Slot step (minutes)',
        help='Grid step when generating bookable time slots.',
    )
    price = fields.Monetary(currency_field='currency_id')
    currency_id = fields.Many2one(
        'res.currency',
        default=lambda self: self.env.company.currency_id,
        required=True,
    )

    description = fields.Html(string='Overview', translate=True)
    benefits = fields.Html(translate=True)
    provider_ids = fields.Many2many(
        'chaitanya.appointment.provider',
        'chaitanya_appointment_provider_service_rel',
        'service_id',
        'provider_id',
        string='Therapists',
    )
