# Seafood Delay Dashboard

Sistem deteksi keterlambatan proyek persiapan event/catering seafood berbasis **Odoo 19 ERP** dan algoritma **Random Forest Classifier**.

Modul kustom `seafood_delay_dashboard` menambahkan prediksi risiko keterlambatan pada proyek dan task di Odoo Project, lalu menampilkannya dalam dashboard web.

## Fitur

- Prediksi risiko keterlambatan task/proyek menggunakan model Random Forest (`data/rf_model.json`)
- Field tambahan pada form Project dan Task untuk menampilkan hasil prediksi
- Dashboard web untuk memantau status dan risiko keterlambatan proyek
- Data contoh event catering seafood untuk uji coba

## Screenshot

### Halaman Utama
![Home](screenshots/home.png)

### Dashboard Keterlambatan
![Dashboard 1](screenshots/dashboard-1.png)

![Dashboard 2](screenshots/dashboard-2.png)

![Dashboard 3](screenshots/dashboard-3.png)

### Prediksi pada Task Project
![Project Task](screenshots/project-task.png)

## Struktur Repository

```
.
├── addons/
│   └── seafood_delay_dashboard/   # modul kustom Odoo
│       ├── controllers/           # route dashboard web
│       ├── data/                  # model Random Forest & data contoh
│       ├── models/                # project, task, dan engine Random Forest
│       ├── static/src/css/        # style dashboard
│       └── views/                 # tampilan form & template dashboard
├── etc/                           # konfigurasi Odoo (odoo.conf)
├── docker-compose.yml             # konfigurasi container Odoo 19 + PostgreSQL
└── README.md
```

## Cara Menjalankan

**Prasyarat:** Docker Desktop sudah terpasang dan berjalan.

1. Clone repository ini
   ```bash
   git clone https://github.com/Ismy23/seafood-delay-dashboard.git
   cd seafood-delay-dashboard
   ```
2. Jalankan container
   ```bash
   docker compose up -d
   ```
3. Buka Odoo di browser sesuai port pada `docker-compose.yml`, lalu buat database baru.
4. Aktifkan **Developer Mode** (Settings → Activate the developer mode).
5. Buka menu **Apps** → **Update Apps List**.
6. Cari `seafood_delay_dashboard`, lalu klik **Install**.

## Teknologi

- Odoo 19 (Community)
- PostgreSQL
- Python — Random Forest Classifier
- Docker & Docker Compose

## Tim Pengembang — Kelompok 8

| Nama | Peran |
|---|---|
| Febriana | Project Manager |
| Ismy | Developer |

Proyek Akhir mata kuliah Manajemen Proyek.

## Lisensi

Konfigurasi Docker berbasis template odoo-docker-compose (lisensi MIT, lihat `LICENSE`).