# -*- coding: utf-8 -*-
"""
ZİRVE FİNANSMAN MOBİL RAPORLAMA SUNUCUSU (PWA, TABLO KATALOĞU & AI RAPOR TASARLAYICI)
=====================================================================================
"""

import os
import socket
from flask import Flask, jsonify, request, render_template

from zirve_sql_connector import (
    load_config,
    save_config,
    test_sql_connection,
    discover_sql_tables,
    design_ai_report,
    fetch_zirve_data,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "templates"),
)


def get_local_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/dashboard", methods=["GET"])
def api_dashboard():
    return jsonify(fetch_zirve_data())


@app.route("/api/catalog", methods=["GET"])
def api_catalog():
    return jsonify(discover_sql_tables())


@app.route("/api/ai-report", methods=["POST"])
def api_ai_report():
    payload = request.get_json(silent=True) or {}
    prompt = payload.get("prompt", "")
    report = design_ai_report(prompt)
    return jsonify(report)


@app.route("/api/config", methods=["GET", "POST"])
def api_config():
    if request.method == "GET":
        cfg = load_config()
        cfg_safe = dict(cfg)
        cfg_safe["password"] = ""
        return jsonify(cfg_safe)

    payload = request.get_json(silent=True) or {}
    updated = save_config(payload)
    return jsonify({"status": "ok", "mode": updated.get("mode"), "enabled_reports": updated.get("enabled_reports")})


@app.route("/api/test-sql", methods=["POST"])
def api_test_sql():
    payload = request.get_json(silent=True) or {}
    result = test_sql_connection(payload)
    return jsonify(result)


if __name__ == "__main__":
    port = int(os.environ.get("ZIRVE_MOBIL_PORT", 5090))
    local_ip = get_local_ip()
    print("=" * 72)
    print("  ZİRVE FİNANSMAN MOBİL + YAPAY ZEKA RAPOR TASARLAYICI BAŞLATILDI")
    print(f"  Bilgisayardan Erişim : http://127.0.0.1:{port}")
    print(f"  Cep Telefonundan     : http://{local_ip}:{port}")
    print("=" * 72)
    app.run(host="0.0.0.0", port=port, debug=False)
