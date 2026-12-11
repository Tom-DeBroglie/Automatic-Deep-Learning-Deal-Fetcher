"""Deliver a UTF-8 briefing as an SMTP attachment, or a download link via PushPlus mail."""
import os, sys, json, ssl, smtplib, re
from pathlib import Path
from email.message import EmailMessage
from urllib.request import Request, urlopen

p = Path(sys.argv[1]).resolve()
root = Path(__file__).resolve().parent
if p.parent != root / "reports" or not re.fullmatch(r"\d{4}-\d{2}-\d{2}\.txt", p.name):
    raise SystemExit("Invalid report path")
data = p.read_bytes()
if not data.decode("utf-8").strip():
    raise SystemExit("Empty report")
title = "知乎热点晨报 " + p.stem
keys = ("SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD", "REPORT_EMAIL")
if all(os.environ.get(k) for k in keys):
    msg = EmailMessage()
    msg["Subject"] = title
    msg["From"] = os.environ["SMTP_USER"]
    msg["To"] = os.environ["REPORT_EMAIL"]
    msg.set_content("晨报见附件。")
    msg.add_attachment(data, maintype="text", subtype="plain", filename=p.name)
    try:
        with smtplib.SMTP_SSL(os.environ["SMTP_HOST"], int(os.environ.get("SMTP_PORT") or 465), context=ssl.create_default_context(), timeout=45) as client:
            client.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
            client.send_message(msg)
    except Exception:
        raise SystemExit("SMTP send failed; check configuration and delivery before retrying.")
    print("SMTP accepted attachment.")
else:
    token = os.environ.get("PUSHPLUS_TOKEN")
    if not token:
        raise SystemExit("Missing PushPlus token")
    url = "https://raw.githubusercontent.com/Tom-DeBroglie/Automatic-Deep-Learning-Deal-Fetcher/main/zhihu_brief/reports/" + p.name
    payload = {"token":token,"title":title,"content":'<a href="'+url+'">下载晨报 TXT 文件</a>',"template":"html","channel":"mail"}
    try:
        with urlopen(Request("https://www.pushplus.plus/send",data=json.dumps(payload).encode(),headers={"Content-Type":"application/json"}),timeout=45) as response:
            result=json.load(response)
    except Exception:
        raise SystemExit("PushPlus mail request failed; delivery not confirmed.")
    if str(result.get("code")) != "200":
        raise SystemExit("PushPlus mail rejected request; check bound email address.")
    print("PushPlus accepted mail with TXT link; actual delivery unconfirmed.")
