# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import UserError


class EstatePropertyTag(models.Model):
    _name = 'estate.property.tag'
    _description = 'Real Estate Property Tag'
    _order = 'name'

    name = fields.Char(string='Name', required=True)
    color = fields.Integer(string='Color')
    
    _sql_constraints = [
        ('name_unique', 'UNIQUE(name)', 'Tag name must be unique!'),
    ]

    @api.ondelete(at_uninstall=False)
    def _unlink_check_usage(self):
        """Warn when deleting tags that are in use"""
        for record in self:
            properties_with_tag = self.env['estate.property'].search([
                ('tag_ids', 'in', record.id)
            ])
            if properties_with_tag:
                raise UserError(
                    f"Cannot delete tag '{record.name}' because it is used by {len(properties_with_tag)} properties!"
                )
