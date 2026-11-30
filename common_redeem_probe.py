#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Direct CommonRedeem probe (experimental).

This talks to the ASUS redeem endpoint without driving the MyASUS UI:

    MemberToken  -> token header
    CommonRedeem -> encrypted SN/EventKey/CheckNumber request

It is intentionally dry-run by default.  Add --confirm only when you are ready
to actually submit a redemption for the given SN/CN.

Requirements:
  - kv_extract.json with: kvbox_key, membertoken_secret, membertoken_rsa,
    commonredeem_secret, commonredeem_rsa
  - A recent SSO log, or a cached member_token.txt

This file does not contain any ASUS secret.  Keep kv_extract.json local.
"""

import argparse
import base64
import glob
import json
import os
import re
import sys
import time

import requests
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

BASE = os.path.dirname(os.path.abspath(__file__))
KV_JSON = os.path.join(BASE, "kv_extract.json")
TOKEN_FILE = os.path.join(BASE, "member_token.txt")
RESPONSE_FILE = os.path.join(BASE, "common_redeem_response.json")

MEMBER_TOKEN_URL = "https://asc-appservice-01.asus.com:8020/api/Member/Token"
REDEEM_URL = "https://asc-appservice-01.asus.com:8020/api/Redemption/Event/Redeem"


def kv_get(kv_key, app_name, secret_b64):
    """Replicate AsusApi.Utils.KVBox.GetKV / GenerateKeyIV / AesDecryptString."""
    h = sum(ord(c) for c in app_name) % 8
    s = kv_key[h]
    pos = h
    for i in range(14, 0, -1):
        pos += i
        s += kv_key[pos]
    s += kv_key[pos + 1]
    raw = s.encode("utf-8")
    iv = bytearray(16)
    if len(raw) >= 16:
        iv[:] = raw[:16]
    else:
        for i in range(16):
            iv[i] = raw[i % len(raw)]
    key = bytes(iv[(31 - j) % 16] for j in range(32))
    ct = base64.b64decode(secret_b64)
    dec = Cipher(algorithms.AES(key), modes.CBC(bytes(iv))).decryptor()
    pt = dec.update(ct) + dec.finalize()
    pt = pt[:-pt[-1]]
    obj = json.loads(pt.decode("utf-8"))
    return obj["Id"], obj["Key"]


def rsa_from_xml(xml):
    m = re.search(r"<Modulus>([^<]+)</Modulus>", xml)
    e = re.search(r"<Exponent>([^<]+)</Exponent>", xml)
    if not m or not e:
        raise ValueError("invalid RSAKeyValue XML")
    n = int.from_bytes(base64.b64decode(m.group(1)), "big")
    ee = int.from_bytes(base64.b64decode(e.group(1)), "big")
    return rsa.RSAPublicNumbers(ee, n).public_key()


def find_sso_log(explicit=None):
    if explicit:
        return explicit
    root = os.path.join(
        os.environ.get("LOCALAPPDATA", ""),
        "Packages",
        "B9ECED6F.ASUSPCAssistant_qmba6cd70vzyy",
        "LocalState",
        "log",
    )
    files = sorted(glob.glob(os.path.join(root, "SSO_*.log")), key=os.path.getmtime)
    return files[-1] if files else ""


def extract_tickets(path):
    txt = open(path, encoding="utf-8", errors="ignore").read()
    acct = re.findall(r"GetAvailableAccount.*?Ticket = ([A-Za-z0-9+/=]+),Region", txt)
    oauth = re.findall(r"AOCCOauthGetUserDataV1:\d+> ticket = ([A-Za-z0-9+/=]+)", txt)
    return acct, oauth


def get_member_token(cfg, sso_log, proxy, which="account", ticket=None):
    user, pw = kv_get(cfg["kvbox_key"], "MemberToken", cfg["membertoken_secret"])
    acct, oauth = extract_tickets(sso_log)
    tickets = acct if which == "account" else oauth
    if not tickets:
        raise RuntimeError("no ticket found in %s" % sso_log)
    ticket = ticket or tickets[-1]
    aes_key = os.urandom(32)
    nonce = os.urandom(12)
    plain = json.dumps(
        {"ticket": ticket, "project": "MyASUS"}, separators=(",", ":")
    )
    out = AESGCM(aes_key).encrypt(nonce, plain.encode("utf-8"), None)
    ct, tag = out[:-16], out[-16:]
    pub = rsa_from_xml(cfg["membertoken_rsa"])
    data = base64.b64encode(
        pub.encrypt(
            base64.b64encode(aes_key),
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None,
            ),
        )
    ).decode()
    body = {
        "Content": base64.b64encode(ct).decode(),
        "Data": data,
        "Nonce": base64.b64encode(nonce).decode(),
        "Tag": base64.b64encode(tag).decode(),
        "Timestamp": int(time.time()),
    }
    headers = {
        "Authorization": "basic "
        + base64.b64encode((user + ":" + pw).encode("iso-8859-1")).decode(),
        "X-AST-Crypto-Version": "2",
        "Content-Type": "application/json",
    }
    proxies = {"http": proxy, "https": proxy} if proxy else None
    r = requests.post(
        MEMBER_TOKEN_URL, json=body, headers=headers, proxies=proxies, timeout=30
    )
    if r.status_code != 200:
        raise RuntimeError(
            "MemberToken HTTP %s: %s (Retry-After=%s)"
            % (
                r.status_code,
                r.text[:300],
                r.headers.get("Retry-After", "none"),
            )
        )
    try:
        j = r.json()
    except Exception:
        raise RuntimeError("MemberToken non-JSON: %s" % r.text[:300])
    if not all(k in j for k in ("Content", "Nonce", "Tag")):
        raise RuntimeError("MemberToken unexpected body: %s" % r.text[:300])
    c = base64.b64decode(j["Content"])
    n = base64.b64decode(j["Nonce"])
    t = base64.b64decode(j["Tag"])
    dec = AESGCM(aes_key).decrypt(n, c + t, None)
    obj = json.loads(dec.decode("utf-8"))
    token = obj.get("token") or obj.get("Token")
    if not token:
        raise RuntimeError("MemberToken response has no token: keys=%s" % list(obj))
    return token, obj


def build_redeem_body(cfg, sn, model, cn, event_key, email, cusid, lang, tpm, reserved):
    content = {
        "SN": sn,
        "TPM": tpm,
        "EventKey": event_key,
        "Model": model,
        "Project": "MyASUS",
        "Cusid": cusid,
        "Email": email,
        "Lang": lang,
        "Reserved": reserved,
        "CheckNumber": cn,
    }
    plain = json.dumps(content, separators=(",", ":"), ensure_ascii=False)
    aes_key = os.urandom(32)
    nonce = os.urandom(12)
    out = AESGCM(aes_key).encrypt(nonce, plain.encode("utf-8"), None)
    ct, tag = out[:-16], out[-16:]
    pub = rsa_from_xml(cfg["commonredeem_rsa"])
    data = base64.b64encode(
        pub.encrypt(
            base64.b64encode(aes_key),
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None,
            ),
        )
    ).decode()
    body = {
        "Content": base64.b64encode(ct).decode(),
        "Data": data,
        "Nonce": base64.b64encode(nonce).decode(),
        "Tag": base64.b64encode(tag).decode(),
        "Timestamp": int(time.time()),
    }
    return body, aes_key, content


def decrypt_response(resp, aes_key):
    try:
        j = resp.json()
    except Exception:
        return None, resp.text[:2000]
    if not all(k in j for k in ("Content", "Nonce", "Tag")):
        return j, None
    c = base64.b64decode(j["Content"])
    n = base64.b64decode(j["Nonce"])
    t = base64.b64decode(j["Tag"])
    dec = AESGCM(aes_key).decrypt(n, c + t, None)
    return json.loads(dec.decode("utf-8")), None


def find_urls(obj, prefix=""):
    out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            out.extend(find_urls(v, prefix + "/" + str(k)))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            out.extend(find_urls(v, prefix + "[%d]" % i))
    elif isinstance(obj, str) and obj.startswith("http"):
        out.append((prefix, obj))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sn", required=True)
    ap.add_argument("--model", default="")
    ap.add_argument("--cn", required=True, help="CheckNumber / 4-char CN")
    ap.add_argument("--event-key", required=True, help="Gemini_AI_Pro or Google_AI_Plus")
    ap.add_argument("--email", default="")
    ap.add_argument("--cusid", default="")
    ap.add_argument("--lang", default="us")
    ap.add_argument("--tpm", default="")
    ap.add_argument("--reserved", default="")
    ap.add_argument("--sso-log", default="")
    ap.add_argument("--member-token", default="")
    ap.add_argument("--refresh-token", action="store_true")
    ap.add_argument("--token-which", choices=["account", "oauth"], default="account")
    ap.add_argument("--proxy", default="")
    ap.add_argument("--redeem-url", default=REDEEM_URL)
    ap.add_argument("--timeout", type=int, default=30)
    ap.add_argument("--confirm", action="store_true", help="actually submit the redemption")
    ap.add_argument("--save-link", action="store_true")
    args = ap.parse_args()

    if not os.path.exists(KV_JSON):
        print("missing kv_extract.json")
        return 2
    cfg = json.load(open(KV_JSON, encoding="utf-8"))
    for key in ("kvbox_key", "membertoken_secret", "membertoken_rsa", "commonredeem_secret", "commonredeem_rsa"):
        if not cfg.get(key):
            print("kv_extract.json missing", key)
            return 2

    body, aes_key, content = build_redeem_body(
        cfg,
        args.sn.strip(),
        args.model.strip(),
        args.cn.strip(),
        args.event_key.strip(),
        args.email,
        args.cusid,
        args.lang,
        args.tpm,
        args.reserved,
    )
    print(
        "request: sn=%s model=%s cn=%s event=%s email_len=%d cusid_len=%d lang=%s"
        % (
            args.sn,
            args.model,
            args.cn,
            args.event_key,
            len(args.email),
            len(args.cusid),
            args.lang,
        )
    )
    print("body keys:", list(body))
    if not args.confirm:
        print("DRY: not sending. Add --confirm to submit.")
        return 0

    token = args.member_token.strip()
    if token:
        print("token: provided len=%d" % len(token))
    elif os.path.exists(TOKEN_FILE) and not args.refresh_token:
        token = open(TOKEN_FILE, encoding="utf-8").read().strip()
        print("token: cached len=%d" % len(token))
    else:
        sso = find_sso_log(args.sso_log)
        if not sso:
            print("no SSO log found; pass --sso-log")
            return 2
        print("SSO:", sso)
        try:
            token, _ = get_member_token(
                cfg, sso, args.proxy, which=args.token_which
            )
        except Exception as e:
            print("MemberToken failed:", e)
            return 3
        open(TOKEN_FILE, "w", encoding="utf-8").write(token)
        print("token: fresh len=%d (cached to %s)" % (len(token), TOKEN_FILE))

    user, pw = kv_get(cfg["kvbox_key"], "CommonRedeem", cfg["commonredeem_secret"])
    headers = {
        "Authorization": "basic "
        + base64.b64encode((user + ":" + pw).encode("iso-8859-1")).decode(),
        "token": token,
        "X-AST-Crypto-Version": "2",
        "Content-Type": "application/json",
    }
    proxies = {"http": args.proxy, "https": args.proxy} if args.proxy else None
    try:
        r = requests.post(
            args.redeem_url,
            json=body,
            headers=headers,
            proxies=proxies,
            timeout=args.timeout,
        )
    except Exception as e:
        print("request error:", repr(e))
        return 3
    print("HTTP", r.status_code)
    print("response headers:", {k: v for k, v in r.headers.items() if k.lower() in ("content-type", "retry-after")})
    try:
        obj, raw = decrypt_response(r, aes_key)
    except Exception as e:
        print("decrypt failed:", repr(e))
        print("raw:", r.text[:1200])
        return 4
    if obj is None:
        print("raw:", raw)
        return 0
    print("decrypted keys:", list(obj) if isinstance(obj, dict) else type(obj).__name__)
    print("decrypted:", json.dumps(obj, ensure_ascii=False)[:3000])
    open(RESPONSE_FILE, "w", encoding="utf-8").write(
        json.dumps(obj, ensure_ascii=False, indent=2)
    )
    urls = find_urls(obj)
    for path, url in urls:
        print("URL", path, url)
    if args.save_link and urls:
        safe = re.sub(r"[^A-Za-z0-9_-]", "_", args.sn) or "unknown"
        path = os.path.join(BASE, "activation_link_%s.txt" % safe)
        open(path, "w", encoding="utf-8").write(urls[-1][1])
        print("saved:", path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
