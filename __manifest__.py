# -*- coding: utf-8 -*-
{
    'name': 'Chaitanya Booking',
    'version': '18.0.1.0.0',
    'category': 'Website',
    'summary': 'Spa & wellness booking: services, therapists, availability, gifts',
    'depends': ['base', 'mail', 'website', 'portal'],
    'data': [
        'security/ir.model.access.csv',
        'data/sequence.xml',
        'data/service_category_data.xml',
        'views/service_category_views.xml',
        'views/service_views.xml',
        'views/provider_views.xml',
        'views/working_day_views.xml',
        'views/booking_views.xml',
        'views/menus.xml',
        'views/website_templates.xml',
    ],
    'application': True,
    'installable': True,
    'license': 'LGPL-3',
}
