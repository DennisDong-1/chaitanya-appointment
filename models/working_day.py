# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class ChaitanyaAppointmentWorkingDay(models.Model):
    _name = 'chaitanya.appointment.working_day'
    _description = 'Provider Working Day'
    _order = 'provider_id, weekday'

    provider_id = fields.Many2one(
        'chaitanya.appointment.provider',
        required=True,
        ondelete='cascade',
    )
    weekday = fields.Selection(
        [(str(i), d) for i, d in [
            (0, 'Monday'), (1, 'Tuesday'), (2, 'Wednesday'), (3, 'Thursday'),
            (4, 'Friday'), (5, 'Saturday'), (6, 'Sunday'),
        ]],
        required=True,
        string='Weekday',
    )
    start_time = fields.Float(
        required=True,
        help='Hours in 24h format, e.g. 9.5 = 09:30',
    )
    end_time = fields.Float(
        required=True,
        help='Hours in 24h format, e.g. 17.0 = 17:00',
    )

    @api.constrains('start_time', 'end_time')
    def _check_times(self):
        for rec in self:
            if rec.end_time <= rec.start_time:
                raise ValidationError(
                    _('End time must be after start time for %(provider)s on %(day)s.'),
                    provider=rec.provider_id.name,
                    day=dict(rec._fields['weekday'].selection).get(rec.weekday),
                )
