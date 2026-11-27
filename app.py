# -*- coding: utf-8 -*-
"""
ZİRVE MOBİL RAPOR – GÜVENLİ SALT-OKUNUR REST API KATMANI
========================================================
- Mobil istemcide SQL kullanıcı adı veya şifresi kesinlikle tutulmaz.
- Zirve SQL Server ile yalnızca bu sunucu katmanı salt-okunur (SELECT) haberleşir.
- Uygulama verileri (kullanıcı yetkileri, kaydedilen raporlar, erişim logları)
  ayrı SQLite veritabanında (zirve_app_meta.db) saklanır.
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
    validate_readonly_sql,
)
from zirve_schema_discovery import (
    run_live_schema_discovery,
    load_discovered_schema,
)
from app_meta_db import (
    init_meta_db,
    list_users,
    get_saved_reports,
    upsert_saved_report,
    delete_saved_report,
    log_access,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "templates"),
)

init_meta_db()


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
    user_id = request.headers.get("X-User-Id", "usr-admin")
    data = fetch_zirve_data()
    discovered = load_discovered_schema()
    data["discovered_schema"] = discovered
    data["users"] = list_users()
    data["saved_reports"] = get_saved_reports()
    log_access(user_id, "VIEW_DASHBOARD", "MAIN_DASHBOARD", data["meta"].get("active_company_id", ""), data["meta"].get("donem_yili", 2026))
    return jsonify(data)


@app.route("/api/discover-schema", methods=["POST"])
def api_discover_schema():
    user_id = request.headers.get("X-User-Id", "usr-admin")
    cfg = load_config()
    payload = request.get_json(silent=True) or {}
    srv = payload.get("sql_server") or cfg.get("sql_server", r"localhost\ZIRVESQL")
    db = payload.get("database") or cfg.get("database", "")
    win_auth = payload.get("use_windows_auth", cfg.get("use_windows_auth", True))
    uid = payload.get("username") or cfg.get("username", "sa")
    pwd = payload.get("password") or cfg.get("password", "")

    res = run_live_schema_discovery(sql_server=srv, database=db, use_windows_auth=win_auth, username=uid, password=pwd)
    log_access(user_id, "SCHEMA_DISCOVERY", srv, db, 2026, "SUCCESS" if res["is_live_discovered"] else "BLOCKED")
    return jsonify(res)


@app.route("/api/saved-reports", methods=["GET", "POST", "DELETE"])
def api_saved_reports():
    user_id = request.headers.get("X-User-Id", "usr-admin")
    if request.method == "GET":
        return jsonify(get_saved_reports())
    if request.method == "POST":
        payload = request.get_json(silent=True) or {}
        payload["owner_user_id"] = user_id
        saved = upsert_saved_report(payload)
        return jsonify(saved)
    if request.method == "DELETE":
        rep_id = request.args.get("id", "")
        delete_saved_report(rep_id, user_id)
        return jsonify({"deleted": rep_id})


@app.route("/api/validate-sql", methods=["POST"])
def api_validate_sql():
    user_id = request.headers.get("X-User-Id", "usr-admin")
    payload = request.get_json(silent=True) or {}
    sql_text = payload.get("sql", "")
    ok, msg = validate_readonly_sql(sql_text)
    log_access(user_id, "VALIDATE_READONLY_SQL", "CUSTOM_QUERY", status="ALLOWED" if ok else "REJECTED")
    return jsonify({"valid": ok, "message": msg})


@app.route("/api/catalog", methods=["GET"])
def api_catalog():
    return jsonify(discover_sql_tables())


@app.route("/api/ai-report", methods=["POST"])
def api_ai_report():
    payload = request.get_json(silent=True) or {}
    prompt = payload.get("prompt", "")
    return jsonify(design_ai_report(prompt))


@app.route("/api/config", methods=["GET", "POST"])
def api_config():
    if request.method == "GET":
        cfg = load_config()
        # Mobil istemciye SQL kullanıcı adı ve şifresi kesinlikle gönderilmez
        return jsonify({
            "mode": cfg.get("mode"),
            "firma_adi": cfg.get("firma_adi"),
            "donem_yili": cfg.get("donem_yili"),
            "enabled_reports": cfg.get("enabled_reports")
        })

    payload = request.get_json(silent=True) or {}
    updated = save_config(payload)
    return jsonify({"status": "ok", "mode": updated.get("mode")})


@app.route("/api/test-sql", methods=["POST"])
def api_test_sql():
    payload = request.get_json(silent=True) or {}
    return jsonify(test_sql_connection(payload))


if __name__ == "__main__":
    port = int(os.environ.get("ZIRVE_MOBIL_PORT", 5090))
    local_ip = get_local_ip()
    print("=" * 72)
    print("  ZİRVE MOBİL RAPOR – PROFESYONEL SQL RAPORLAMA VE ANALİZ PLATFORMU")
    print(f"  Bilgisayardan Erişim : http://127.0.0.1:{port}")
    print(f"  Cep Telefonundan     : http://{local_ip}:{port}")
    print("=" * 72)
    app.run(host="0.0.0.0", port=port, debug=False)
