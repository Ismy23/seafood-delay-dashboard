# seafood_delay_dashboard (v19.0.2.0.0)

Cara pasang / update:
1. Ganti folder lama `addons/seafood_delay_dashboard` (di sebelah docker-compose.yml) dengan folder ini.
2. `docker compose restart odoo19`
3. Odoo > Apps > hapus filter "Apps" > cari "Seafood" > titik tiga > **Upgrade**.

Pemakaian:
- Project > buka proyek > tab **Event Katering Seafood** > centang *Proyek Event Katering Seafood*.
- Isi tab **Deteksi Keterlambatan (RF)** pada setiap tugas, atur dependensi di tab *Blocked By*,
  lalu klik **Hitung CPM** pada proyek.
- Dashboard: http://localhost:10019/dashboard (perlu login).

Model: data/rf_model.json (diekspor dari simulasi_rf.py, tidak butuh scikit-learn).
Proyek contoh "Event Katering Seafood - Contoh" dibuat otomatis dan boleh dihapus.
