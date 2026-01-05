# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import UserError


class EstatePropertyType(models.Model):
    _name = 'estate.property.type'
    _description = 'Real Estate Property Type'
    _order = 'sequence, name'

    name = fields.Char(string='Name', required=True)
    sequence = fields.Integer(string='Sequence', default=10)
    property_ids = fields.One2many('estate.property', 'property_type_id', string='Properties')
    property_count = fields.Integer(string='Property Count', compute='_compute_property_count')
    
    _sql_constraints = [
        ('name_unique', 'UNIQUE(name)', 'Property type name must be unique!'),
    ]

    @api.depends('property_ids')
    def _compute_property_count(self):
        """Compute the number of properties for this type"""
        for record in self:
            record.property_count = len(record.property_ids)

    def action_view_properties(self):
        """Open properties of this type"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': f'{self.name} Properties',
            'res_model': 'estate.property',
            'view_mode': 'tree,form,kanban',
            'domain': [('property_type_id', '=', self.id)],
            'context': {'default_property_type_id': self.id},
        }

    @api.ondelete(at_uninstall=False)
    def _unlink_if_no_properties(self):
        """Prevent deletion of property types that have properties"""
        for record in self:
            if record.property_ids:
                raise UserError(
                    f"Cannot delete property type '{record.name}' because it has {len(record.property_ids)} associated properties!"
                )
