# -*- coding: utf-8 -*-
from datetime import datetime, timedelta

import pytz

from odoo import api, fields, models


class ChaitanyaAppointmentBooking(models.Model):
    _inherit = 'chaitanya.appointment.booking'

    @api.model
    def _booking_timezone(self):
        tz_name = (
            self.env.user.tz
            or self.env.company.partner_id.tz
            or 'UTC'
        )
        return pytz.timezone(tz_name)

    @staticmethod
    def _float_to_hours_minutes(float_time):
        hours = int(float_time)
        minutes = int(round((float_time - hours) * 60))
        if minutes >= 60:
            hours += 1
            minutes = 0
        return hours, minutes

    @api.model
    def _local_to_utc_naive(self, day, hours, minutes, tz):
        local_dt = tz.localize(datetime(day.year, day.month, day.day, hours, minutes))
        return local_dt.astimezone(pytz.UTC).replace(tzinfo=None)

    @api.model
    def _providers_for_service(self, service, provider_id=None):
        domain = [
            ('active', '=', True),
            ('service_ids', 'in', service.id),
        ]
        if provider_id:
            domain.append(('id', '=', provider_id))
        return self.env['chaitanya.appointment.provider'].search(domain)

    @api.model
    def _slot_is_free(self, provider_id, start_dt, end_dt):
        return not self.search_count([
            ('provider_id', '=', provider_id),
            ('state', '!=', 'cancelled'),
            ('start_datetime', '<', end_dt),
            ('end_datetime', '>', start_dt),
        ], limit=1)

    @api.model
    def _iter_slots_for_provider_day(self, provider, service, day, tz):
        weekday = str(day.weekday())
        working_days = provider.working_day_ids.filtered(lambda w: w.weekday == weekday)
        duration = timedelta(minutes=service.duration_minutes)
        step = timedelta(minutes=service.slot_step_minutes or 15)

        for wd in working_days:
            start_h, start_m = self._float_to_hours_minutes(wd.start_time)
            end_h, end_m = self._float_to_hours_minutes(wd.end_time)
            cursor = self._local_to_utc_naive(day, start_h, start_m, tz)
            day_end = self._local_to_utc_naive(day, end_h, end_m, tz)

            while cursor + duration <= day_end:
                slot_end = cursor + duration
                if self._slot_is_free(provider.id, cursor, slot_end):
                    yield {
                        'provider_id': provider.id,
                        'provider_name': provider.name,
                        'start_datetime': fields.Datetime.to_string(cursor),
                        'end_datetime': fields.Datetime.to_string(slot_end),
                    }
                cursor += step

    @api.model
    def get_available_slots(self, service_id, date, provider_id=None):
        """Slots for one day — book-by-therapist or book-by-availability (optional provider)."""
        service = self.env['chaitanya.appointment.service'].browse(service_id)
        if not service.exists():
            return []

        if isinstance(date, str):
            day = fields.Date.to_date(date)
        else:
            day = date

        tz = self._booking_timezone()
        providers = self._providers_for_service(service, provider_id=provider_id)

        slots = []
        for provider in providers:
            slots.extend(self._iter_slots_for_provider_day(provider, service, day, tz))
        slots.sort(key=lambda s: (s['start_datetime'], s['provider_name']))
        return slots

    @api.model
    def get_available_providers(self, service_id, start_datetime):
        """Providers free at a given start time (book-by-availability path)."""
        service = self.env['chaitanya.appointment.service'].browse(service_id)
        if not service.exists():
            return []

        start_dt = fields.Datetime.to_datetime(start_datetime)
        end_dt = start_dt + timedelta(minutes=service.duration_minutes)

        providers = self._providers_for_service(service)
        result = []
        for provider in providers:
            if self._slot_is_free(provider.id, start_dt, end_dt):
                result.append({
                    'id': provider.id,
                    'name': provider.name,
                    'bio': provider.bio or '',
                })
        return result
