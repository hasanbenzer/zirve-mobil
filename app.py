# -*- coding: utf-8 -*-
"""
ZİRVE FİNANSMAN MOBİL RAPORLAMA SUNUCUSU (PWA & REST API)
=========================================================
- Ana Ekran: Alacaklarım, Borçlarım, Kredi Ödemelerim, Stoklarım
- Zirve SQL Server (MSSQL) Salt-Okunur (Read-Only) Canlı Veri Köprüsü
- Yerel Ağ (Wi-Fi) ve Uzaktan (Tailscale / Cloudflare Tunnel) Cep Telefonu Erişimi
"""

import os
import socket
from flask import Flask, jsonify, request, render_template

from zirve_sql_connector import (
    load_config,
    save_config,
    test_sql_connection,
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
    data = fetch_zirve_data()
    return jsonify(data)


@app.route("/api/config", methods=["GET", "POST"])
def api_config():
    if request.method == "GET":
        cfg = load_config()
        cfg_safe = dict(cfg)
        cfg_safe["password"] = ""
        return jsonify(cfg_safe)

    payload = request.get_json(silent=True) or {}
    updated = save_config(payload)
    return jsonify({"status": "ok", "mode": updated.get("mode")})


@app.route("/api/test-sql", methods=["POST"])
def api_test_sql():
    payload = request.get_json(silent=True) or {}
    result = test_sql_connection(payload)
    return jsonify(result)


if __name__ == "__main__":
    port = int(os.environ.get("ZIRVE_MOBIL_PORT", 5090))
    local_ip = get_local_ip()
    print("=" * 72)
    print("  ZİRVE FİNANSMAN MOBİL RAPORLAMA SERVİSİ BAŞLATILDI")
    print(f"  Bilgisayardan Erişim : http://127.0.0.1:{port}")
    print(f"  Cep Telefonundan     : http://{local_ip}:{port}")
    print("=" * 72)
    app.run(host="0.0.0.0", port=port, debug=False)
