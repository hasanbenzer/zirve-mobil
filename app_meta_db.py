# -*- coding: utf-8 -*-
"""
AŞAMA 2 & 7: AYRI UYGULAMA VERİTABANI, YETKİLENDİRME (RBAC) VE RAPOR SAKLAMA MOTORU
===================================================================================
Zirve SQL Server veritabanına hiçbir şekilde yazma/müdahale yapılmaz.
Uygulamanın kendi kullanıcıları, firma/dönem erişim yetkileri, kaydedilen özel raporları,
favorileri, son görüntülenen raporları ve güvenli erişim kayıtları (audit log)
bu ayrı SQLite veritabanında (zirve_app_meta.db) tutulur.
"""

import os
import json
import sqlite3
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
META_DB_PATH = os.path.join(BASE_DIR, "zirve_app_meta.db")


def get_meta_conn():
    conn = sqlite3.connect(META_DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_meta_db():
    conn = get_meta_conn()
    cur = conn.cursor()

    # 1. Kullanıcılar ve Firma/Mali Yıl Erişim Yetkileri
    cur.execute("""
        CREATE TABLE IF NOT EXISTS app_users (
            id TEXT PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL, -- 'YONETICI', 'FINANS_MUDURU', 'MUHASEBE_UZMANI', 'GORUNTULEYICI'
            allowed_companies TEXT NOT NULL, -- JSON list of company IDs or '["*"]'
            allowed_years TEXT NOT NULL, -- JSON list of years
            can_run_readonly_sql INTEGER DEFAULT 0,
            can_share_reports INTEGER DEFAULT 1,
            can_export INTEGER DEFAULT 1,
            is_active INTEGER DEFAULT 1
        )
    """)

    # 2. Kaydedilen Özel Rapor Tanımları
    cur.execute("""
        CREATE TABLE IF NOT EXISTS saved_reports (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            owner_user_id TEXT NOT NULL,
            definition_json TEXT NOT NULL,
            is_favorite INTEGER DEFAULT 0,
            shared_with_roles TEXT DEFAULT '["YONETICI","FINANS_MUDURU"]',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)

    # 3. Son Görüntülenen Raporlar
    cur.execute("""
        CREATE TABLE IF NOT EXISTS recent_reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            report_id TEXT NOT NULL,
            report_title TEXT NOT NULL,
            category TEXT NOT NULL,
            company_id TEXT NOT NULL,
            fiscal_year INTEGER NOT NULL,
            viewed_at TEXT NOT NULL
        )
    """)

    # 4. Güvenlik ve Erişim Logları (Hassas veri/şifre içermez)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            action TEXT NOT NULL,
            target TEXT NOT NULL,
            company_id TEXT,
            fiscal_year INTEGER,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    # Varsayılan Kurumsal Kullanıcılar
    default_users = [
        ("usr-admin", "patron", "Şirket Sahibi / Yönetim Kurulu", "YONETICI", '["*"]', '[2026,2025,2024]', 1, 1, 1, 1),
        ("usr-cfo", "finans", "Finans & Mali İşler Müdürü", "FINANS_MUDURU", '["ANADOLU","MARMARA","OZDEMIR","KUZEY"]', '[2026,2025]', 0, 1, 1, 1),
        ("usr-muh", "muhasebe", "Muhasebe Uzmanı", "MUHASEBE_UZMANI", '["ANADOLU"]', '[2026]', 0, 0, 1, 1),
        ("usr-view", "denetci", "Bağımsız Denetçi (Salt Görüntüleme)", "GORUNTULEYICI", '["ANADOLU"]', '[2026]', 0, 0, 0, 1),
    ]
    for u in default_users:
        cur.execute("""
            INSERT OR IGNORE INTO app_users
            (id, username, full_name, role, allowed_companies, allowed_years, can_run_readonly_sql, can_share_reports, can_export, is_active)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, u)

    conn.commit()
    conn.close()


def log_access(user_id: str, action: str, target: str, company_id: str = "", fiscal_year: int = 2026, status: str = "SUCCESS"):
    """
    Hassas veri veya şifre yazmadan erişim ve rapor çalıştırma kaydı tutar.
    """
    conn = get_meta_conn()
    conn.execute("""
        INSERT INTO audit_logs (user_id, action, target, company_id, fiscal_year, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (user_id, action, target, company_id, fiscal_year, status, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    conn.commit()
    conn.close()


def list_users() -> list[dict]:
    init_meta_db()
    conn = get_meta_conn()
    rows = conn.execute("SELECT * FROM app_users WHERE is_active = 1").fetchall()
    conn.close()
    res = []
    for r in rows:
        d = dict(r)
        d["allowed_companies"] = json.loads(d["allowed_companies"])
        d["allowed_years"] = json.loads(d["allowed_years"])
        res.append(d)
    return res


def get_saved_reports() -> list[dict]:
    init_meta_db()
    conn = get_meta_conn()
    rows = conn.execute("SELECT * FROM saved_reports ORDER BY updated_at DESC").fetchall()
    conn.close()
    res = []
    for r in rows:
        d = dict(r)
        d["definition"] = json.loads(d["definition_json"])
        d["shared_with_roles"] = json.loads(d["shared_with_roles"])
        res.append(d)
    return res


def upsert_saved_report(report_payload: dict) -> dict:
    init_meta_db()
    now_s = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    rep_id = report_payload.get("id") or f"rep-{int(datetime.now().timestamp())}"
    name = report_payload.get("name", "Özel Rapor")
    category = report_payload.get("category", "Özel Tasarım")
    owner = report_payload.get("owner_user_id", "usr-admin")
    is_fav = 1 if report_payload.get("is_favorite") else 0
    shared = json.dumps(report_payload.get("shared_with_roles", ["YONETICI", "FINANS_MUDURU"]), ensure_ascii=False)
    def_json = json.dumps(report_payload.get("definition", {}), ensure_ascii=False)

    conn = get_meta_conn()
    conn.execute("""
        INSERT INTO saved_reports (id, name, category, owner_user_id, definition_json, is_favorite, shared_with_roles, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            name = excluded.name,
            category = excluded.category,
            definition_json = excluded.definition_json,
            is_favorite = excluded.is_favorite,
            shared_with_roles = excluded.shared_with_roles,
            updated_at = excluded.updated_at
    """, (rep_id, name, category, owner, def_json, is_fav, shared, now_s, now_s))
    conn.commit()
    conn.close()
    log_access(owner, "SAVE_REPORT", f"{rep_id}:{name}")
    return {"id": rep_id, "name": name, "updated_at": now_s}


def delete_saved_report(rep_id: str, user_id: str = "usr-admin") -> bool:
    init_meta_db()
    conn = get_meta_conn()
    conn.execute("DELETE FROM saved_reports WHERE id = ?", (rep_id,))
    conn.commit()
    conn.close()
    log_access(user_id, "DELETE_REPORT", rep_id)
    return True
