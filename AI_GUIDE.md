# Panduan Operator AI

Kamu sedang mengoperasikan **Redeem Console lokal**: `http://127.0.0.1:8765`.

Tujuan: dengan `SN / Model / CN` tertentu, tentukan Plus atau Pro, jalankan worker redeem ASUS, ambil link aktivasi Google, lalu kembalikan ke pengguna.

**JANGAN PERNAH** membuka, mengklik, mengaktifkan, berlangganan, atau membagikan link itu; hanya ambil dan kembalikan.

## Prasyarat

- MyASUS berjalan dan sudah login.
- Daemon injeksi dan konsol berjalan.
- Kalau mau pakai Probe, `kv_extract.json` harus ada (kunci App ASUS, tidak disertakan di repositori, jangan dipublikasikan); format ada di `kv_extract.example.json`, petunjuk di `KV_EXTRACT.md`.

## Alur standar

### 1) Cek jenis kupon (hanya baca)

```http
POST /api/probe
Content-Type: application/json

{"sn":"<SN>","model":"<MODEL>"}
```

Hasil:

```json
{"ok":true,"event_keys":["Gemini_AI_Pro"],"result":"1","location":"US","redeem_state":1}
```

- `Gemini_AI_Pro` = Pro
- `Google_AI_Plus` = Plus
- `redeem_state`: `1` = bisa ditebus; `2` = sudah ditebus/diklaim; `4` = abnormal/terganggu (bisa dicoba lagi); nilai lain ditangani sebagai terkunci/abnormal.

### 2) Ganti target injeksi

```http
POST /api/switch
Content-Type: application/json

{"sn":"<SN>","model":"<MODEL>","cn":"<CN>"}
```

Tunggu `config` di `/api/status` berubah ke nilai target, dan lihat `GET /api/logs?name=daemon` menampilkan `engine started` baru.

### 3) Cek halaman kupon

Di MyASUS, pastikan Member exclusive coupons menampilkan kupon target.

Kalau muncul "There are no events or coupons available":

- App mungkin membuat `UserCenterPluginModel` baru dengan `CurrentDeviceSN` berupa string kosong;
- jalankan `watch_all_models.py --pid <PID> --sn <SN> --model <MODEL>` atau restart engine lalu pindai ulang;
- pastikan halaman kupon menampilkan kupon target sebelum lanjut.

### 4) Jalankan worker redeem

```http
POST /api/redeem/start
Content-Type: application/json

{"interval":0.3,"attempts":0,"submitDelay":1.0}
```

### 5) Pantau progres

```http
GET /api/status
GET /api/logs?name=redeem&tail=50
```

Tanda sukses (salah satu):

- `redeem_loop.log` berisi `SUCCESS detected`;
- `redeem_loop.log` berisi `ACTIVATION_LINK=https://...`;
- `GET /api/status` mengembalikan `last_link` tidak kosong.

Setelah sukses, kembalikan `ACTIVATION_LINK` **apa adanya** ke pengguna. Jangan dibuka, jangan disalin ke browser, jangan klik Subscribe.

### 6) Penanganan gagal

Kalau berulang kali muncul:

- `Redemption failed`
- `We're experiencing an issue on the backend`
- HTTP 429 / `Rate limit exceeded`

maka:

```http
POST /api/redeem/stop
```

Coba lagi nanti; jangan memaksa tanpa jeda.

## Keamanan

- Konsol hanya bind ke `127.0.0.1` dan tanpa autentikasi; jangan diekspos ke LAN.
- Jangan mencatat/menyebarkan SN, CN, akun ASUS, link aktivasi, `kv_extract.json`, atau log.
- Semua login Google, ikat kartu, dan Subscribe **harus dikonfirmasi sendiri oleh pengguna**.
