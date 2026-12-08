import logging

from odoo import SUPERUSER_ID, api, fields, models

from . import rf_engine

_logger = logging.getLogger(__name__)

RISK_LABELS = {
    'safe': 'AMAN (Tepat Waktu)',
    'warning': 'BERISIKO',
    'high': 'TERLAMBAT',
}
WARNING_TAG = '[PERINGATAN DINI]'


class ProjectTask(models.Model):
    _inherit = 'project.task'

    # ------------------------------------------------------------------
    # F1 - Parameter tugas dapur (sama dengan variabel dataset penelitian)
    # ------------------------------------------------------------------
    seafood_type = fields.Selection([
        ('udang', 'Udang'),
        ('cumi', 'Cumi'),
        ('ikan', 'Ikan'),
        ('kerang', 'Kerang'),
        ('kepiting', 'Kepiting'),
    ], string='Jenis Bahan', default='udang')
    portion_qty = fields.Integer(string='Kuantitas Porsi', default=100)
    thawing_duration = fields.Float(string='Estimasi Thawing (menit)', default=30.0)
    equipment_level = fields.Selection([
        ('1', 'Kurang'),
        ('2', 'Terbatas'),
        ('3', 'Siap'),
    ], string='Ketersediaan Alat', default='3')
    equipment_queue = fields.Integer(string='Antrean Alat (tugas)', default=0,
                                     help='Jumlah tugas lain yang menunggu alat yang sama.')
    staff_experience_years = fields.Float(string='Pengalaman Staf (tahun)', default=2.0)
    is_critical_path = fields.Boolean(string='Jalur Kritis (CPM)', default=False)
    slack_minutes = fields.Integer(string='Slack / Float (menit)', default=0)
    planned_duration = fields.Integer(string='Durasi Rencana (menit)', default=60)

    # Data EVA per tugas
    planned_cost = fields.Float(string='Anggaran / PV (Rp)')
    actual_cost = fields.Float(string='Biaya Aktual / AC (Rp)')
    completion_pct = fields.Integer(string='Progres (%)', default=0,
                                    help='Otomatis dianggap 100% bila tugas berstatus Done.')

    # ------------------------------------------------------------------
    # F2 - Hasil inferensi Random Forest
    # ------------------------------------------------------------------
    delay_risk_level = fields.Selection([
        ('safe', 'AMAN (Tepat Waktu)'),
        ('warning', 'BERISIKO'),
        ('high', 'TERLAMBAT'),
    ], string='Prediksi Risiko (RF)', compute='_compute_delay_risk', store=True)
    delay_probability = fields.Float(
        string='Probabilitas Tidak Tepat Waktu (%)', compute='_compute_delay_risk', store=True,
        help='P(Berisiko) + P(Terlambat) dari model Random Forest.')
    delay_confidence = fields.Float(
        string='Keyakinan Model (%)', compute='_compute_delay_risk', store=True,
        help='Probabilitas kelas yang diprediksi (kelas dengan probabilitas tertinggi).')
    seafood_project = fields.Boolean(related='project_id.is_seafood_event', string='Tugas Event Seafood')

    def _seafood_features(self):
        self.ensure_one()
        feats = {
            'porsi': self.portion_qty or 0,
            'estimasi_thawing_menit': self.thawing_duration or 0.0,
            'ketersediaan_alat': int(self.equipment_level or 3),
            'antrean_alat': self.equipment_queue or 0,
            'pengalaman_staf_tahun': self.staff_experience_years or 0.0,
            'jalur_kritis': 1 if self.is_critical_path else 0,
            'slack_menit': 0 if self.is_critical_path else (self.slack_minutes or 0),
            'durasi_rencana_menit': self.planned_duration or 0,
        }
        for kind in ('cumi', 'ikan', 'kepiting', 'kerang', 'udang'):
            feats['bahan_%s' % kind] = 1 if self.seafood_type == kind else 0
        return feats

    @api.depends('seafood_type', 'portion_qty', 'thawing_duration', 'equipment_level',
                 'equipment_queue', 'staff_experience_years', 'is_critical_path',
                 'slack_minutes', 'planned_duration', 'project_id.is_seafood_event')
    def _compute_delay_risk(self):
        for task in self:
            if not task.project_id.is_seafood_event:
                task.delay_risk_level = False
                task.delay_probability = 0.0
                task.delay_confidence = 0.0
                continue
            proba = rf_engine.predict_proba(task._seafood_features())
            task.delay_risk_level = max(proba, key=proba.get)
            task.delay_probability = round((proba['warning'] + proba['high']) * 100.0, 1)
            task.delay_confidence = round(max(proba.values()) * 100.0, 1)

    # ------------------------------------------------------------------
    # EVA helper
    # ------------------------------------------------------------------
    def _seafood_progress(self):
        self.ensure_one()
        if self.state == '1_done':
            return 1.0
        return max(0, min(100, self.completion_pct or 0)) / 100.0

    # ------------------------------------------------------------------
    # F4 - Peringatan Chatter + Next Activity saat risiko naik
    # ------------------------------------------------------------------
    def _seafood_risk_reasons(self):
        self.ensure_one()
        reasons = []
        if self.equipment_level == '1':
            reasons.append('alat kurang')
        elif self.equipment_level == '2':
            reasons.append('alat terbatas')
        if self.equipment_queue >= 2:
            reasons.append('antrean alat %d tugas' % self.equipment_queue)
        if self.is_critical_path:
            reasons.append('berada di jalur kritis (tanpa slack)')
        elif self.slack_minutes < 10:
            reasons.append('slack hanya %d menit' % self.slack_minutes)
        if self.staff_experience_years < 1.5:
            reasons.append('staf kurang berpengalaman')
        if self.portion_qty >= 250:
            reasons.append('porsi besar (%d)' % self.portion_qty)
        return reasons

    def _seafood_notify(self, previous_levels):
        if self.env.context.get('seafood_no_notify'):
            return
        todo = self.env.ref('mail.mail_activity_data_todo', raise_if_not_found=False)
        for task in self:
            level = task.delay_risk_level
            if level not in ('warning', 'high') or previous_levels.get(task.id) == level:
                continue
            if task.state in ('1_done', '1_canceled'):
                continue
            reasons = task._seafood_risk_reasons()
            prob = ('%.1f' % task.delay_probability).replace('.', ',')
            body = '%s Tugas "%s" diprediksi %s oleh Random Forest (probabilitas tidak tepat waktu %s%%).' % (
                WARNING_TAG, task.name, RISK_LABELS[level], prob)
            if reasons:
                body += ' Faktor yang perlu dicek: %s.' % ', '.join(reasons)
            task.message_post(body=body, subtype_xmlid='mail.mt_note')
            if todo:
                user = task.user_ids[:1]
                if not user:
                    user = self.env.user
                    if self.env.uid == SUPERUSER_ID:
                        user = self.env.ref('base.user_admin', raise_if_not_found=False) or user
                task.activity_schedule(
                    activity_type_id=todo.id,
                    summary='Tindak lanjut risiko keterlambatan (%s)' % RISK_LABELS[level],
                    note='Periksa alokasi staf, antrean alat, dan urutan thawing untuk tugas ini.',
                    user_id=user.id,
                    date_deadline=fields.Date.context_today(task),
                )

    @api.model_create_multi
    def create(self, vals_list):
        tasks = super().create(vals_list)
        tasks._seafood_notify({})
        return tasks

    def write(self, vals):
        previous = {task.id: task.delay_risk_level for task in self}
        res = super().write(vals)
        self._seafood_notify(previous)
        return res

    @api.model
    def seafood_recompute_all_risk(self):
        """Hitung ulang prediksi semua tugas (dipanggil saat install/upgrade modul)."""
        tasks = self.sudo().with_context(active_test=False).search([])
        names = ['delay_risk_level', 'delay_probability', 'delay_confidence']
        for name in names:
            self.env.add_to_compute(self._fields[name], tasks)
        tasks._recompute_recordset(names)
        return True
