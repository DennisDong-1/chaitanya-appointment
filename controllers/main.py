# -*- coding: utf-8 -*-
import json

from odoo import http
from odoo.http import request


class ChaitanyaAppointmentController(http.Controller):

    @http.route('/chaitanya/services', type='http', auth='public', website=True, sitemap=True)
    def services_page(self, category=None, **kwargs):
        Category = request.env['chaitanya.appointment.service.category'].sudo()
        Service = request.env['chaitanya.appointment.service'].sudo()

        categories = Category.search([
            ('active', '=', True),
            ('website_published', '=', True),
        ])
        domain = [('active', '=', True), ('website_published', '=', True)]
        if category:
            cat = Category.search([('id', '=', int(category))], limit=1)
            if cat:
                domain.append(('category_id', '=', cat.id))
        services = Service.search(domain, order='category_id, sequence, name')

        return request.render('chaitanya_appointment.services_page', {
            'categories': categories,
            'services': services,
            'active_category_id': int(category) if category else False,
        })

    @http.route('/chaitanya/service/<int:service_id>', type='http', auth='public', website=True)
    def service_detail(self, service_id, **kwargs):
        service = request.env['chaitanya.appointment.service'].sudo().browse(service_id)
        if not service.exists() or not service.website_published:
            return request.not_found()
        return request.render('chaitanya_appointment.service_detail_page', {
            'service': service,
        })

    @http.route('/chaitanya/api/slots', type='http', auth='public', methods=['GET'], csrf=False)
    def api_slots(self, service_id, date, provider_id=None, **kwargs):
        slots = request.env['chaitanya.appointment.booking'].sudo().get_available_slots(
            int(service_id),
            date,
            int(provider_id) if provider_id else None,
        )
        return request.make_response(
            json.dumps({'slots': slots}),
            headers=[('Content-Type', 'application/json')],
        )

    @http.route('/chaitanya/api/providers', type='http', auth='public', methods=['GET'], csrf=False)
    def api_providers(self, service_id, start_datetime, **kwargs):
        providers = request.env['chaitanya.appointment.booking'].sudo().get_available_providers(
            int(service_id),
            start_datetime,
        )
        return request.make_response(
            json.dumps({'providers': providers}),
            headers=[('Content-Type', 'application/json')],
        )
