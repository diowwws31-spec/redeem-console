# Redeem Console

本地 Windows 控制台：查询设备券类型、切换注入的 SN/机型、执行兑换 worker，并在成功后抓取 Google 激活链接。

> **仅供本地研究/学习。** SN 伪装、优惠券自动化可能违反 ASUS/Google 条款及当地法律。
> 请只在**你本人拥有**的设备上、遵守相关条款的前提下使用；不要公开或分享 SN、CN、账号、激活链接、日志或密钥。
> 本项目与 ASUS/Google 无任何关联。

## 用途

本项目用于在**你本人拥有的设备**上，使用该设备的 `SN / 型号 / CN` 查询券类型，并在官方兑换流程中抓取激活链接；不会自动激活订阅。

请勿用于冒用他人设备、批量刷券、绕过服务条款或任何违法用途。

## 组成

| 文件 | 作用 |
|---|---|
| `myasus_dashboard.py` | 本地控制台（`127.0.0.1:8765`）：状态、Probe、切号、开始/暂停兑换、日志、最近链接 |
| `myasus_daemon.py` | 注入守护器：单实例、开机自启、监控/重启注入引擎 |
| `auto_inject.py` | 注入引擎：定位 `UserCenterPluginModel`，写入 `CurrentDeviceSN/Model` |
| `redeem_loop.ps1` | UI 自动化 worker：点 Redeem、填 CN、提交；成功后抓剪贴板、保存链接、停止 |
| `common_validate_probe.py` | 可选 Probe：直接请求 `CommonValidate`，返回 Plus/Pro |
| `watch_all_models.py` | 可选多实例看守器：App 新建 `UserCenterPluginModel` 时保持所有实例 |
| `KV_EXTRACT.md` / `kv_extract.example.json` | 可选 Probe 配置说明与脱敏模板；真实 `kv_extract.json` 不入库 |

## 环境

- Windows 10/11，MyASUS 4.0.82.0（其他版本的内存布局/控件 ID 可能变化）。
- Python 3.11、Windows PowerShell。
- 必须与 MyASUS 同一登录会话运行；不是 Windows 服务。
- 控制台只绑定 `127.0.0.1`，不要暴露到局域网/公网。

## 安装

```powershell
python -m pip install -r requirements.txt

# 可选：安装开机自启并启动注入守护器
python myasus_daemon.py install

# 启动控制台
python myasus_dashboard.py --port 8765
```

打开 `http://127.0.0.1:8765`。

## Probe 配置（可选）

`common_validate_probe.py` / `member_token_probe.py` 需要 `kv_extract.json`。仓库只提供脱敏模板 `kv_extract.example.json` 和说明 `KV_EXTRACT.md`；真实值必须从你自己本机的 MyASUS 客户端提取，不能提交。

没有 `kv_extract.json` 时，`/api/probe` 会失败，但切号、UI worker、链接抓取不受影响。

## 工作流

1. **Probe（可选）**：输入 `SN + 型号`，点“查询券类型”。
   - `Gemini_AI_Pro` → Pro；
   - `Google_AI_Plus` → Plus；
   - `RedeemState=1` 可兑换；`2` 已兑换/已领取；`4` 异常/中断（可重试）；其他值按锁定/异常处理。
2. **切换目标**：输入 `SN + 型号 + CN`，点“切换目标”。
3. **确认券页**：MyASUS 会员中心 → Member exclusive coupons，确认显示目标券。
4. **开始兑换**：设置间隔、次数（0=无限）、提交前停留，点“开始兑换”。
5. **等待成功**：worker 检测到 `Redemption successful` 会自动停止，并：
   - 在 `redeem_loop.log` 写 `ACTIVATION_LINK=...`；
   - 保存 `activation_link_<SN>.txt`；
   - 页面“最近激活链接”显示并可复制。
6. **不要自动激活**：链接只做捕获；Google 登录、绑卡、Subscribe 由用户手动完成。

## API

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/status` | 守护器/引擎/App/worker/配置/统计/最近链接 |
| GET | `/api/logs?name=redeem&tail=100` | 日志（`redeem` / `daemon` / `dashboard`） |
| POST | `/api/probe` | `{sn, model}` → 券类型 + `redeem_state` |
| POST | `/api/switch` | `{sn, model, cn}` → 切注入目标 |
| POST | `/api/redeem/start` | `{interval, attempts, submitDelay}` → 启动 worker |
| POST | `/api/redeem/stop` | 暂停 worker |
| POST | `/api/daemon/start` / `/api/daemon/stop` | 启停守护器 |
| POST | `/api/logs/clear` | 清空 `redeem_loop.log` |

## 不包含的内容

- `kv_extract.json`：ASUS App 的 KVBox/RSA/ApiSecret，用于 Probe；**不包含在本仓库**。格式见 `kv_extract.example.json`，说明见 `KV_EXTRACT.md`；没有它时 `/api/probe` 会失败，控制台其余功能不受影响。
- `daemon_config.json`、日志、`activation_link_*.txt`、`appsettings*`、`member_token*`、个人设备表/SN/CN/链接。

## 已知限制

- MyASUS 可能在进入 User Center 时新建 `UserCenterPluginModel`（`CurrentDeviceSN` 为空）；注入引擎只盯一个实例时券页可能显示 “no events”。可运行 `watch_all_models.py` 或重启引擎后重新扫描。
- UI 自动化依赖控件名称/AutomationId；MyASUS 更新后可能失效。
- `Member/Token` 可能按账号/接口限流（429）；不要无间隔硬刷，必要时暂停后重试。
- Probe 依赖 ASUS App 内部接口/密钥，可能随版本失效。

## 实验：直连 CommonRedeem（分支 `feat/direct-common-redeem`）

`common_redeem_probe.py` 直接请求 ASUS `/api/Redemption/Event/Redeem`，不驱动 MyASUS UI。默认 dry-run，只有加 `--confirm` 才会提交；需要 `kv_extract.json` 里的 `commonredeem_rsa`。

实测注意：它仍然要过 `MemberToken`，账号级 429 时同样会失败；这不是 UI 层能绕过的。

## GitHub 发布风险

- GitHub 不会预先审核仓库，但 ASUS/Google 的投诉、abuse 举报、DMCA/商标/ToS 问题可能导致仓库被 disable，严重时账号有风险。
- 只在 README 写“用自己设备”**不能改变工具行为**：如果真是自己的设备且 SN 对得上，就不需要注入器。
- **不要提交** `kv_extract.json`、真实 SN/CN、账号、激活链接、日志、配置。
- 建议先用 **private repo** 试水；public 前把仓库名/描述做得中性，不要使用 ASUS/Google 商标或 logo，并保留 `DISCLAIMER.md`。
- 这不是法律建议；发布前请自行评估当地法律与 ASUS/Google 条款。

## 许可

本仓库未附带许可证。发布前请选择适合的许可证（如 MIT/Apache-2.0），并理解许可证不能覆盖第三方服务条款或法律限制。

## 友链

- [LINUX DO](https://linux.do/)：开放的开发者社区，本项目在此发布与交流。
