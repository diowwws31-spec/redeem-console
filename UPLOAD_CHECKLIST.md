# Daftar pemeriksaan sebelum upload

## 1. File yang tidak boleh di-commit

- [ ] `kv_extract.json` (kunci App ASUS)
- [ ] `daemon_config.json` (SN/CN asli)
- [ ] `*.log` / `*.log.old`
- [ ] `activation_link_*.txt`
- [ ] `redeem_link.private.txt`
- [ ] `appsettings*`
- [ ] `member_token*`
- [ ] Tabel perangkat / `todo.md` / `Dokumen Teks Baru.txt`
- [ ] `tools/cecil/`, `tools/dnspy/`, `__pycache__/`, `*.pyc`

`kv_extract.example.json` dan `KV_EXTRACT.md` boleh di-commit; sebelum commit pastikan template hanya berisi placeholder, bukan `kvbox_key`, `*_secret`, atau kunci RSA asli.

## 2. Cari informasi pribadi sebelum commit

Di folder root repositori, cari (ganti contoh dengan nilai milikmu):

```powershell
Get-ChildItem -Recurse -File | Select-String -Pattern `
  '<YOUR_SN>',`
  '<YOUR_CN>','<YOUR_EMAIL>','<YOUR_LINK_DOMAIN>'
```

Hasilnya harus kosong.

## 3. Pemeriksaan kode

```powershell
python -m py_compile myasus_daemon.py auto_inject.py myasus_dashboard.py common_validate_probe.py watch_all_models.py
$src = Get-Content -Raw redeem_loop.ps1
[scriptblock]::Create($src) | Out-Null
```

## 4. Pengaturan GitHub

- [ ] Buat dulu **repo private** untuk coba;
- [ ] Nama/deskripsi repo tetap netral, jangan pakai logo/merek ASUS/Google sebagai nama;
- [ ] Pertahankan `DISCLAIMER.md`;
- [ ] Pilih lisensi (MIT/Apache-2.0, dll.);
- [ ] Pastikan `.gitignore` berfungsi;
- [ ] Pahami bahwa komplain ASUS/Google atau laporan abuse GitHub bisa membuat repo di-disable.
