{
    'name': 'Seafood Catering Delay Detection Dashboard',
    'version': '19.0.2.0.0',
    'category': 'Project',
    'summary': 'Deteksi dini keterlambatan persiapan event katering seafood '
               'berbasis Random Forest, CPM, dan EVA',
    'description': """
Modul Kelompok 8 - Sistem Deteksi Keterlambatan Proyek Persiapan Event Katering Seafood.

F1  Field parameter tugas dapur pada project.task
F2  Inferensi Random Forest (model terlatih diekspor ke JSON, tanpa scikit-learn)
F3  Status risiko berwarna pada Kanban dan List
F4  Peringatan otomatis pada Chatter + Next Activity
F5  Portal web /dashboard (KPI, tabel prediksi, EVA, CPM, log peringatan)
""",
    'author': 'Kelompok 8 - Teknik Informatika UIN Maulana Malik Ibrahim Malang',
    'depends': ['project', 'website', 'mail'],
    'data': [
        'views/project_task_views.xml',
        'views/project_project_views.xml',
        'views/dashboard_template.xml',
        'views/homepage_link.xml',
        'data/sample_event_data.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'seafood_delay_dashboard/static/src/css/dashboard.css',
        ],
    },
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
