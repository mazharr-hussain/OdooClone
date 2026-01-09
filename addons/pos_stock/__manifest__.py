# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    'name': 'POS - Stock',
    'summary': 'Handle stock logic for POS.',
    'depends': ['point_of_sale', 'stock'],
    'data': [
        'security/pos_stock_security.xml',
        'security/ir.model.access.csv',
        'data/default_barcode_patterns.xml',
        'data/digest_data.xml',
        'data/pos_note_data.xml',
        'data/point_of_sale_tour.xml',
        'data/mail_template_data.xml',
        'data/ir_config_parameter_data.xml',
        'views/pos_order_view.xml',
        'views/product_view.xml',
        'views/pos_config_view.xml',
        'views/pos_session_view.xml',
        'views/res_config_settings_views.xml',
        'views/stock_reference_views.xml',
    ],
    'demo': [
        'data/demo_data.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'pos_stock/static/src/**/*.js',
            'pos_stock/static/src/**/*.xml',
            'pos_stock/static/src/**/*.scss',
        ],
        'web.assets_tests': [
            'pos_stock/static/tests/tours/*.js',
        ],
        'web.assets_unit_tests': [
            'pos_stock/static/tests/*.test.js',
        ],
    },
    'author': 'Odoo S.A.',
    'license': 'LGPL-3',
}
