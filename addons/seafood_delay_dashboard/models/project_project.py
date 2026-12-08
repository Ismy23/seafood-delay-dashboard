from odoo import api, fields, models


class ProjectProject(models.Model):
    _inherit = 'project.project'

    is_seafood_event = fields.Boolean(
        string='Proyek Event Katering Seafood',
        help='Aktifkan agar tugas proyek ini diprediksi Random Forest dan tampil di /dashboard.')
    kitchen_start_hour = fields.Float(string='Jam Mulai Dapur', default=8.0,
                                      help='Dipakai untuk menampilkan jadwal CPM (format jam:menit).')

    # ------------------------------------------------------------------
    # CPM - forward & backward pass atas dependensi tugas (Finish-to-Start)
    # ------------------------------------------------------------------
    def _seafood_cpm(self):
        """Kembalikan (daftar_aktivitas, durasi_total_menit) untuk satu proyek."""
        self.ensure_one()
        tasks = self.env['project.task'].search([
            ('project_id', '=', self.id), ('state', '!=', '1_canceled'), ('parent_id', '=', False),
        ], order='sequence, id')
        ids = set(tasks.ids)
        dur = {t.id: max(0, t.planned_duration or 0) for t in tasks}
        preds = {t.id: [p.id for p in t.depend_on_ids if p.id in ids] for t in tasks}
        succs = {t.id: [] for t in tasks}
        for tid, plist in preds.items():
            for p in plist:
                succs[p].append(tid)

        # urutan topologis (Kahn); Odoo sudah mencegah dependensi melingkar
        indeg = {tid: len(plist) for tid, plist in preds.items()}
        queue = [t.id for t in tasks if indeg[t.id] == 0]
        order = []
        while queue:
            tid = queue.pop(0)
            order.append(tid)
            for s in succs[tid]:
                indeg[s] -= 1
                if indeg[s] == 0:
                    queue.append(s)

        es, ef = {}, {}
        for tid in order:
            es[tid] = max((ef[p] for p in preds[tid]), default=0)
            ef[tid] = es[tid] + dur[tid]
        total = max(ef.values(), default=0)
        ls, lf = {}, {}
        for tid in reversed(order):
            lf[tid] = min((ls[s] for s in succs[tid]), default=total)
            ls[tid] = lf[tid] - dur[tid]

        by_id = {t.id: t for t in tasks}
        rows = []
        for tid in sorted(order, key=lambda i: (es[i], ef[i])):
            tf = ls[tid] - es[tid]
            rows.append({
                'task': by_id[tid], 'name': by_id[tid].name, 'duration': dur[tid],
                'es': es[tid], 'ef': ef[tid], 'ls': ls[tid], 'lf': lf[tid],
                'tf': tf, 'critical': abs(tf) < 1e-6,
            })
        return rows, total

    def action_compute_cpm(self):
        """Tulis hasil CPM (jalur kritis & slack) ke setiap tugas."""
        for project in self:
            rows, _total = project._seafood_cpm()
            for row in rows:
                vals = {'is_critical_path': row['critical'], 'slack_minutes': int(round(row['tf']))}
                task = row['task']
                if task.is_critical_path != vals['is_critical_path'] or task.slack_minutes != vals['slack_minutes']:
                    task.write(vals)
        return True

    @api.model
    def seafood_cleanup_website_menus(self):
        """Hapus menu website '/dashboard' ganda (satu per website) dan rapikan namanya."""
        Menu = self.env['website.menu'].sudo()
        for website in self.env['website'].sudo().search([]):
            menus = Menu.search([('url', '=', '/dashboard'), ('website_id', '=', website.id)], order='id')
            if len(menus) > 1:
                menus[1:].unlink()
            menus[:1].write({'name': 'Dashboard Keterlambatan'})
        Menu.search([('url', '=', '/dashboard'), ('website_id', '=', False)]).write(
            {'name': 'Dashboard Keterlambatan'})
        return True
