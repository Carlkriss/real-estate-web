# -*- coding: utf-8 -*-

from datetime import timedelta
from odoo import models, fields, api
from odoo.exceptions import UserError


class EstatePropertyOffer(models.Model):
    _name = 'estate.property.offer'
    _description = 'Real Estate Property Offer'
    _order = 'price desc'

    price = fields.Float(string='Price', required=True)
    status = fields.Selection(
        selection=[
            ('accepted', 'Accepted'),
            ('refused', 'Refused')
        ],
        string='Status',
        copy=False
    )
    partner_id = fields.Many2one('res.partner', string='Partner', required=True)
    property_id = fields.Many2one('estate.property', string='Property', required=True)
    
    # Date fields
    validity = fields.Integer(string='Validity (days)', default=7)
    date_deadline = fields.Date(string='Deadline', compute='_compute_date_deadline', inverse='_inverse_date_deadline')
    create_date = fields.Datetime(string='Create Date', readonly=True)

    # Computed Methods
    @api.depends('create_date', 'validity')
    def _compute_date_deadline(self):
        """Calculate deadline based on creation date and validity"""
        for record in self:
            if record.create_date:
                record.date_deadline = (record.create_date + timedelta(days=record.validity)).date()
            else:
                record.date_deadline = (fields.Datetime.now() + timedelta(days=record.validity)).date()

    def _inverse_date_deadline(self):
        """Calculate validity when deadline is set"""
        for record in self:
            if record.date_deadline and record.create_date:
                delta = record.date_deadline - record.create_date.date()
                record.validity = delta.days

    # SQL Constraints
    _sql_constraints = [
        ('check_price', 'CHECK(price > 0)', 'Offer price must be strictly positive!'),
        ('check_validity', 'CHECK(validity > 0)', 'Validity must be at least 1 day!'),
    ]

    # Python Constraints
    @api.constrains('price', 'property_id')
    def _check_offer_price(self):
        """Validate offer price against property's expected price and existing offers"""
        for record in self:
            # Check if offer is too low (below 70% of expected price)
            if record.price < record.property_id.expected_price * 0.7:
                raise ValidationError(
                    f"Offer price ({record.price:.2f}) is too low!\n"
                    f"Minimum recommended: {record.property_id.expected_price * 0.7:.2f} "
                    f"(70% of expected price)"
                )
            
            # Check if new offer is lower than existing offers
            existing_offers = self.env['estate.property.offer'].search([
                ('property_id', '=', record.property_id.id),
                ('id', '!=', record.id)
            ])
            if existing_offers:
                max_existing = max(existing_offers.mapped('price'))
                if record.price <= max_existing:
                    raise ValidationError(
                        f"Offer price must be higher than existing offers!\n"
                        f"Current highest offer: {max_existing:.2f}"
                    )

    @api.constrains('status', 'property_id')
    def _check_one_accepted_offer(self):
        """Ensure only one offer can be accepted per property"""
        for record in self:
            if record.status == 'accepted':
                other_accepted = self.env['estate.property.offer'].search([
                    ('property_id', '=', record.property_id.id),
                    ('status', '=', 'accepted'),
                    ('id', '!=', record.id)
                ])
                if other_accepted:
                    raise ValidationError("Another offer is already accepted for this property!")

    # Business Logic Methods
    def action_accept(self):
        """Accept the offer"""
        for record in self:
            if record.property_id.state == 'sold':
                raise UserError("Cannot accept offer for sold property!")
            
            if record.property_id.state == 'canceled':
                raise UserError("Cannot accept offer for canceled property!")
            
            if record.status == 'refused':
                raise UserError("Cannot accept a refused offer!")
            
            # Check if offer meets 90% threshold before accepting
            min_price = record.property_id.expected_price * 0.90
            if record.price < min_price:
                raise UserError(
                    f"Cannot accept offer below 90% threshold!\n"
                    f"Offer: {record.price:.2f}\n"
                    f"Minimum required: {min_price:.2f}"
                )
            
            # Refuse all other offers for this property
            other_offers = self.env['estate.property.offer'].search([
                ('property_id', '=', record.property_id.id),
                ('id', '!=', record.id)
            ])
            other_offers.write({'status': 'refused'})
            
            # Accept this offer
            record.status = 'accepted'
            record.property_id.state = 'offer_accepted'
            record.property_id.selling_price = record.price
            record.property_id.buyer_id = record.partner_id
        
        return True

    def action_refuse(self):
        """Refuse the offer"""
        for record in self:
            if record.status == 'accepted':
                raise UserError("Cannot refuse an already accepted offer! Cancel the property sale first.")
            record.status = 'refused'
        return True

    # Scheduled Actions and Notifications
    @api.model
    def _cron_send_expiry_reminders(self):
        """Send reminders for offers expiring soon"""
        from datetime import datetime, timedelta
        
        tomorrow = datetime.now().date() + timedelta(days=1)
        expiring_offers = self.search([
            ('date_deadline', '=', tomorrow),
            ('status', '=', False),  # Pending offers
            ('property_id.state', 'in', ['new', 'offer_received'])
        ])
        
        for offer in expiring_offers:
            if offer.property_id.salesperson_id and offer.property_id.salesperson_id.partner_id:
                offer.property_id.message_post(
                    body=f"Reminder: Offer from {offer.partner_id.name} for ${offer.price:,.2f} expires tomorrow!",
                    subject="Offer Expiring Soon",
                    partner_ids=[offer.property_id.salesperson_id.partner_id.id],
                )
        
        return len(expiring_offers)

    def _send_offer_notification(self):
        """Send notification when offer is created"""
        for record in self:
            if record.property_id.salesperson_id and record.property_id.salesperson_id.partner_id:
                record.property_id.message_post(
                    body=f"New offer received: ${record.price:,.2f} from {record.partner_id.name}",
                    subject="New Property Offer",
                    partner_ids=[record.property_id.salesperson_id.partner_id.id],
                )

    # ORM Overrides
    @api.model
    def create(self, vals):
        """Override create to update property state and validate"""
        # Get the property to check its state
        property_obj = self.env['estate.property'].browse(vals.get('property_id'))
        
        if property_obj.state == 'sold':
            raise UserError("Cannot create offer for a sold property!")
        
        if property_obj.state == 'canceled':
            raise UserError("Cannot create offer for a canceled property!")
        
        offer = super().create(vals)
        
        # Update property state to 'offer_received' if it's 'new'
        if offer.property_id.state == 'new':
            offer.property_id.state = 'offer_received'
        
        return offer

    @api.ondelete(at_uninstall=False)
    def _unlink_if_not_accepted(self):
        """Prevent deletion of accepted offers"""
        for record in self:
            if record.status == 'accepted':
                raise UserError("Cannot delete an accepted offer!")
