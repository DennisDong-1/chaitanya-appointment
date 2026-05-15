# -*- coding: utf-8 -*-
from datetime import timedelta

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class ChaitanyaAppointmentBooking(models.Model):
    _name = 'chaitanya.appointment.booking'
    _description = 'Appointment Booking'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'start_datetime desc'

    name = fields.Char(
        string='Reference',
        readonly=True,
        copy=False,
        default=lambda self: _('New'),
    )

    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled'),
        ('completed', 'Completed'),
    ], default='draft', tracking=True)

    purpose = fields.Selection([
        ('book', 'Book'),
        ('gift', 'Gift'),
    ], default='book', required=True, tracking=True)

    booking_method = fields.Selection([
        ('therapist', 'Book by therapist'),
        ('availability', 'Book by availability'),
    ], default='therapist', required=True)

    service_id = fields.Many2one(
        'chaitanya.appointment.service',
        required=True,
        tracking=True,
    )
    provider_id = fields.Many2one(
        'chaitanya.appointment.provider',
        required=True,
        tracking=True,
    )

    start_datetime = fields.Datetime(required=True, tracking=True)
    end_datetime = fields.Datetime(compute='_compute_end', store=True)

    partner_id = fields.Many2one('res.partner', string='Customer account')
    customer_name = fields.Char(required=True)
    customer_email = fields.Char()
    customer_phone = fields.Char()

    currency_id = fields.Many2one(
        related='service_id.currency_id',
        store=True,
    )
    price_unit = fields.Monetary(
        related='service_id.price',
        string='Service price',
    )
    voucher_code = fields.Char()
    voucher_discount = fields.Monetary(
        currency_field='currency_id',
        default=0.0,
    )
    membership_discount_percent = fields.Float(
        string='Membership discount (%)',
        default=0.0,
    )
    amount_discount = fields.Monetary(
        compute='_compute_amounts',
        store=True,
        currency_field='currency_id',
    )
    amount_total = fields.Monetary(
        compute='_compute_amounts',
        store=True,
        currency_field='currency_id',
    )

    payment_method = fields.Selection([
        ('online', 'Pay online'),
        ('onsite', 'Pay on site'),
    ], default='onsite', required=True)
    payment_state = fields.Selection([
        ('not_required', 'Not required'),
        ('pending', 'Pending'),
        ('paid', 'Paid'),
    ], default='pending', tracking=True)

    gift_delivery = fields.Selection([
        ('email', 'Email voucher'),
        ('local', 'Local delivery'),
    ])
    gift_recipient_name = fields.Char()
    gift_recipient_email = fields.Char()
    gift_recipient_phone = fields.Char()
    gift_message = fields.Text()
    gift_street = fields.Char(string='Delivery street')
    gift_city = fields.Char()
    gift_zip = fields.Char()
    gift_country_id = fields.Many2one('res.country')

    notes = fields.Text()

    @api.depends('start_datetime', 'service_id')
    def _compute_end(self):
        for rec in self:
            if rec.start_datetime and rec.service_id:
                rec.end_datetime = rec.start_datetime + timedelta(
                    minutes=rec.service_id.duration_minutes
                )
            else:
                rec.end_datetime = False

    @api.depends(
        'service_id.price',
        'voucher_discount',
        'membership_discount_percent',
    )
    def _compute_amounts(self):
        for rec in self:
            base = rec.service_id.price or 0.0
            membership = base * (rec.membership_discount_percent / 100.0)
            discount = rec.voucher_discount + membership
            rec.amount_discount = discount
            rec.amount_total = max(base - discount, 0.0)

    @api.onchange('partner_id')
    def _onchange_partner_id(self):
        if self.partner_id:
            self.customer_name = self.partner_id.name
            self.customer_email = self.partner_id.email
            self.customer_phone = self.partner_id.phone or self.partner_id.mobile
            if self.partner_id.chaitanya_member:
                self.membership_discount_percent = 10.0

    @api.onchange('payment_method')
    def _onchange_payment_method(self):
        if self.payment_method == 'onsite':
            self.payment_state = 'not_required'
        elif self.payment_state == 'not_required':
            self.payment_state = 'pending'

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'chaitanya.appointment.booking'
                ) or _('New')
            if vals.get('payment_method') == 'onsite':
                vals.setdefault('payment_state', 'not_required')
        self._check_batch_overlap(vals_list)
        for vals in vals_list:
            start_dt, end_dt, provider_id = self._interval_from_vals(vals)
            if start_dt and end_dt and provider_id:
                self._check_provider_overlap(start_dt, end_dt, provider_id)
        return super().create(vals_list)

    def write(self, vals):
        trigger = {'start_datetime', 'service_id', 'provider_id'}
        if trigger & vals.keys():
            for rec in self:
                start_dt, end_dt, provider_id = self._interval_from_vals(vals, record=rec)
                if start_dt and end_dt and provider_id:
                    self._check_provider_overlap(
                        start_dt, end_dt, provider_id, exclude_booking_id=rec.id
                    )
        return super().write(vals)

    def _interval_from_vals(self, vals, record=None):
        Service = self.env['chaitanya.appointment.service']

        start = vals.get('start_datetime')
        if start is None and record:
            start = record.start_datetime

        service_id = vals.get('service_id')
        if service_id is None and record:
            service_id = record.service_id.id

        provider_id = vals.get('provider_id')
        if provider_id is None and record:
            provider_id = record.provider_id.id

        if not start or not service_id or not provider_id:
            return None, None, None

        service = Service.browse(service_id)
        if not service.exists():
            return None, None, None

        start_dt = fields.Datetime.to_datetime(start)
        end_dt = start_dt + timedelta(minutes=service.duration_minutes)
        return start_dt, end_dt, provider_id

    def _check_provider_overlap(self, start_dt, end_dt, provider_id, exclude_booking_id=None):
        if not start_dt or not end_dt or not provider_id:
            return
        domain = [
            ('provider_id', '=', provider_id),
            ('state', '!=', 'cancelled'),
            ('start_datetime', '<', end_dt),
            ('end_datetime', '>', start_dt),
        ]
        if exclude_booking_id:
            domain.append(('id', '!=', exclude_booking_id))
        if self.search_count(domain, limit=1):
            raise ValidationError(
                _('This time slot overlaps an existing appointment for this provider.')
            )

    def _check_batch_overlap(self, vals_list):
        intervals = []
        for vals in vals_list:
            start_dt, end_dt, provider_id = self._interval_from_vals(vals)
            if start_dt and end_dt and provider_id:
                intervals.append((provider_id, start_dt, end_dt))
        for i, (p1, s1, e1) in enumerate(intervals):
            for j, (p2, s2, e2) in enumerate(intervals):
                if j <= i:
                    continue
                if p1 == p2 and s1 < e2 and e1 > s2:
                    raise ValidationError(
                        _('Two bookings in the same request overlap for the same provider.')
                    )

    @api.constrains('purpose', 'gift_delivery', 'gift_recipient_email', 'gift_street')
    def _check_gift_fields(self):
        for rec in self:
            if rec.purpose != 'gift':
                continue
            if not rec.gift_delivery:
                raise ValidationError(_('Please choose a gift delivery method.'))
            if rec.gift_delivery == 'email' and not rec.gift_recipient_email:
                raise ValidationError(_('Gift email delivery requires a recipient email.'))
            if rec.gift_delivery == 'local' and not rec.gift_street:
                raise ValidationError(_('Local gift delivery requires a delivery address.'))

    def action_confirm(self):
        for rec in self:
            rec._check_provider_overlap(
                rec.start_datetime,
                rec.end_datetime,
                rec.provider_id.id,
                exclude_booking_id=rec.id,
            )
        self.write({'state': 'confirmed'})

    def action_cancel(self):
        self.write({'state': 'cancelled'})

    def action_complete(self):
        self.write({'state': 'completed'})

    def action_mark_paid(self):
        self.write({'payment_state': 'paid'})
