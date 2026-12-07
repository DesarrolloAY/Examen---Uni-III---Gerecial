import re
from odoo import api, fields, models
from odoo.exceptions import ValidationError


class Investigador(models.Model):
    _name = 'investigacion.investigador'
    _description = 'Investigador del VRIN - UAC'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'name asc'

    name = fields.Char(
        string='Nombre completo',
        required=True,
        tracking=True,
    )
    dni = fields.Char(
        string='DNI',
        size=8,
        required=True,
        tracking=True,
        help='Documento Nacional de Identidad de 8 dígitos numéricos (único).',
    )
    grado_academico = fields.Selection(
        selection=[
            ('estudiante', 'Estudiante'),
            ('bachiller', 'Bachiller'),
            ('titulado', 'Título Profesional'),
            ('magister', 'Magíster'),
            ('doctor', 'Doctor'),
        ],
        string='Grado académico',
        required=True,
        default='magister',
        tracking=True,
    )
    facultad = fields.Selection(
        selection=[
            ('fia', 'Facultad de Ingeniería y Arquitectura'),
            ('fcs', 'Facultad de Ciencias de la Salud'),
            ('fceac', 'Facultad de Ciencias Económicas, Administrativas y Contables'),
            ('fdcp', 'Facultad de Derecho y Ciencia Política'),
            ('fch', 'Facultad de Ciencias y Humanidades'),
            ('posgrado', 'Escuela de Posgrado'),
        ],
        string='Facultad / Unidad',
        required=True,
        tracking=True,
    )
    registro_renacyt = fields.Char(
        string='Código RENACYT',
        tracking=True,
        help='Código de registro en RENACYT (ejemplo: P0012345).',
    )
    es_renacyt = fields.Boolean(
        string='Investigador RENACYT',
        compute='_compute_es_renacyt',
        store=True,
    )
    correo = fields.Char(
        string='Correo institucional',
    )
    active = fields.Boolean(
        string='Activo',
        default=True,
    )

    # Relaciones inversas preparadas para activar al fusionar Persona 2 y Persona 3:
    # proyecto_principal_ids = fields.One2many(
    #     'investigacion.proyecto',
    #     'investigador_principal_id',
    #     string='Proyectos como investigador principal',
    # )
    # proyecto_equipo_ids = fields.Many2many(
    #     'investigacion.proyecto',
    #     'investigacion_proyecto_investigador_rel',
    #     'investigador_id',
    #     'proyecto_id',
    #     string='Proyectos en equipo',
    # )
    # publicacion_ids = fields.Many2many(
    #     'investigacion.publicacion',
    #     'investigacion_publicacion_autor_rel',
    #     'investigador_id',
    #     'publicacion_id',
    #     string='Publicaciones',
    # )

    _dni_unique = models.Constraint(
        'UNIQUE(dni)',
        'Ya existe un investigador registrado con ese número de DNI.',
    )

    @api.depends('registro_renacyt')
    def _compute_es_renacyt(self):
        for record in self:
            record.es_renacyt = bool(record.registro_renacyt and record.registro_renacyt.strip())

    @api.constrains('dni')
    def _check_dni_formato(self):
        for record in self:
            if not record.dni or not re.fullmatch(r'\d{8}', record.dni):
                raise ValidationError(
                    'El DNI del investigador debe contener exactamente 8 dígitos numéricos.'
                )