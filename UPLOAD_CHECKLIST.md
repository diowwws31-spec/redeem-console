# 上传前检查清单

## 1. 不能提交的文件

- [ ] `kv_extract.json`（ASUS App 密钥）
- [ ] `daemon_config.json`（真实 SN/CN）
- [ ] `*.log` / `*.log.old`
- [ ] `activation_link_*.txt`
- [ ] `redeem_link.private.txt`
- [ ] `appsettings*`
- [ ] `member_token*`
- [ ] 设备表 / `待办.md` / `新建 文本文档.txt`
- [ ] `tools/cecil/`、`tools/dnspy/`、`__pycache__/`、`*.pyc`

`kv_extract.example.json` 和 `KV_EXTRACT.md` 可以提交；提交前确认模板里只有占位符，没有真实 `kvbox_key`、`*_secret`、RSA 公钥。

## 2. 提交前搜索个人信息

在仓库根目录搜索（把示例换成你自己的值）：

```powershell
Get-ChildItem -Recurse -File | Select-String -Pattern `
  '<YOUR_SN>',`
  '<YOUR_CN>','<YOUR_EMAIL>','<YOUR_LINK_DOMAIN>'
```

应无结果。

## 3. 代码检查

```powershell
python -m py_compile myasus_daemon.py auto_inject.py myasus_dashboard.py common_validate_probe.py watch_all_models.py
$src = Get-Content -Raw redeem_loop.ps1
[scriptblock]::Create($src) | Out-Null
```

## 4. GitHub 设置

- [ ] 先建 **private repo** 试运行；
- [ ] 仓库名/描述保持中性，不使用 ASUS/Google logo/商标做名称；
- [ ] 保留 `DISCLAIMER.md`；
- [ ] 选择许可证（MIT/Apache-2.0 等）；
- [ ] 确认 `.gitignore` 生效；
- [ ] 理解 ASUS/Google 投诉或 GitHub abuse 举报可能导致仓库被 disable。
