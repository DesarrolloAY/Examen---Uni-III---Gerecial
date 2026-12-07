# -*- coding: utf-8 -*-
"""Publicación científica derivada de un proyecto (Persona 3)."""
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class InvestigacionPublicacion(models.Model):
    _name = 'investigacion.publicacion'
    _description = 'Publicación científica'
    _inherit = ['mail.thread']
    _order = 'fecha desc, id desc'

    name = fields.Char(string='Título', required=True, tracking=True)
    proyecto_id = fields.Many2one(
        'investigacion.proyecto', string='Proyecto', required=True,
        ondelete='cascade', index=True)
    # Misma tabla relacional que Persona 1 dejó comentada en investigador.py
    autor_ids = fields.Many2many(
        'investigacion.investigador',
        relation='investigacion_publicacion_autor_rel',
        column1='publicacion_id', column2='investigador_id',
        string='Autores')
    tipo = fields.Selection([
        ('articulo', 'Artículo'),
        ('tesis', 'Tesis'),
        ('libro', 'Libro / capítulo'),
        ('ponencia', 'Ponencia'),
    ], string='Tipo', default='articulo', required=True)
    revista = fields.Char(string='Revista / medio')
    estado = fields.Selection([
        ('borrador', 'Borrador'),
        ('enviado', 'Enviado'),
        ('aceptado', 'Aceptado'),
        ('publicado', 'Publicado'),
    ], string='Estado', default='borrador', required=True, tracking=True)
    fecha = fields.Date(string='Fecha de publicación')
    anio = fields.Char(string='Año', compute='_compute_anio', store=True)
    doi = fields.Char(string='DOI', help='Debe empezar con "10."')
    indexada = fields.Boolean(string='Revista indexada')
    cuartil = fields.Selection([
        ('q1', 'Q1'), ('q2', 'Q2'), ('q3', 'Q3'), ('q4', 'Q4'),
    ], string='Cuartil')

    @api.depends('fecha')
    def _compute_anio(self):
        for rec in self:
            rec.anio = str(rec.fecha.year) if rec.fecha else 'Sin fecha'

    @api.onchange('indexada', 'tipo')
    def _onchange_indexada(self):
        if not self.indexada or self.tipo != 'articulo':
            self.cuartil = False
        if self.tipo != 'articulo':
            self.indexada = False

    @api.constrains('doi')
    def _check_doi(self):
        for rec in self:
            if rec.doi and not rec.doi.strip().startswith('10.'):
                raise ValidationError(_('El DOI debe empezar con "10." (ejemplo: 10.1016/j.xxx.2026.001).'))

    @api.constrains('tipo', 'indexada', 'cuartil')
    def _check_cuartil(self):
        for rec in self:
            if rec.indexada and rec.tipo != 'articulo':
                raise ValidationError(_('Solo los artículos pueden estar en una revista indexada.'))
            if rec.cuartil and not (rec.tipo == 'articulo' and rec.indexada):
                raise ValidationError(_(
                    'Solo los artículos en revistas indexadas llevan cuartil (Q1–Q4).'))

    @api.constrains('estado', 'fecha')
    def _check_fecha_publicado(self):
        for rec in self:
            if rec.estado == 'publicado' and not rec.fecha:
                raise ValidationError(_('Una publicación en estado Publicado debe tener fecha.'))
