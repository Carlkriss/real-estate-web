# -*- coding: utf-8 -*-

from odoo import models, fields, api


class ResUsers(models.Model):
    _inherit = 'res.users'
    
    property_ids = fields.One2many(
        'estate.property', 
        'salesperson_id', 
        string='Properties',
        domain=[('state', 'not in', ['sold', 'canceled'])]
    )
    property_count = fields.Integer(
        string='Property Count',
        compute='_compute_property_count'
    )
    sold_property_count = fields.Integer(
        string='Sold Properties',
        compute='_compute_sold_property_count'
    )
    total_sales_amount = fields.Float(
        string='Total Sales',
        compute='_compute_total_sales_amount'
    )

    @api.depends('property_ids')
    def _compute_property_count(self):
        """Count active properties for this user"""
        for user in self:
            user.property_count = len(user.property_ids.filtered(
                lambda p: p.state not in ['sold', 'canceled']
            ))

    def _compute_sold_property_count(self):
        """Count sold properties for this user"""
        for user in self:
            sold_properties = self.env['estate.property'].search([
                ('salesperson_id', '=', user.id),
                ('state', '=', 'sold')
            ])
            user.sold_property_count = len(sold_properties)

    def _compute_total_sales_amount(self):
        """Calculate total sales amount for this user"""
        for user in self:
            sold_properties = self.env['estate.property'].search([
                ('salesperson_id', '=', user.id),
                ('state', '=', 'sold')
            ])
            user.total_sales_amount = sum(sold_properties.mapped('selling_price'))

    def action_view_properties(self):
        """Open user's properties"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'My Properties',
            'res_model': 'estate.property',
            'view_mode': 'tree,form,kanban',
            'domain': [('salesperson_id', '=', self.id)],
            'context': {'default_salesperson_id': self.id},
        }
