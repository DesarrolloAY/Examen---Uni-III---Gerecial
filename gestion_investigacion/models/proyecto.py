# -*- coding: utf-8 -*-
"""Modelo Proyecto de investigación (Persona 2) + datos del dashboard (Persona 4)."""
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class InvestigacionProyecto(models.Model):
    _name = 'investigacion.proyecto'
    _description = 'Proyecto de investigación - VRIN UAC'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'fecha_inicio desc, id desc'

    # ------------------------------------------------------------------
    # Restricciones SQL (Odoo 20: models.Constraint)
    # ------------------------------------------------------------------
    _codigo_unique = models.Constraint(
        'UNIQUE(codigo)',
        'El código del proyecto debe ser único.',
    )

    # ------------------------------------------------------------------
    # Campos
    # ------------------------------------------------------------------
    name = fields.Char(string='Título del proyecto', required=True, tracking=True)
    codigo = fields.Char(string='Código', required=True, copy=False, tracking=True,
                         help='Código único del proyecto, p. ej. PI-2026-001')
    linea_investigacion = fields.Selection([
        ('salud', 'Salud y bienestar'),
        ('ingenieria', 'Ingeniería y tecnología'),
        ('ambiente', 'Medio ambiente y recursos naturales'),
        ('educacion', 'Educación y sociedad'),
        ('patrimonio', 'Patrimonio y cultura andina'),
        ('economia', 'Economía y gestión'),
    ], string='Línea de investigación', required=True, tracking=True)
    categoria_concurso = fields.Selection([
        ('docentes', 'Proyectos de docentes'),
        ('centros', 'Centros de investigación'),
        ('circulos', 'Círculos de investigación'),
        ('tesis_pre', 'Tesis de pregrado'),
        ('tesis_pos', 'Tesis de posgrado'),
    ], string='Categoría del concurso', required=True, tracking=True)
    fuente_financiamiento = fields.Selection([
        ('vrin', 'Fondos concursables VRIN'),
        ('uac', 'Recursos propios UAC'),
        ('externa', 'Financiamiento externo'),
    ], string='Fuente de financiamiento', required=True, default='vrin')
    sede = fields.Selection([
        ('central', 'Sede central - San Jerónimo'),
        ('sicuani', 'Filial Sicuani'),
        ('quillabamba', 'Filial Quillabamba'),
        ('puerto', 'Filial Puerto Maldonado'),
        ('posgrado', 'Escuela de Posgrado'),
    ], string='Sede', required=True, default='central')

    investigador_principal_id = fields.Many2one(
        'investigacion.investigador', string='Investigador principal',
        required=True, tracking=True, ondelete='restrict')
    # Misma tabla relacional que Persona 1 dejó comentada en investigador.py
    equipo_ids = fields.Many2many(
        'investigacion.investigador',
        relation='investigacion_proyecto_investigador_rel',
        column1='proyecto_id', column2='investigador_id',
        string='Equipo de investigación')

    fecha_inicio = fields.Date(string='Fecha de inicio', required=True, tracking=True)
    fecha_fin = fields.Date(string='Fecha de fin', required=True, tracking=True)
    presupuesto = fields.Monetary(string='Presupuesto aprobado', currency_field='currency_id',
                                  tracking=True)
    gasto = fields.Monetary(string='Gasto ejecutado', currency_field='currency_id', tracking=True)
    currency_id = fields.Many2one(
        'res.currency', string='Moneda',
        default=lambda self: self.env.ref('base.PEN', raise_if_not_found=False)
        or self.env.company.currency_id)

    state = fields.Selection([
        ('propuesta', 'Propuesta'),
        ('evaluacion', 'En evaluación'),
        ('aprobado', 'Aprobado'),
        ('rechazado', 'Rechazado'),
        ('en_ejecucion', 'En ejecución'),
        ('finalizado', 'Finalizado'),
    ], string='Estado', default='propuesta', required=True, tracking=True,
        group_expand='_group_expand_state', copy=False)

    # Relaciones inversas (los modelos hito y publicacion los crea Persona 3)
    hito_ids = fields.One2many('investigacion.hito', 'proyecto_id', string='Hitos')
    publicacion_ids = fields.One2many('investigacion.publicacion', 'proyecto_id',
                                      string='Publicaciones')

    # Calculados
    ejecucion_presupuestal = fields.Float(
        string='Ejecución presupuestal (%)', compute='_compute_ejecucion',
        store=True, aggregator='avg')
    avance = fields.Float(
        string='Avance de hitos (%)', compute='_compute_avance',
        store=True, aggregator='avg')
    tiene_hitos_vencidos = fields.Boolean(
        string='Tiene hitos vencidos', compute='_compute_tiene_hitos_vencidos')
    hito_count = fields.Integer(compute='_compute_counts')
    publicacion_count = fields.Integer(compute='_compute_counts')

    # ------------------------------------------------------------------
    # Cálculos
    # ------------------------------------------------------------------
    @api.model
    def _group_expand_state(self, states, domain):
        """Muestra todas las columnas de estado en el kanban aunque estén vacías."""
        return [key for key, _label in self._fields['state'].selection]

    @api.depends('gasto', 'presupuesto')
    def _compute_ejecucion(self):
        for rec in self:
            rec.ejecucion_presupuestal = (
                rec.gasto / rec.presupuesto * 100.0 if rec.presupuesto else 0.0)

    @api.depends('hito_ids.cumplido')
    def _compute_avance(self):
        for rec in self:
            total = len(rec.hito_ids)
            hechos = len(rec.hito_ids.filtered('cumplido'))
            rec.avance = hechos / total * 100.0 if total else 0.0

    @api.depends('hito_ids.cumplido', 'hito_ids.fecha_planificada')
    def _compute_tiene_hitos_vencidos(self):
        hoy = fields.Date.context_today(self)
        for rec in self:
            rec.tiene_hitos_vencidos = any(
                not h.cumplido and h.fecha_planificada and h.fecha_planificada < hoy
                for h in rec.hito_ids)

    @api.depends('hito_ids', 'publicacion_ids')
    def _compute_counts(self):
        for rec in self:
            rec.hito_count = len(rec.hito_ids)
            rec.publicacion_count = len(rec.publicacion_ids)

    # ------------------------------------------------------------------
    # Validaciones
    # ------------------------------------------------------------------
    @api.constrains('fecha_inicio', 'fecha_fin')
    def _check_fechas(self):
        for rec in self:
            if rec.fecha_inicio and rec.fecha_fin and rec.fecha_fin < rec.fecha_inicio:
                raise ValidationError(_('La fecha de fin no puede ser anterior a la fecha de inicio.'))

    @api.constrains('presupuesto', 'gasto')
    def _check_presupuesto_gasto(self):
        for rec in self:
            if rec.presupuesto < 0 or rec.gasto < 0:
                raise ValidationError(_('El presupuesto y el gasto no pueden ser negativos.'))
            if rec.gasto > rec.presupuesto * 1.10:
                raise ValidationError(_(
                    'El gasto (%(gasto).2f) no puede superar en más de 10%% al presupuesto '
                    'aprobado (%(pres).2f). Máximo permitido: %(max).2f.',
                    gasto=rec.gasto, pres=rec.presupuesto, max=rec.presupuesto * 1.10))

    @api.constrains('investigador_principal_id', 'equipo_ids')
    def _check_equipo(self):
        # El investigador principal no se repite dentro del equipo.
        for rec in self:
            if rec.investigador_principal_id and rec.investigador_principal_id in rec.equipo_ids:
                raise ValidationError(_(
                    'El investigador principal no debe incluirse también en el equipo.'))

    # ------------------------------------------------------------------
    # Botones de flujo
    # ------------------------------------------------------------------
    def action_enviar_evaluacion(self):
        for rec in self:
            if rec.state != 'propuesta':
                raise ValidationError(_('Solo una propuesta puede enviarse a evaluación.'))
            if not rec.hito_ids:
                raise ValidationError(_(
                    'No se puede pasar a evaluación: el proyecto "%s" no tiene ningún hito registrado.',
                    rec.name))
            rec.state = 'evaluacion'

    def action_aprobar(self):
        for rec in self:
            if rec.state != 'evaluacion':
                raise ValidationError(_('Solo un proyecto en evaluación puede aprobarse.'))
            if rec.presupuesto <= 0:
                raise ValidationError(_('Para aprobar, el proyecto debe tener un presupuesto mayor a 0.'))
            rec.state = 'aprobado'

    def action_rechazar(self):
        for rec in self:
            if rec.state != 'evaluacion':
                raise ValidationError(_('Solo un proyecto en evaluación puede rechazarse.'))
            rec.state = 'rechazado'

    def action_iniciar_ejecucion(self):
        for rec in self:
            if rec.state != 'aprobado':
                raise ValidationError(_('Solo un proyecto aprobado puede pasar a ejecución.'))
            rec.state = 'en_ejecucion'

    def action_finalizar(self):
        for rec in self:
            if rec.state != 'en_ejecucion':
                raise ValidationError(_('Solo un proyecto en ejecución puede finalizarse.'))
            pendientes = rec.hito_ids.filtered(lambda h: not h.cumplido)
            if pendientes:
                raise ValidationError(_(
                    'No se puede finalizar: hay %(n)s hito(s) pendiente(s): %(lista)s.',
                    n=len(pendientes), lista=', '.join(pendientes.mapped('name'))))
            rec.state = 'finalizado'

    def action_volver_propuesta(self):
        for rec in self:
            if rec.state not in ('evaluacion', 'rechazado'):
                raise ValidationError(_('Solo se puede volver a propuesta desde evaluación o rechazado.'))
            rec.state = 'propuesta'

    def action_ver_hitos(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Hitos'),
            'res_model': 'investigacion.hito',
            'view_mode': 'list,form',
            'domain': [('proyecto_id', '=', self.id)],
            'context': {'default_proyecto_id': self.id},
        }

    # ------------------------------------------------------------------
    # PERSONA 4: datos del dashboard (ver rama-4-dashboard-demo)
    # ------------------------------------------------------------------
    @api.model
    def get_dashboard_data(self):
        """Devuelve KPIs, series y tablas para el componente OWL del dashboard."""
        hoy = fields.Date.context_today(self)
        Proyecto = self.env['investigacion.proyecto']
        Hito = self.env['investigacion.hito']
        Publicacion = self.env['investigacion.publicacion']
        Investigador = self.env['investigacion.investigador']

        def pct(num, den):
            return round(num / den * 100.0, 1) if den else 0.0

        def color_por_umbral(valor, verde, rojo=None, hay_datos=True):
            """success si valor>=verde; danger si rojo y valor<rojo; si no warning."""
            if not hay_datos:
                return 'info'
            if valor >= verde:
                return 'success'
            if rojo is not None and valor < rojo:
                return 'danger'
            return 'warning'

        proyectos = Proyecto.search([])
        estados_label = dict(self._fields['state'].selection)

        # ---- KPI 1: proyectos en ejecución
        en_ejecucion = proyectos.filtered(lambda p: p.state == 'en_ejecucion')

        # ---- KPI 2: tasa de aprobación
        aprobados = proyectos.filtered(lambda p: p.state in ('aprobado', 'en_ejecucion', 'finalizado'))
        evaluados = proyectos.filtered(
            lambda p: p.state in ('aprobado', 'rechazado', 'en_ejecucion', 'finalizado'))
        tasa_aprob = pct(len(aprobados), len(evaluados))

        # ---- KPI 3 y 4: hitos
        hitos = Hito.search([])
        cumplidos = hitos.filtered('cumplido')
        a_tiempo = cumplidos.filtered(
            lambda h: h.fecha_real and h.fecha_planificada and h.fecha_real <= h.fecha_planificada)
        pct_a_tiempo = pct(len(a_tiempo), len(cumplidos))
        vencidos = hitos.filtered(
            lambda h: not h.cumplido and h.fecha_planificada and h.fecha_planificada < hoy)

        # ---- KPI 5: ejecución presupuestal (proyectos con fondos)
        con_fondos = aprobados
        total_pres = sum(con_fondos.mapped('presupuesto'))
        total_gasto = sum(con_fondos.mapped('gasto'))
        ejec_pres = pct(total_gasto, total_pres)
        avance_prom = round(
            sum(con_fondos.mapped('avance')) / len(con_fondos), 1) if con_fondos else 0.0
        # Alerta: el gasto no debe ir muy por encima del avance (más de 20 puntos)
        if not con_fondos:
            ejec_color = 'info'
        elif ejec_pres > avance_prom + 20:
            ejec_color = 'warning'
        else:
            ejec_color = 'success'

        # ---- KPI 6, 7, 8: publicaciones
        publicadas = Publicacion.search([('estado', '=', 'publicado')])
        publicadas_anio = publicadas.filtered(lambda p: p.fecha and p.fecha.year == hoy.year)
        indexadas = publicadas.filtered('indexada')

        def cuartil(p):
            return (p.cuartil or '').upper()

        q12 = indexadas.filtered(lambda p: cuartil(p) in ('Q1', 'Q2'))
        pct_q12 = pct(len(q12), len(indexadas))
        n_inv = Investigador.search_count([])
        productividad = round(len(publicadas) / n_inv, 2) if n_inv else 0.0

        kpis = [
            {'id': 'en_ejecucion', 'titulo': 'Proyectos en ejecución',
             'valor': len(en_ejecucion), 'sufijo': '', 'meta': 'Informativo',
             'color': 'info', 'detalle': f'{len(proyectos)} proyectos en total'},
            {'id': 'tasa_aprobacion', 'titulo': 'Tasa de aprobación',
             'valor': tasa_aprob, 'sufijo': '%', 'meta': 'Meta ≥ 60 % (rojo < 40 %)',
             'color': color_por_umbral(tasa_aprob, 60, 40, bool(evaluados)),
             'detalle': f'{len(aprobados)} aprobados de {len(evaluados)} evaluados'},
            {'id': 'hitos_a_tiempo', 'titulo': 'Hitos cumplidos a tiempo',
             'valor': pct_a_tiempo, 'sufijo': '%', 'meta': 'Meta ≥ 80 % (rojo < 60 %)',
             'color': color_por_umbral(pct_a_tiempo, 80, 60, bool(cumplidos)),
             'detalle': f'{len(a_tiempo)} de {len(cumplidos)} hitos cumplidos'},
            {'id': 'hitos_vencidos', 'titulo': 'Hitos vencidos',
             'valor': len(vencidos), 'sufijo': '', 'meta': 'Meta: 0',
             'color': 'success' if not vencidos else 'danger',
             'detalle': 'Sin cumplir y con fecha pasada'},
            {'id': 'ejecucion_presupuestal', 'titulo': 'Ejecución presupuestal',
             'valor': ejec_pres, 'sufijo': '%',
             'meta': f'Debe acompañar al avance ({avance_prom} %)',
             'color': ejec_color,
             'detalle': f'S/ {total_gasto:,.0f} de S/ {total_pres:,.0f}'},
            {'id': 'publicaciones_anio', 'titulo': f'Publicaciones {hoy.year}',
             'valor': len(publicadas_anio), 'sufijo': '', 'meta': 'Informativo',
             'color': 'info', 'detalle': f'{len(publicadas)} publicadas en total'},
            {'id': 'q1_q2', 'titulo': 'Artículos en Q1–Q2',
             'valor': pct_q12, 'sufijo': '%', 'meta': 'Meta ≥ 50 %',
             'color': color_por_umbral(pct_q12, 50, None, bool(indexadas)),
             'detalle': f'{len(q12)} de {len(indexadas)} indexados'},
            {'id': 'productividad', 'titulo': 'Productividad',
             'valor': productividad, 'sufijo': '', 'meta': 'Meta ≥ 1 pub./investigador',
             'color': color_por_umbral(productividad, 1, None, bool(n_inv)),
             'detalle': f'{len(publicadas)} publicaciones / {n_inv} investigadores'},
        ]

        # ---- Distribución por estado
        por_estado = [
            {'estado': key, 'label': label,
             'total': len(proyectos.filtered(lambda p, k=key: p.state == k))}
            for key, label in self._fields['state'].selection]

        # ---- Avance vs gasto (proyectos en ejecución)
        avance_vs_gasto = [{
            'id': p.id, 'codigo': p.codigo, 'name': p.name,
            'avance': round(p.avance, 1),
            'gasto': round(p.ejecucion_presupuestal, 1),
        } for p in en_ejecucion]

        # ---- Artículos por cuartil
        por_cuartil = [{'cuartil': q, 'total': len(indexadas.filtered(lambda p, q=q: cuartil(p) == q))}
                       for q in ('Q1', 'Q2', 'Q3', 'Q4')]

        # ---- Tabla de hitos vencidos
        hitos_vencidos = [{
            'id': h.id,
            'proyecto': h.proyecto_id.name,
            'codigo': h.proyecto_id.codigo,
            'hito': h.name,
            'investigador': h.proyecto_id.investigador_principal_id.name or '',
            'fecha_planificada': fields.Date.to_string(h.fecha_planificada),
            'dias_atraso': (hoy - h.fecha_planificada).days,
        } for h in vencidos.sorted(key=lambda h: h.fecha_planificada)]

        # ---- Resúmenes por categoría y por línea
        def resumen(campo):
            filas = []
            etiquetas = dict(self._fields[campo].selection)
            for key, label in etiquetas.items():
                grupo = proyectos.filtered(lambda p, k=key: p[campo] == k)
                if not grupo:
                    continue
                filas.append({
                    'clave': key, 'label': label, 'proyectos': len(grupo),
                    'presupuesto': round(sum(grupo.mapped('presupuesto')), 2),
                    'gasto': round(sum(grupo.mapped('gasto')), 2),
                    'avance': round(sum(grupo.mapped('avance')) / len(grupo), 1),
                    'publicaciones': sum(len(p.publicacion_ids) for p in grupo),
                })
            return filas

        return {
            'fecha': fields.Date.to_string(hoy),
            'kpis': kpis,
            'por_estado': por_estado,
            'avance_vs_gasto': avance_vs_gasto,
            'por_cuartil': por_cuartil,
            'hitos_vencidos': hitos_vencidos,
            'por_categoria': resumen('categoria_concurso'),
            'por_linea': resumen('linea_investigacion'),
        }
