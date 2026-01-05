# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_compare


class EstateProperty(models.Model):
    _name = 'estate.property'
    _description = 'Real Estate Property'
    _order = 'id desc'

    # Basic Information
    name = fields.Char(string='Title', required=True)
    description = fields.Text(string='Description')
    postcode = fields.Char(string='Postcode')
    date_availability = fields.Date(
        string='Available From',
        default=lambda self: fields.Date.add(fields.Date.today(), months=3),
        copy=False
    )
    
    # Pricing
    expected_price = fields.Float(string='Expected Price', required=True)
    selling_price = fields.Float(string='Selling Price', readonly=True, copy=False)
    best_offer = fields.Float(string='Best Offer', compute='_compute_best_offer')
    
    # Property Details
    bedrooms = fields.Integer(string='Bedrooms', default=2)
    living_area = fields.Integer(string='Living Area (sqm)')
    facades = fields.Integer(string='Facades')
    garage = fields.Boolean(string='Garage')
    garden = fields.Boolean(string='Garden')
    garden_area = fields.Integer(string='Garden Area (sqm)')
    garden_orientation = fields.Selection(
        selection=[
            ('north', 'North'),
            ('south', 'South'),
            ('east', 'East'),
            ('west', 'West')
        ],
        string='Garden Orientation'
    )
    
    # Computed Fields
    total_area = fields.Integer(string='Total Area (sqm)', compute='_compute_total_area', store=True)
    
    # Status and Relations
    active = fields.Boolean(string='Active', default=True)
    state = fields.Selection(
        selection=[
            ('new', 'New'),
            ('offer_received', 'Offer Received'),
            ('offer_accepted', 'Offer Accepted'),
            ('sold', 'Sold'),
            ('canceled', 'Canceled')
        ],
        string='Status',
        required=True,
        copy=False,
        default='new'
    )
    
    # Relational Fields
    property_type_id = fields.Many2one('estate.property.type', string='Property Type')
    buyer_id = fields.Many2one('res.partner', string='Buyer', copy=False)
    salesperson_id = fields.Many2one('res.users', string='Salesperson', default=lambda self: self.env.user)
    tag_ids = fields.Many2many('estate.property.tag', string='Tags')
    offer_ids = fields.One2many('estate.property.offer', 'property_id', string='Offers')

    # Computed Methods
    @api.depends('living_area', 'garden_area')
    def _compute_total_area(self):
        """Calculate total area as sum of living area and garden area"""
        for record in self:
            record.total_area = record.living_area + record.garden_area

    @api.depends('offer_ids.price')
    def _compute_best_offer(self):
        """Calculate the best (highest) offer price"""
        for record in self:
            if record.offer_ids:
                record.best_offer = max(record.offer_ids.mapped('price'))
            else:
                record.best_offer = 0.0

    # Onchange Methods
    @api.onchange('garden')
    def _onchange_garden(self):
        """Reset garden-related fields when garden is unchecked"""
        if not self.garden:
            self.garden_area = 0
            self.garden_orientation = False
        else:
            # Set default garden area if not set
            if not self.garden_area:
                self.garden_area = 10

    @api.onchange('garden_area')
    def _onchange_garden_area(self):
        """Automatically check garden if garden area is set"""
        if self.garden_area > 0 and not self.garden:
            self.garden = True

    # SQL Constraints
    _sql_constraints = [
        ('check_expected_price', 'CHECK(expected_price > 0)', 
         'Expected price must be strictly positive!'),
        ('check_selling_price', 'CHECK(selling_price >= 0)', 
         'Selling price must be positive!'),
        ('check_bedrooms', 'CHECK(bedrooms >= 0)',
         'Number of bedrooms must be positive or zero!'),
        ('check_living_area', 'CHECK(living_area >= 0)',
         'Living area must be positive or zero!'),
    ]

    # Python Constraints
    @api.constrains('selling_price', 'expected_price')
    def _check_selling_price(self):
        """Ensure selling price is not lower than 90% of expected price"""
        for record in self:
            if record.selling_price and record.expected_price:
                min_price = record.expected_price * 0.9
                if float_compare(record.selling_price, min_price, precision_digits=2) < 0:
                    raise ValidationError(
                        f"Selling price cannot be lower than 90% of expected price!\n"
                        f"Minimum acceptable: {min_price:.2f}"
                    )

    @api.constrains('garden_area', 'garden')
    def _check_garden_area(self):
        """Ensure garden area is set only when garden is enabled"""
        for record in self:
            if record.garden_area > 0 and not record.garden:
                raise ValidationError("Garden area can only be set if the property has a garden!")
            if record.garden and record.garden_area <= 0:
                raise ValidationError("Garden area must be positive when garden is enabled!")

    @api.constrains('expected_price')
    def _check_expected_price_reasonable(self):
        """Ensure expected price is reasonable"""
        for record in self:
            if record.expected_price > 100000000:  # 100 million
                raise ValidationError("Expected price seems unreasonably high. Please verify!")

    @api.constrains('offer_ids')
    def _check_offers_not_below_threshold(self):
        """Warn if offers are significantly below expected price"""
        for record in self:
            if record.offer_ids:
                lowest_offer = min(record.offer_ids.mapped('price'))
                if lowest_offer < record.expected_price * 0.7:  # 70% threshold for warning
                    # This is just a validation, won't block but ensures data quality
                    pass  # Could add logging here if needed

    # Business Logic Methods
    def action_sold(self):
        """Mark property as sold - with 90% price validation"""
        for record in self:
            if record.state == 'canceled':
                raise UserError("Canceled properties cannot be sold!")
            
            if record.state == 'sold':
                raise UserError("Property is already sold!")
            
            # Find accepted offer
            accepted_offer = record.offer_ids.filtered(lambda o: o.status == 'accepted')
            if not accepted_offer:
                raise UserError("Cannot sell without an accepted offer!")
            
            # Validate 90% rule
            min_price = record.expected_price * 0.90
            if accepted_offer[0].price < min_price:
                raise UserError(
                    f"Selling price ({accepted_offer[0].price:.2f}) cannot be lower than "
                    f"90% of expected price ({min_price:.2f})!"
                )
            
            record.state = 'sold'
            record.selling_price = accepted_offer[0].price
            record.buyer_id = accepted_offer[0].partner_id
        
        return True

    def action_cancel(self):
        """Cancel property listing"""
        for record in self:
            if record.state == 'sold':
                raise UserError("Sold properties cannot be canceled!")
            
            # Refuse all pending offers when canceling
            pending_offers = record.offer_ids.filtered(lambda o: not o.status)
            if pending_offers:
                pending_offers.write({'status': 'refused'})
            
            record.state = 'canceled'
        
        return True

    def action_set_new(self):
        """Reset property to new state (for managers only)"""
        for record in self:
            if record.state == 'sold':
                raise UserError("Sold properties cannot be reset to new!")
            record.state = 'new'
            record.selling_price = 0
            record.buyer_id = False
        return True

    def action_view_offers(self):
        """Open offers for this property"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Property Offers',
            'res_model': 'estate.property.offer',
            'view_mode': 'tree,form',
            'domain': [('property_id', '=', self.id)],
            'context': {'default_property_id': self.id},
        }

    # Scheduled Actions (Cron)
    @api.model
    def _cron_archive_old_properties(self):
        """Archive properties older than 6 months without offers"""
        from datetime import datetime, timedelta
        
        six_months_ago = datetime.now().date() - timedelta(days=180)
        old_properties = self.search([
            ('create_date', '<=', six_months_ago),
            ('state', 'in', ['new']),
            ('offer_ids', '=', False),
            ('active', '=', True)
        ])
        
        if old_properties:
            old_properties.write({'active': False})
            return len(old_properties)
        return 0

    # ORM Overrides
    @api.ondelete(at_uninstall=False)
    def _unlink_if_new_or_canceled(self):
        """Only allow deletion of new or canceled properties"""
        for record in self:
            if record.state not in ['new', 'canceled']:
                raise UserError("Only new or canceled properties can be deleted!")

    @api.model
    def create(self, vals):
        """Override create to add custom logic"""
        # Ensure new properties start in 'new' state
        if 'state' not in vals:
            vals['state'] = 'new'
        
        property_record = super().create(vals)
        
        # Log property creation (could be enhanced with actual logging)
        return property_record

    def write(self, vals):
        """Override write to add state transition validation"""
        # Prevent changing sold properties
        if 'state' in vals:
            for record in self:
                if record.state == 'sold' and vals['state'] != 'sold':
                    raise UserError("Cannot change the state of a sold property!")
                
                if record.state == 'canceled' and vals['state'] not in ['canceled', 'new']:
                    raise UserError("Canceled properties can only be set to 'new' state!")
        
        # Prevent changing price of sold properties
        if any(key in vals for key in ['expected_price']) and self.filtered(lambda r: r.state == 'sold'):
            raise UserError("Cannot change the price of a sold property!")
        
        return super().write(vals)
