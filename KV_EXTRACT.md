# Apa itu `kv_extract.json`

`kv_extract.json` adalah **file konfigurasi lokal untuk Probe opsional**, berisi konstanta protokol dari client ASUS MyASUS; **tidak** berisi akun, SN, CN, email, maupun link aktivasi.

Tanpa file ini:

- `/api/probe`, `common_validate_probe.py`, dan `member_token_probe.py` tidak bisa request langsung ke endpoint ASUS;
- ganti target di konsol, worker UI, dan pengambilan link tetap berfungsi.

## Format

Lihat `kv_extract.example.json`. Enam field semuanya berupa string:

| Field | Fungsi | Perkiraan panjang/format |
|---|---|---|
| `kvbox_key` | Kunci utama KVBox untuk menurunkan AES key/IV dan mendekripsi tiga `*_secret` di bawah | 128 karakter |
| `membertoken_secret` | Blob kredensial terenkripsi untuk `/Member/Token` | Base64, ~108 karakter |
| `commonvalidate_secret` | Blob kredensial terenkripsi untuk `/Redeem/CommonValidate` | Base64, ~88 karakter |
| `commonredeem_secret` | Blob kredensial terenkripsi untuk `/Redeem/CommonRedeem` (disiapkan, belum dipakai Probe saat ini) | Base64, ~88 karakter |
| `membertoken_rsa` | Kunci publik RSA untuk `/Member/Token`, XML `<RSAKeyValue>` | ~415 karakter |
| `commonvalidate_rsa` | Kunci publik RSA untuk `/Redeem/CommonValidate`, XML `<RSAKeyValue>` | ~415 karakter |

Pada branch `feat/direct-common-redeem` ada field ketujuh, `commonredeem_rsa`, untuk endpoint `/Redeem/CommonRedeem`.

## Cara kode memakainya

`common_validate_probe.py`:

1. `kv_get(kvbox_key, "CommonValidate", commonvalidate_secret)` → `Id/Key`
2. Enkripsi `{SN, Model, Project}` dengan AES-GCM dan kunci acak
3. Enkripsi kunci AES dengan RSA-OAEP memakai `commonvalidate_rsa`
4. Kirim request, dekripsi respons, dapat `Events` / `Result` / `Location`

`member_token_probe.py` serupa, lewat `/Member/Token`, dan mengambil ticket dari log SSO.

## Cara mengisi

Tiap pengguna **harus mengambil keenam nilai itu dari client MyASUS di mesin sendiri**; nilai bisa berubah antarversi, jangan menyalin punya orang lain.

Setelah diisi, letakkan di folder yang sama dengan script: `kv_extract.json`.

`.gitignore` sudah mengabaikannya; jangan di-commit.

Verifikasi:

```powershell
python common_validate_probe.py --sn <SN> --model <MODEL>
```

## Catatan untuk AI

Ini objek JSON berisi 6 field; valuenya berupa string/XML opaque, **jangan mengarangnya**.

Kalau bisa diekstrak dari client lokal, isi; kalau tidak, lewati Probe dan langsung pakai worker UI.

Jangan upload nilai asli.
