{
    'name': 'GestiÃ³n de InvestigaciÃ³n - VRIN UAC',
    'version': '20.0.1.0.0',
    'summary': 'Control de proyectos de investigaciÃ³n, investigadores, hitos y publicaciones del VRIN',
    'description': """
        MÃ³dulo desarrollado para el Vicerrectorado de InvestigaciÃ³n (VRIN)
        de la Universidad Andina del Cusco. Permite centralizar investigadores,
        proyectos financiados, cumplimiento de hitos, publicaciones cientÃ­ficas y KPIs.
    """,
    'author': 'Equipo Proyecto 3 - EPIS UAC- Elvis-Arely-Gandi-Kiara',
    'category': 'Education',
    'depends': ['base', 'mail'],
    'data': [
        'security/ir.access.csv',
        'views/investigador_views.xml',
        'views/menus.xml',
        'views/proyecto_views.xml',
        'views/dashboard_views.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
    'demo': ['data/demo_data.xml'],
    'assets': {
        'web.assets_backend': [
            'gestion_investigacion/static/src/dashboard/dashboard.js',
            'gestion_investigacion/static/src/dashboard/dashboard.xml',
            'gestion_investigacion/static/src/dashboard/dashboard.scss',
        ],
    },
}
