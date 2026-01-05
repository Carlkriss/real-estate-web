# -*- coding: utf-8 -*-
{
    'name': 'Real Estate',
    'version': '1.0',
    'category': 'Sales',
    'summary': 'Real Estate Management System',
    'description': """
        Manage real estate properties with offers and sales tracking.
        
        Key Features:
        * Property management with detailed information
        * Property types and tags
        * Offer management system
        * Property state workflow
        * Business rules for pricing and sales
        * Public website for property listings
    """,
    'author': 'Your Company',
    'website': 'https://www.example.com',
    'depends': ['base', 'web', 'website', 'mail', 'base_automation'],
    'data': [
        # Security
        'security/estate_security.xml',
        'security/ir.model.access.csv',
        
        # Views (actions must be defined before menus reference them)
        'views/estate_property_views.xml',
        'views/estate_property_type_views.xml',
        'views/estate_property_tag_views.xml',
        'views/estate_property_offer_views.xml',
        # Menus must be declared before any view that references them
        'views/estate_menus.xml',
        'views/estate_dashboard_views.xml',
        
        # Reports
        'reports/estate_reports.xml',
        
        # Website Templates
        'templates/website_templates.xml',
        
        # Data
        'data/demo_data.xml',
        
        # Automated Actions
        'data/automated_actions/ir_cron.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'estate/static/src/css/estate_website.css',
            'estate/static/src/css/estate.css',
            'estate/static/src/js/**/*',
        ],
    },
    'demo': [
        'data/demo_data.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
}
