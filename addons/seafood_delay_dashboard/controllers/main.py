from odoo import fields, http
from odoo.http import request
from odoo.tools import html2plaintext

from ..models import rf_engine
from ..models.project_task import RISK_LABELS, WARNING_TAG

EQUIPMENT_LABEL = {'1': 'Kurang', '2': 'Terbatas', '3': 'Siap'}
EQUIPMENT_STYLE = {
    '1': 'background-color:#ffe3e3;color:#c92a2a;',
    '2': 'background-color:#fff3bf;color:#8a5a00;',
    '3': 'background-color:#d3f9d8;color:#2b8a3e;',
}


def _rupiah(value):
    return 'Rp' + '{:,.0f}'.format(value or 0).replace(',', '.')


def _hhmm(start_hour, minutes):
    total = int(round(start_hour * 60 + minutes))
    return '%02d:%02d' % ((total // 60) % 24, total % 60)


def _pct(value):
    return ('%.2f' % (value * 100)).replace('.', ',') + '%'


class SeafoodDashboardController(http.Controller):

    @http.route(['/dashboard', '/seafood/dashboard'], type='http', auth='user', website=True)
    def seafood_dashboard(self, project_id=None, **kw):
        env = request.env
        Project = env['project.project'].sudo()
        Task = env['project.task'].sudo()

        projects = Project.search([('is_seafood_event', '=', True)], order='id desc')
        tasks = Task.search([('project_id', 'in', projects.ids), ('parent_id', '=', False)])
        open_tasks = tasks.filtered(lambda t: t.state not in ('1_done', '1_canceled'))
        risky = open_tasks.filtered(lambda t: t.delay_risk_level in ('warning', 'high'))

        # ---- tabel prediksi (F2/F3) ----
        rows = []
        for t in open_tasks.sorted(lambda t: (-t.delay_probability, t.id))[:15]:
            rows.append({
                'id': t.id,
                'name': t.name,
                'project': t.project_id.name,
                'seafood': dict(t._fields['seafood_type'].selection).get(t.seafood_type, '-'),
                'portion_qty': t.portion_qty,
                'thawing': int(round(t.thawing_duration)),
                'equipment': EQUIPMENT_LABEL.get(t.equipment_level, '-'),
                'equipment_style': EQUIPMENT_STYLE.get(t.equipment_level, ''),
                'queue': t.equipment_queue,
                'assignee': ', '.join(t.user_ids.mapped('name')) or 'Belum ditugaskan',
                'risk_level': t.delay_risk_level or 'safe',
                'risk_label': RISK_LABELS.get(t.delay_risk_level, RISK_LABELS['safe']),
                'prob': ('%.1f' % t.delay_probability).replace('.', ','),
                'confidence': ('%.0f' % t.delay_confidence),
                'is_critical': t.is_critical_path,
            })

        # ---- EVA (dihitung dari anggaran, progres, dan biaya aktual tugas) ----
        now = fields.Datetime.now()
        bac = sum(tasks.mapped('planned_cost'))
        pv = sum(t.planned_cost for t in tasks if t.date_deadline and t.date_deadline <= now)
        ev = sum(t.planned_cost * t._seafood_progress() for t in tasks)
        ac = sum(tasks.mapped('actual_cost'))
        spi = ev / pv if pv else None
        cpi = ev / ac if ac else None
        scale = max(bac, pv, ev, ac) or 1.0
        eva = {
            'has_data': bool(bac),
            'bars': [
                {'label': 'BAC (total anggaran)', 'value': _rupiah(bac), 'width': bac / scale * 100, 'cls': 'eva-bac'},
                {'label': 'PV (rencana s.d. hari ini)', 'value': _rupiah(pv), 'width': pv / scale * 100, 'cls': 'eva-pv'},
                {'label': 'EV (nilai hasil)', 'value': _rupiah(ev), 'width': ev / scale * 100, 'cls': 'eva-ev'},
                {'label': 'AC (biaya aktual)', 'value': _rupiah(ac), 'width': ac / scale * 100, 'cls': 'eva-ac'},
            ],
            'sv': _rupiah(ev - pv).replace('Rp-', '−Rp'),
            'cv': _rupiah(ev - ac).replace('Rp-', '−Rp'),
        }

        def index_status(value, good, bad):
            if value is None:
                return {'value': '–', 'note': 'Belum ada data', 'cls': 'text-muted'}
            txt = ('%.2f' % value).replace('.', ',')
            if value >= 1.0:
                return {'value': txt, 'note': good, 'cls': 'text-success'}
            return {'value': txt, 'note': bad, 'cls': 'text-danger' if value < 0.9 else 'text-warning-emphasis'}

        spi_info = index_status(spi, 'Sesuai/lebih cepat dari jadwal', 'Di belakang jadwal')
        cpi_info = index_status(cpi, 'Biaya efisien', 'Melebihi anggaran')

        # ---- CPM (proyek terpilih) ----
        selected = Project.browse(int(project_id)) if project_id and str(project_id).isdigit() else False
        if not selected or not selected.exists() or not selected.is_seafood_event:
            selected = projects[:1]
        cpm_rows, cpm_total = ([], 0)
        if selected:
            cpm_rows, cpm_total = selected._seafood_cpm()
        span = cpm_total or 1
        cpm = [{
            'name': r['name'],
            'start': _hhmm(selected.kitchen_start_hour, r['es']),
            'end': _hhmm(selected.kitchen_start_hour, r['ef']),
            'left': r['es'] / span * 100,
            'width': max(r['duration'] / span * 100, 2),
            'critical': r['critical'],
            'tf': int(round(r['tf'])),
        } for r in cpm_rows]

        # ---- Log peringatan dini dari Chatter (F4) ----
        messages = env['mail.message'].sudo().search([
            ('model', '=', 'project.task'), ('res_id', 'in', tasks.ids),
            ('body', 'ilike', WARNING_TAG),
        ], order='date desc, id desc', limit=6)
        warnings = [{
            'text': html2plaintext(m.body or '').replace(WARNING_TAG, '').strip(),
            'date': fields.Datetime.context_timestamp(m, m.date).strftime('%d/%m %H:%M') if m.date else '',
        } for m in messages]

        met = rf_engine.metrics()
        values = {
            'projects': projects,
            'selected_project': selected,
            'active_projects': len(projects.filtered(lambda p: p.active)),
            'risky_tasks': len(risky),
            'open_tasks': len(open_tasks),
            'ml_accuracy': _pct(met.get('accuracy', 0)),
            'ml_f1': ('%.2f' % met.get('f1_macro', 0)).replace('.', ','),
            'ml_ntest': met.get('n_test', 0),
            'spi': spi_info,
            'cpi': cpi_info,
            'eva': eva,
            'task_rows': rows,
            'cpm_rows': cpm,
            'cpm_total': int(cpm_total),
            'cpm_end': _hhmm(selected.kitchen_start_hour, cpm_total) if selected else '',
            'warnings': warnings,
        }
        return request.render('seafood_delay_dashboard.dashboard_page_template', values)
