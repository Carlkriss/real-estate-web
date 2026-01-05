# -*- coding: utf-8 -*-

from odoo import http
from odoo.http import request


class EstateWebsite(http.Controller):
    """Controller for Real Estate website pages"""

    def _property_domain(self, params):
        """Build a reusable domain from common filter params."""
        domain = [
            ('active', '=', True),
            ('state', 'not in', ['sold', 'canceled']),
        ]
        if params.get('type'):
            domain.append(('property_type_id', '=', int(params['type'])))
        if params.get('beds'):
            try:
                domain.append(('bedrooms', '>=', int(params['beds'])))
            except ValueError:
                pass
        if params.get('price_min'):
            try:
                domain.append(('expected_price', '>=', float(params['price_min'])))
            except ValueError:
                pass
        if params.get('price_max'):
            try:
                domain.append(('expected_price', '<=', float(params['price_max'])))
            except ValueError:
                pass
        if params.get('q'):
            search = params['q']
            domain.append(['|', ('name', 'ilike', search), ('description', 'ilike', search)])
        return domain

    @http.route(['/real-estate', '/'], type='http', auth='public', website=True)
    def homepage(self, **kwargs):
        """Landing page for the real estate site."""
        Property = request.env['estate.property'].sudo()
        featured_properties = Property.search(
            self._property_domain({}), order='expected_price desc', limit=8
        )
        latest_properties = Property.search(
            self._property_domain({}), order='create_date desc', limit=4
        )
        property_types = request.env['estate.property.type'].sudo().search([])
        return request.render('estate.homepage', {
            'featured_properties': featured_properties,
            'latest_properties': latest_properties,
            'property_types': property_types,
        })

    @http.route('/properties', type='http', auth='public', website=True)
    def properties_list(self, **kwargs):
        """Display all available properties with filters."""
        Property = request.env['estate.property'].sudo()
        domain = self._property_domain(kwargs)
        properties = Property.search(domain, order='create_date desc')
        featured_properties = Property.search(domain, order='expected_price desc', limit=3)
        property_types = request.env['estate.property.type'].sudo().search([])
        tags = request.env['estate.property.tag'].sudo().search([])
        return request.render('estate.properties_list', {
            'properties': properties,
            'featured_properties': featured_properties,
            'property_types': property_types,
            'tags': tags,
            'filters': kwargs,
        })

    @http.route('/property/<int:property_id>', type='http', auth='public', website=True)
    def property_detail(self, property_id, **kwargs):
        """Display property details page."""
        Property = request.env['estate.property'].sudo()
        property_obj = Property.browse(property_id)
        if not property_obj.exists():
            return request.not_found()

        similar_domain = [
            ('id', '!=', property_id),
            ('state', 'not in', ['sold', 'canceled']),
        ]
        if property_obj.property_type_id:
            similar_domain.append(('property_type_id', '=', property_obj.property_type_id.id))

        similar_properties = Property.search(similar_domain, order='expected_price desc', limit=3)

        return request.render('estate.property_detail', {
            'property': property_obj,
            'similar_properties': similar_properties,
        })

    @http.route('/real-estate/contact', type='http', auth='public', website=True)
    def contact(self, **kwargs):
        """Contact page for inquiries."""
        return request.render('estate.contact', {
            'contact_phone': "+1 (555) 123-4567",
            'contact_email': "hello@estatehub.com",
            'office_address': "123 Property Lane, Real Estate City, RC 12345",
        })

    @http.route('/real-estate/sell', type='http', auth='public', website=True)
    def sell_with_us(self, **kwargs):
        """Sell with us page."""
        return request.render('estate.sell_with_us', {})

    @http.route('/real-estate/agents', type='http', auth='public', website=True)
    def agents_list(self, **kwargs):
        """Agents listing page."""
        return request.render('estate.agents_list', {})

    @http.route('/real-estate/sell', type='http', auth='public', website=True)
    def sell_with_us(self, **kwargs):
        """Landing page for homeowners who want to list a property."""
        return request.render('estate.sell_with_us', {})
