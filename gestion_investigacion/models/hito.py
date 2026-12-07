# -*- coding: utf-8 -*-
"""Hito de un proyecto de investigación (Persona 3)."""
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class InvestigacionHito(models.Model):
    _name = 'investigacion.hito'
    _description = 'Hito de proyecto de investigación'
    _order = 'fecha_planificada asc, id'

    name = fields.Char(string='Hito', required=True)
    proyecto_id = fields.Many2one(
        'investigacion.proyecto', string='Proyecto', required=True,
        ondelete='cascade', index=True)
    fecha_planificada = fields.Date(string='Fecha planificada', required=True)
    fecha_real = fields.Date(string='Fecha real de cumplimiento')
    cumplido = fields.Boolean(string='Cumplido', default=False)
    estado_cumplimiento = fields.Selection([
        ('pendiente', 'Pendiente'),
        ('a_tiempo', 'Cumplido a tiempo'),
        ('tarde', 'Cumplido con retraso'),
        ('vencido', 'Vencido'),
    ], string='Estado de cumplimiento', compute='_compute_estado_cumplimiento')
    vencido = fields.Boolean(string='Vencido', compute='_compute_estado_cumplimiento')
    dias_atraso = fields.Integer(string='Días de atraso', compute='_compute_estado_cumplimiento')
    investigador_id = fields.Many2one(
        related='proyecto_id.investigador_principal_id', string='Investigador principal',
        store=True)

    @api.depends('cumplido', 'fecha_planificada', 'fecha_real')
    def _compute_estado_cumplimiento(self):
        hoy = fields.Date.context_today(self)
        for rec in self:
            estado, vencido, atraso = 'pendiente', False, 0
            if rec.cumplido:
                if rec.fecha_real and rec.fecha_planificada and rec.fecha_real > rec.fecha_planificada:
                    estado = 'tarde'
                    atraso = (rec.fecha_real - rec.fecha_planificada).days
                else:
                    estado = 'a_tiempo'
            elif rec.fecha_planificada and rec.fecha_planificada < hoy:
                estado, vencido = 'vencido', True
                atraso = (hoy - rec.fecha_planificada).days
            rec.estado_cumplimiento = estado
            rec.vencido = vencido
            rec.dias_atraso = atraso

    @api.onchange('cumplido')
    def _onchange_cumplido(self):
        if self.cumplido and not self.fecha_real:
            self.fecha_real = fields.Date.context_today(self)
        elif not self.cumplido:
            self.fecha_real = False

    @api.constrains('cumplido', 'fecha_real')
    def _check_fecha_real(self):
        for rec in self:
            if rec.cumplido and not rec.fecha_real:
                raise ValidationError(_('Un hito cumplido debe tener fecha real de cumplimiento.'))
            if not rec.cumplido and rec.fecha_real:
                raise ValidationError(_('Un hito pendiente no puede tener fecha real de cumplimiento.'))

    def action_cumplido_hoy(self):
        hoy = fields.Date.context_today(self)
        for rec in self:
            if rec.cumplido:
                raise ValidationError(_('El hito "%s" ya está cumplido.', rec.name))
            rec.write({'cumplido': True, 'fecha_real': hoy})
        return True
