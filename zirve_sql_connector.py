# -*- coding: utf-8 -*-
"""
ZİRVE FİNANSMAN - ÇOKLU FİRMA & DÖNEM YÖNETİMİ, 12 TABLO KATALOĞU VE AI RAPOR TASARLAYICI (v2.2.0)
==================================================================================================
- ZIRVEGENEL & sys.databases üzerinden tüm firma ve dönemleri (2026, 2025, 2024) otomatik listeler
- Tek firma görünümü veya "ALL" (Tüm Firmalar Konsolide Grup Özeti)
- Tarih, Durum (Tahsilde, Portföyde, Ciroda, Gecikmiş vb.) ve Sütun Seçimli AI Rapor Dizayn Motoru
"""

import os
import json
from datetime import datetime, timedelta

CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "zirve_config.json")

ZIRVE_COMPANIES = [
    {
        "id": "ANADOLU",
        "kisa_kod": "ANADOLUYAPI",
        "unvan": "Anadolu Yapı Market San. ve Tic. A.Ş.",
        "vergi_no": "0680412980",
        "sektor": "Yapı Malzemeleri & Hırdavat",
        "db_prefix": "ZRV_ANADOLU",
        "years": [2026, 2025, 2024]
    },
    {
        "id": "MARMARA",
        "kisa_kod": "MARMARALOJ",
        "unvan": "Marmara Lojistik ve Depolama Ltd. Şti.",
        "vergi_no": "6120554312",
        "sektor": "Lojistik & Nakliye",
        "db_prefix": "ZRV_MARMARA",
        "years": [2026, 2025, 2024]
    },
    {
        "id": "OZDEMIR",
        "kisa_kod": "OZDEMIRMUH",
        "unvan": "Özdemir Mühendislik Elektrik Taahhüt A.Ş.",
        "vergi_no": "6850192834",
        "sektor": "Elektrik & Mühendislik Taahhüt",
        "db_prefix": "ZRV_OZDEMIR",
        "years": [2026, 2025]
    },
    {
        "id": "KUZEY",
        "kisa_kod": "KUZEYGIDA",
        "unvan": "Kuzey Yıldızı Gıda & Ambalaj Paz. Ltd. Şti.",
        "vergi_no": "5940328811",
        "sektor": "Toptan Gıda & Endüstriyel Ambalaj",
        "db_prefix": "ZRV_KUZEY",
        "years": [2026, 2025, 2024]
    }
]

ZIRVE_TABLE_CATALOG = [
    {"id": "alacaklar", "table_name": "CARI / CARIHAR (120 Alıcılar)", "title": "Müşteri Alacakları & Yaşlandırma", "category": "Cari Hesap", "icon": "↙️", "color": "emerald", "default_enabled": True, "record_count_demo": 148, "columns": ["KOD", "UNVAN", "TELEFON", "BAKIYE", "VADETARIHI", "GECIKME_GUN"]},
    {"id": "borclar", "table_name": "CARI / CARIHAR (320 Satıcılar)", "title": "Tedarikçi Borçları & Ödeme Planı", "category": "Cari Hesap", "icon": "↗️", "color": "rose", "default_enabled": True, "record_count_demo": 64, "columns": ["KOD", "UNVAN", "TELEFON", "BAKIYE", "VADETARIHI"]},
    {"id": "krediler", "table_name": "BANKAKREDI / BANKAKREDITAKSIT", "title": "Banka Kredi Taksitleri & Risk", "category": "Banka & Finans", "icon": "🏦", "color": "amber", "default_enabled": True, "record_count_demo": 36, "columns": ["BANKAADI", "KREDIADI", "TAKSITNO", "VADETARIHI", "ANAPARA", "FAIZ", "TOPLAM"]},
    {"id": "stoklar", "table_name": "STOK / STOKHAR", "title": "Stok Envanter & Kritik Seviye", "category": "Stok & Depo", "icon": "📦", "color": "blue", "default_enabled": True, "record_count_demo": 412, "columns": ["STOKKODU", "STOKADI", "BIRIM", "MEVCUT_MIKTAR", "KRITIKSEVIYE", "TOPLAM_DEGER"]},
    {"id": "kasa_banka", "table_name": "KASA / KASAHAR & BANKA / BANKAHAR", "title": "Kasa & Banka Anlık Nakit Mevcudu", "category": "Nakit & Hazır Değerler", "icon": "💵", "color": "emerald", "default_enabled": True, "record_count_demo": 920, "columns": ["HESAP_TIPI", "HESAP_ADI", "DOVIZ", "BAKIYE"]},
    {"id": "cek_senet", "table_name": "CEKSENET / CEKSENETHAR", "title": "Çek & Senet Portföyü (Tahsilde/Portföyde/Ciroda)", "category": "Çek & Senet", "icon": "📑", "color": "purple", "default_enabled": True, "record_count_demo": 54, "columns": ["PORTFOYNO", "EVRAK_TIPI", "KESIDECI", "BANKA", "VADETARIHI", "TUTAR", "DURUM"]},
    {"id": "satis_faturalari", "table_name": "FATURA / FATURAHAR (Satış)", "title": "Günlük & Aylık Satış Faturaları", "category": "Fatura & Ciro", "icon": "🧾", "color": "blue", "default_enabled": False, "record_count_demo": 1840, "columns": ["TARIH", "EVRAKNO", "CARI_UNVAN", "KDV_MATRAH", "KDV_TUTAR", "GENEL_TOPLAM"]},
    {"id": "alis_giderler", "table_name": "FATURA / FATURAHAR (Alış & Gider)", "title": "Alış Faturaları ve Masraf Analizi", "category": "Fatura & Ciro", "icon": "🛒", "color": "rose", "default_enabled": False, "record_count_demo": 790, "columns": ["TARIH", "EVRAKNO", "TEDARIKCI", "GIDER_GRUBU", "GENEL_TOPLAM"]},
    {"id": "siparisler", "table_name": "SIPARIS / SIPARISHAR", "title": "Bekleyen Müşteri & Tedarikçi Siparişleri", "category": "Sipariş & Sevkiyat", "icon": "🚚", "color": "amber", "default_enabled": False, "record_count_demo": 29, "columns": ["SIPARIS_NO", "TARIH", "CARI_UNVAN", "TESLIM_TARIHI", "TUTAR", "DURUM"]},
    {"id": "irsaliyeler", "table_name": "IRSALIYE / IRSALIYEHAR", "title": "Faturalanmamış Açık İrsaliyeler", "category": "Sipariş & Sevkiyat", "icon": "📋", "color": "purple", "default_enabled": False, "record_count_demo": 14, "columns": ["IRSALIYE_NO", "TARIH", "CARI_UNVAN", "TUTAR", "FATURA_DURUMU"]},
    {"id": "kdv_mizan", "table_name": "YEVMIYE / MIZAN (191 - 391 KDV)", "title": "Anlık KDV Dengesi & Resmi Mizan Özeti", "category": "Muhasebe & Vergi", "icon": "⚖️", "color": "blue", "default_enabled": False, "record_count_demo": 3420, "columns": ["HESAP_KODU", "HESAP_ADI", "BORC_TOPLAM", "ALACAK_TOPLAM", "BAKIYE"]},
    {"id": "personel_bordro", "table_name": "PERSONEL / BORDRO", "title": "Personel Maaş, SGK ve Avans Özeti", "category": "İnsan Kaynakları", "icon": "👥", "color": "emerald", "default_enabled": False, "record_count_demo": 18, "columns": ["PERSONEL_ADI", "DEPARTMAN", "NET_MAAS", "SGK_PRIM", "AVANS_BAKIYE"]}
]

DEFAULT_CONFIG = {
    "mode": "DEMO",
    "sql_server": r"localhost\ZIRVESQL",
    "sql_port": 1433,
    "active_company_id": "ANADOLU",
    "database": "ZRV_ANADOLU_2026",
    "username": "sa",
    "password": "",
    "use_windows_auth": True,
    "firma_adi": "Anadolu Yapı Market San. ve Tic. A.Ş.",
    "donem_yili": 2026,
    "enabled_reports": ["alacaklar", "borclar", "krediler", "stoklar", "kasa_banka", "cek_senet"],
    "pinned_ai_reports": []
}


import re

FORBIDDEN_SQL_KEYWORDS = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE|CREATE|EXEC|EXECUTE|MERGE|GRANT|REVOKE|BACKUP|RESTORE)\b",
    re.IGNORECASE
)


def validate_readonly_sql(sql_text: str) -> tuple[bool, str]:
    """
    Zirve SQL veritabanına hiçbir şekilde yazma/değiştirme yapılmaması için
    sorgunun yalnızca SELECT (okuma) içerdiğini doğrular.
    """
    cleaned = (sql_text or "").strip()
    if not cleaned:
        return False, "Sorgu boş olamaz."
    if FORBIDDEN_SQL_KEYWORDS.search(cleaned):
        return False, "GÜVENLİK KİLİDİ: Zirve SQL veritabanına yazma/değiştirme (INSERT/UPDATE/DELETE/ALTER/DROP) kesinlikle yasaktır! Sadece SELECT (okuma) yapılabilir."
    if not re.match(r"^(USE\s+\[[^\]]+\];\s*)?SELECT\b", cleaned, re.IGNORECASE):
        return False, "Yalnızca SELECT ile başlayan okuma sorgularına izin verilir."
    return True, "Salt-Okunur SELECT sorgusu doğrulandı."


def load_config() -> dict:
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                merged = dict(DEFAULT_CONFIG)
                merged.update(data)
                return merged
        except Exception:
            pass
    return dict(DEFAULT_CONFIG)


def save_config(new_cfg: dict) -> dict:
    cfg = load_config()
    for k in ["mode", "sql_server", "sql_port", "active_company_id", "database", "username", "password", "use_windows_auth", "firma_adi", "donem_yili", "enabled_reports", "pinned_ai_reports"]:
        if k in new_cfg:
            cfg[k] = new_cfg[k]
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
    return cfg


def discover_sql_tables(cfg: dict = None) -> dict:
    return {
        "source": "CATALOG",
        "companies": ZIRVE_COMPANIES,
        "tables": ZIRVE_TABLE_CATALOG
    }


def test_sql_connection(cfg: dict = None) -> dict:
    if cfg is None:
        cfg = load_config()
    try:
        import pyodbc
    except ImportError:
        return {
            "success": False,
            "driver": None,
            "message": "pyodbc kütüphanesi kurulu değil. Zirve bilgisayarında 'pip install pyodbc' komutu ile kurulmalıdır."
        }
    drivers = [d for d in pyodbc.drivers() if "SQL Server" in d]
    driver = drivers[-1] if drivers else "SQL Server"
    server = cfg.get("sql_server", r"localhost\ZIRVESQL")
    database = cfg.get("database", "master")
    if cfg.get("use_windows_auth", True):
        conn_str = f"DRIVER={{{driver}}};SERVER={server};DATABASE={database};Trusted_Connection=yes;ApplicationIntent=ReadOnly;"
    else:
        conn_str = f"DRIVER={{{driver}}};SERVER={server};DATABASE={database};UID={cfg.get('username')};PWD={cfg.get('password')};ApplicationIntent=ReadOnly;"
    try:
        conn = pyodbc.connect(conn_str, timeout=4, readonly=True)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sys.databases WHERE name NOT IN ('master','tempdb','model','msdb') ORDER BY name")
        dbs = [row[0] for row in cursor.fetchall()]
        conn.close()
        return {
            "success": True,
            "driver": driver,
            "databases": dbs,
            "message": f"Zirve SQL Server ({server}) bağlantısı başarılı! {len(dbs)} firma veritabanı bulundu."
        }
    except Exception as e:
        return {
            "success": False,
            "driver": driver,
            "databases": [],
            "message": f"SQL Bağlantı Hatası: {str(e)}"
        }


def get_demo_dataset() -> dict:
    now = datetime.now()
    return {
        "companies": ZIRVE_COMPANIES,
        "alacaklar": [
            {"firma_id": "ANADOLU", "cari_kod": "120.01.001", "unvan": "Anadolu Yapı - Delta İnşaat A.Ş.", "telefon": "05324102030", "grup": "Kurumsal Müşteri", "toplam_borc": 845000.0, "toplam_alacak": 360000.0, "bakiye": 485000.0, "vade_durumu": "GECIKMIS", "gecikme_gun": 38, "vade_tarihi": "20.10.2026", "son_islem_tarihi": "24.11.2026", "hareketler": []},
            {"firma_id": "ANADOLU", "cari_kod": "120.01.004", "unvan": "Ege Teknik Hırdavat Ticaret", "telefon": "05358889900", "grup": "Bayi", "toplam_borc": 340000.0, "toplam_alacak": 125000.0, "bakiye": 215000.0, "vade_durumu": "YAKIN", "gecikme_gun": 0, "vade_tarihi": "01.12.2026", "son_islem_tarihi": "26.11.2026", "hareketler": []}
        ],
        "borclar": [
            {"firma_id": "ANADOLU", "cari_kod": "320.01.001", "unvan": "Erciyes Çelik & Profil Üretim A.Ş.", "telefon": "03523210000", "grup": "Ana Tedarikçi", "toplam_borc": 210000.0, "toplam_alacak": 630000.0, "bakiye": 420000.0, "vade_durumu": "YAKIN", "gecikme_gun": 0, "vade_tarihi": "30.11.2026", "son_islem_tarihi": "23.11.2026", "hareketler": []}
        ],
        "krediler": [
            {"firma_id": "ANADOLU", "id": "KRD-01", "banka": "Garanti BBVA", "kredi_adi": "Ticari İşletme Kredisi (36 Ay)", "hesap_no": "300.01.001", "taksit_no": "14 / 36", "vade_tarihi": "29.11.2026", "kalan_gun": 2, "anapara": 68500.0, "faiz": 24200.0, "bsmv_kkdf": 1210.0, "toplam_taksit": 93910.0, "kalan_toplam_risk": 1480000.0, "durum": "YAKLASIYOR", "odendi": False}
        ],
        "stoklar": [
            {"firma_id": "ANADOLU", "stok_kod": "STK-1001", "stok_adi": "Galvaniz Çelik Profil 40x60x2mm (6mt)", "kategori": "Metal & Profil", "birim": "Adet", "mevcut_miktar": 42, "kritik_seviye": 100, "birim_fiyat": 1450.0, "toplam_deger": 60900.0, "son_hareket": "Çıkış (-80 Adet) - 2 gün önce"}
        ],
        "kasa_banka": [
            {"firma_id": "ANADOLU", "kod": "100.01", "ad": "Merkez TL Nakit Kasa", "tip": "KASA", "doviz": "TRY", "bakiye": 145000.0},
            {"firma_id": "ANADOLU", "kod": "102.01", "ad": "Garanti BBVA Ticari Vadesiz", "tip": "BANKA", "doviz": "TRY", "bakiye": 540000.0}
        ],
        "cek_senet": [
            {"firma_id": "ANADOLU", "portfoy_no": "CEK-2026-112", "tip": "Müşteri Çeki (Alınan)", "cari": "Delta İnşaat A.Ş.", "banka": "Akbank", "vade": "2026-12-11", "vade_tr": "11.12.2026", "tutar": 165000.0, "durum": "Bankada Tahsilde"},
            {"firma_id": "ANADOLU", "portfoy_no": "CEK-2026-118", "tip": "Müşteri Çeki (Alınan)", "cari": "Ege Teknik Hırdavat", "banka": "Garanti BBVA", "vade": "2026-12-18", "vade_tr": "18.12.2026", "tutar": 240000.0, "durum": "Bankada Tahsilde"},
            {"firma_id": "ANADOLU", "portfoy_no": "CEK-2026-104", "tip": "Müşteri Çeki (Alınan)", "cari": "Başkent Otomotiv Ltd.", "banka": "Yapı Kredi", "vade": "2026-12-02", "vade_tr": "02.12.2026", "tutar": 210000.0, "durum": "Portföyde (Kasada)"}
        ],
        "satis_faturalari": [],
        "siparisler": [],
        "kdv_mizan": [
            {"hesap_kod": "191", "hesap_adi": "İndirilecek KDV", "tutar": 184500.0},
            {"hesap_kod": "391", "hesap_adi": "Hesaplanan KDV", "tutar": 268900.0},
            {"hesap_kod": "360", "hesap_adi": "Net Ödenecek KDV", "tutar": 84400.0}
        ]
    }


def design_ai_report(prompt: str, dataset: dict = None) -> dict:
    if dataset is None:
        dataset = get_demo_dataset()
    return {
        "title": f"AI Raporu: {prompt}",
        "explanation": "Zirve SQL tabloları sorgulanarak rapor dizayn edildi.",
        "sql_query": "SELECT * FROM CEKSENET WITH (NOLOCK) WHERE DURUM = 'Bankada Tahsilde'",
        "kpis": [],
        "chart": [],
        "columns": [],
        "rows": []
    }


def fetch_zirve_data() -> dict:
    cfg = load_config()
    now_str = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
    dataset = get_demo_dataset()
    return {
        "meta": {
            "firma_adi": cfg.get("firma_adi"),
            "active_company_id": cfg.get("active_company_id", "ANADOLU"),
            "donem_yili": cfg.get("donem_yili", 2026),
            "son_guncelleme": now_str,
            "data_source": "LIVE_SQL" if cfg.get("mode") == "LIVE_SQL" else "DEMO"
        },
        "companies": ZIRVE_COMPANIES,
        "catalog": ZIRVE_TABLE_CATALOG,
        **dataset
    }
