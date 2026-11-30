# Redeem Console

Konsol Windows lokal: mengecek jenis kupon perangkat, mengganti SN/model yang disuntikkan, menjalankan worker redeem, dan mengambil link aktivasi Google setelah berhasil.

> **Hanya untuk riset/pembelajaran lokal.** Penyamaran SN dan otomatisasi kupon dapat melanggar ketentuan ASUS/Google serta hukum setempat.
> Gunakan hanya pada **perangkat yang benar-benar kamu miliki** dan dengan mematuhi ketentuan yang berlaku; jangan mempublikasikan atau membagikan SN, CN, akun, link aktivasi, log, maupun kunci.
> Proyek ini tidak berafiliasi dengan ASUS maupun Google.

## Tujuan

Proyek ini dipakai pada **perangkat yang kamu miliki sendiri** untuk mengecek jenis kupon memakai `SN / Model / CN` perangkat itu, dan mengambil link aktivasi lewat alur redeem resmi; **tidak** mengaktifkan langganan secara otomatis.

Jangan dipakai untuk menyamar sebagai perangkat orang lain, menebus kupon secara massal, mengakali ketentuan layanan, atau tujuan ilegal apa pun.

## Komposisi

| File | Fungsi |
|---|---|
| `myasus_dashboard.py` | Konsol lokal (`127.0.0.1:8765`): status, Probe, ganti target, mulai/jeda redeem, log, link terbaru |
| `myasus_daemon.py` | Daemon injeksi: instance tunggal, autostart, memantau/me-restart engine injeksi |
| `auto_inject.py` | Engine injeksi: mencari `UserCenterPluginModel`, menulis `CurrentDeviceSN/Model` |
| `redeem_loop.ps1` | Worker otomasi UI: klik Redeem, isi CN, submit; setelah sukses membaca clipboard, menyimpan link, lalu berhenti |
| `common_validate_probe.py` | Probe opsional: request langsung ke `CommonValidate`, mengembalikan Plus/Pro |
| `watch_all_models.py` | Penjaga multi-instance opsional: menjaga semua instance saat App membuat `UserCenterPluginModel` baru |
| `KV_EXTRACT.md` / `kv_extract.example.json` | Petunjuk konfigurasi Probe opsional dan template tanpa data sensitif; `kv_extract.json` asli tidak masuk repositori |

## Lingkungan

- Windows 10/11, MyASUS 4.0.82.0 (versi lain bisa mengubah layout memori/ID kontrol).
- Python 3.11, Windows PowerShell.
- Harus dijalankan dalam **session login yang sama** dengan MyASUS; bukan Windows Service.
- Konsol hanya bind ke `127.0.0.1`; jangan diekspos ke LAN/internet.

## Instalasi

```powershell
python -m pip install -r requirements.txt

# Opsional: pasang autostart dan jalankan daemon injeksi
python myasus_daemon.py install

# Jalankan konsol
python myasus_dashboard.py --port 8765
```

Buka `http://127.0.0.1:8765`.

### Mulai cepat: sekali jalan tanpa autostart (disarankan)

Kalau kamu tidak ingin ada daemon maupun autostart, jalankan engine langsung dengan durasi terbatas:

```powershell
python -m pip install -r requirements.txt
python auto_inject.py --sn <SN> --model-override <MODEL> --duration 120 --launch
```

`--duration` satuan detik; `0` berarti selamanya. `--launch` menyalakan MyASUS kalau belum berjalan. Setelah selesai, hapus artefak runtime `*.log`, `daemon_config.json`, `activation_link_*.txt`, dan `kv_extract.json` bila tidak dipakai.

## Konfigurasi Probe (opsional)

`common_validate_probe.py` / `member_token_probe.py` membutuhkan `kv_extract.json`. Repositori hanya menyediakan template tanpa data sensitif `kv_extract.example.json` dan petunjuk `KV_EXTRACT.md`; nilai asli **harus diambil dari client MyASUS di mesinmu sendiri** dan jangan pernah di-commit.

Tanpa `kv_extract.json`, `/api/probe` akan gagal, tetapi ganti target, worker UI, dan pengambilan link tetap berfungsi.

## Alur kerja

1. **Probe (opsional)**: isi `SN + Model`, klik "Cek jenis kupon".
   - `Gemini_AI_Pro` → Pro;
   - `Google_AI_Plus` → Plus;
   - `RedeemState=1` bisa ditebus; `2` sudah ditebus/diklaim; `4` abnormal/terganggu (bisa dicoba lagi); nilai lain ditangani sebagai terkunci/abnormal.
2. **Ganti target**: isi `SN + Model + CN`, klik "Ganti target".
3. **Cek halaman kupon**: MyASUS → Member Center → Member exclusive coupons, pastikan kupon target tampil.
4. **Mulai redeem**: atur jeda, jumlah (`0` = tanpa batas), tunda sebelum submit, lalu klik "Mulai redeem".
5. **Tunggu sukses**: worker mendeteksi `Redemption successful` akan berhenti otomatis, lalu:
   - menulis `ACTIVATION_LINK=...` ke `redeem_loop.log`;
   - menyimpan `activation_link_<SN>.txt`;
   - panel "Link aktivasi terbaru" menampilkannya dan bisa disalin.
6. **Jangan mengaktifkan otomatis**: link hanya diambil; login Google, ikat kartu, dan Subscribe tetap dilakukan manual oleh kamu.

## API

| Metode | Path | Fungsi |
|---|---|---|
| GET | `/api/status` | daemon/engine/App/worker/konfigurasi/statistik/link terbaru |
| GET | `/api/logs?name=redeem&tail=100` | log (`redeem` / `daemon` / `dashboard`) |
| POST | `/api/probe` | `{sn, model}` → jenis kupon + `redeem_state` |
| POST | `/api/switch` | `{sn, model, cn}` → ganti target injeksi |
| POST | `/api/redeem/start` | `{interval, attempts, submitDelay}` → mulai worker |
| POST | `/api/redeem/stop` | jedakan worker |
| POST | `/api/daemon/start` / `/api/daemon/stop` | mulai/hentikan daemon |
| POST | `/api/logs/clear` | kosongkan `redeem_loop.log` |

## Yang tidak disertakan

- `kv_extract.json`: KVBox/RSA/ApiSecret dari App ASUS untuk Probe; **tidak ada di repositori ini**. Format ada di `kv_extract.example.json`, petunjuk di `KV_EXTRACT.md`; tanpa itu `/api/probe` gagal, fungsi konsol lainnya tidak terpengaruh.
- `daemon_config.json`, log, `activation_link_*.txt`, `appsettings*`, `member_token*`, tabel perangkat pribadi/SN/CN/link.

## Keterbatasan yang diketahui

- MyASUS bisa membuat `UserCenterPluginModel` baru saat masuk User Center (`CurrentDeviceSN` kosong); kalau engine hanya memantau satu instance, halaman kupon bisa menampilkan "no events". Jalankan `watch_all_models.py` atau restart engine lalu pindai ulang.
- Otomasi UI bergantung pada nama kontrol/AutomationId; bisa rusak setelah MyASUS diperbarui.
- `Member/Token` bisa dilimit per akun/endpoint (429); jangan memaksa tanpa jeda, jedakan dan coba lagi nanti.
- Probe bergantung pada endpoint/kunci internal App ASUS dan bisa mati saat versi berubah.

## Risiko publikasi di GitHub

- GitHub tidak menyaring repositori terlebih dahulu, tetapi komplain ASUS/Google, laporan abuse, DMCA/merek/ToS bisa membuat repositori di-disable; pada kasus serius akun bisa terkena risiko.
- Menulis "pakai perangkat sendiri" di README **tidak mengubah perilaku tool**: kalau benar perangkat sendiri dan SN cocok, injector tidak diperlukan.
- **Jangan commit** `kv_extract.json`, SN/CN asli, akun, link aktivasi, log, atau konfigurasi.
- Sebaiknya coba dulu dengan **repo private**; sebelum publik, buat nama/deskripsi netral, jangan pakai logo/merek ASUS/Google, dan pertahankan `DISCLAIMER.md`.
- Ini bukan nasihat hukum; evaluasi sendiri hukum setempat serta ketentuan ASUS/Google sebelum mempublikasikan.

## Lisensi

Repositori ini tidak menyertakan lisensi. Sebelum dipublikasikan, pilih lisensi yang sesuai (mis. MIT/Apache-2.0) dan pahami bahwa lisensi tidak menimpa ketentuan layanan pihak ketiga maupun batas hukum.

## Tautan

- [LINUX DO](https://linux.do/): komunitas developer terbuka; proyek ini diposting dan didiskusikan di sana.
