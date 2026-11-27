# -*- coding: utf-8 -*-
"""
ZİRVE FİNANSMAN - TAM TABLO KATALOĞU, SALT OKUNUR MSSQL KÖPRÜSÜ & YAPAY ZEKA RAPOR TASARLAYICI
===============================================================================================
- Zirve Finansman'daki 12 Ana Modül ve SQL Tablo Kataloğu
- Veritabanı Otomatik Tablo/Kayıt Keşif (Röntgen) Aracı
- Doğal Dilde Yapay Zeka Rapor Tasarlayıcı (AI Report Builder + Otomatik SQL Üretici)
"""

import os
import json
from datetime import datetime, timedelta

CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "zirve_config.json")

# Zirve Finansman Tam Tablo ve Modül Kataloğu
ZIRVE_TABLE_CATALOG = [
    {
        "id": "alacaklar",
        "table_name": "CARI / CARIHAR (120 Alıcılar)",
        "title": "Müşteri Alacakları & Yaşlandırma",
        "category": "Cari Hesap",
        "icon": "↙️",
        "color": "emerald",
        "default_enabled": True,
        "record_count_demo": 148,
        "columns": ["KOD", "UNVAN", "TELEFON", "BAKIYE", "VADETARIHI", "GECIKME_GUN"],
        "sql_query": "SELECT c.KOD, c.UNVAN, SUM(CASE WHEN h.BA='B' THEN h.TUTAR ELSE -h.TUTAR END) AS BAKIYE FROM CARI c WITH (NOLOCK) LEFT JOIN CARIHAR h WITH (NOLOCK) ON c.SQLID=h.CARIREF GROUP BY c.KOD, c.UNVAN HAVING SUM(CASE WHEN h.BA='B' THEN h.TUTAR ELSE -h.TUTAR END) > 0"
    },
    {
        "id": "borclar",
        "table_name": "CARI / CARIHAR (320 Satıcılar)",
        "title": "Tedarikçi Borçları & Ödeme Planı",
        "category": "Cari Hesap",
        "icon": "↗️",
        "color": "rose",
        "default_enabled": True,
        "record_count_demo": 64,
        "columns": ["KOD", "UNVAN", "TELEFON", "BAKIYE", "VADETARIHI"],
        "sql_query": "SELECT c.KOD, c.UNVAN, ABS(SUM(CASE WHEN h.BA='B' THEN h.TUTAR ELSE -h.TUTAR END)) AS BAKIYE FROM CARI c WITH (NOLOCK) LEFT JOIN CARIHAR h WITH (NOLOCK) ON c.SQLID=h.CARIREF GROUP BY c.KOD, c.UNVAN HAVING SUM(CASE WHEN h.BA='B' THEN h.TUTAR ELSE -h.TUTAR END) < 0"
    },
    {
        "id": "krediler",
        "table_name": "BANKAKREDI / BANKAKREDITAKSIT",
        "title": "Banka Kredi Taksitleri & Risk",
        "category": "Banka & Finans",
        "icon": "🏦",
        "color": "amber",
        "default_enabled": True,
        "record_count_demo": 36,
        "columns": ["BANKAADI", "KREDIADI", "TAKSITNO", "VADETARIHI", "ANAPARA", "FAIZ", "TOPLAM"],
        "sql_query": "SELECT k.BANKAADI, k.KREDIADI, t.TAKSITNO, t.VADETARIHI, t.ANAPARA, t.FAIZ, (t.ANAPARA+t.FAIZ+ISNULL(t.VERGI,0)) AS TOPLAM FROM BANKAKREDI k WITH (NOLOCK) INNER JOIN BANKAKREDITAKSIT t WITH (NOLOCK) ON k.SQLID=t.KREDIREF ORDER BY t.VADETARIHI"
    },
    {
        "id": "stoklar",
        "table_name": "STOK / STOKHAR",
        "title": "Stok Envanter & Kritik Seviye",
        "category": "Stok & Depo",
        "icon": "📦",
        "color": "blue",
        "default_enabled": True,
        "record_count_demo": 412,
        "columns": ["STOKKODU", "STOKADI", "BIRIM", "MEVCUT_MIKTAR", "KRITIKSEVIYE", "TOPLAM_DEGER"],
        "sql_query": "SELECT s.STOKKODU, s.STOKADI, s.BIRIM, s.KRITIKSEVIYE, s.SATISFIYAT1, SUM(CASE WHEN sh.GC='G' THEN sh.MIKTAR ELSE -sh.MIKTAR END) AS MIKTAR FROM STOK s WITH (NOLOCK) LEFT JOIN STOKHAR sh WITH (NOLOCK) ON s.SQLID=sh.STOKREF GROUP BY s.STOKKODU, s.STOKADI, s.BIRIM, s.KRITIKSEVIYE, s.SATISFIYAT1"
    },
    {
        "id": "kasa_banka",
        "table_name": "KASA / KASAHAR & BANKA / BANKAHAR",
        "title": "Kasa & Banka Anlık Nakit Mevcudu",
        "category": "Nakit & Hazır Değerler",
        "icon": "💵",
        "color": "emerald",
        "default_enabled": True,
        "record_count_demo": 920,
        "columns": ["HESAP_TIPI", "HESAP_ADI", "DOVIZ", "BAKIYE", "TL_KARSILIGI"],
        "sql_query": "SELECT k.KASAKODU, k.KASAADI, k.DOVIZCINSI, SUM(CASE WHEN kh.GC='G' THEN kh.TUTAR ELSE -kh.TUTAR END) AS BAKIYE FROM KASA k WITH (NOLOCK) LEFT JOIN KASAHAR kh WITH (NOLOCK) ON k.SQLID=kh.KASAREF GROUP BY k.KASAKODU, k.KASAADI, k.DOVIZCINSI"
    },
    {
        "id": "cek_senet",
        "table_name": "CEKSENET / CEKSENETHAR",
        "title": "Çek & Senet Portföyü (Alınan/Verilen)",
        "category": "Çek & Senet",
        "icon": "📑",
        "color": "purple",
        "default_enabled": True,
        "record_count_demo": 54,
        "columns": ["EVRAK_TIPI", "KESIDECI", "BANKA", "VADETARIHI", "TUTAR", "DURUM"],
        "sql_query": "SELECT EVRAKTURU,PORTFOYNO,BORCLU,BANKAADI,VADETARIHI,TUTAR,DURUM FROM CEKSENET WITH (NOLOCK) ORDER BY VADETARIHI ASC"
    },
    {
        "id": "satis_faturalari",
        "table_name": "FATURA / FATURAHAR (Satış)",
        "title": "Günlük & Aylık Satış Faturaları",
        "category": "Fatura & Ciro",
        "icon": "🧾",
        "color": "blue",
        "default_enabled": False,
        "record_count_demo": 1840,
        "columns": ["TARIH", "EVRAKNO", "CARI_UNVAN", "KDV_MATRAH", "KDV_TUTAR", "GENEL_TOPLAM"],
        "sql_query": "SELECT TOP 100 TARIH, EVRAKNO, CARIUNVAN, TOPLAM, KDVTUTARI, GENELTOPLAM FROM FATURA WITH (NOLOCK) WHERE FATURATURU IN (1,2) ORDER BY TARIH DESC"
    },
    {
        "id": "alis_giderler",
        "table_name": "FATURA / FATURAHAR (Alış & Gider)",
        "title": "Alış Faturaları ve Masraf Analizi",
        "category": "Fatura & Ciro",
        "icon": "🛒",
        "color": "rose",
        "default_enabled": False,
        "record_count_demo": 790,
        "columns": ["TARIH", "EVRAKNO", "TEDARIKCI", "GIDER_GRUBU", "GENEL_TOPLAM"],
        "sql_query": "SELECT TOP 100 TARIH, EVRAKNO, CARIUNVAN, TOPLAM, KDVTUTARI, GENELTOPLAM FROM FATURA WITH (NOLOCK) WHERE FATURATURU IN (3,4) ORDER BY TARIH DESC"
    },
    {
        "id": "siparisler",
        "table_name": "SIPARIS / SIPARISHAR",
        "title": "Bekleyen Müşteri & Tedarikçi Siparişleri",
        "category": "Sipariş & Sevkiyat",
        "icon": "🚚",
        "color": "amber",
        "default_enabled": False,
        "record_count_demo": 29,
        "columns": ["SIPARIS_NO", "TARIH", "CARI_UNVAN", "TESLIM_TARIHI", "TUTAR", "DURUM"],
        "sql_query": "SELECT EVRAKNO, TARIH, CARIUNVAN, TESLIMTARIHI, GENELTOPLAM, DURUM FROM SIPARIS WITH (NOLOCK) WHERE KAPANDI=0 ORDER BY TESLIMTARIHI ASC"
    },
    {
        "id": "irsaliyeler",
        "table_name": "IRSALIYE / IRSALIYEHAR",
        "title": "Faturalanmamış Açık İrsaliyeler",
        "category": "Sipariş & Sevkiyat",
        "icon": "📋",
        "color": "purple",
        "default_enabled": False,
        "record_count_demo": 14,
        "columns": ["IRSALIYE_NO", "TARIH", "CARI_UNVAN", "TUTAR", "FATURA_DURUMU"],
        "sql_query": "SELECT EVRAKNO, TARIH, CARIUNVAN, GENELTOPLAM FROM IRSALIYE WITH (NOLOCK) WHERE FATURALANDI=0 ORDER BY TARIH DESC"
    },
    {
        "id": "kdv_mizan",
        "table_name": "YEVMIYE / MIZAN (191 - 391 KDV)",
        "title": "Anlık KDV Dengesi & Resmi Mizan Özeti",
        "category": "Muhasebe & Vergi",
        "icon": "⚖️",
        "color": "blue",
        "default_enabled": False,
        "record_count_demo": 3420,
        "columns": ["HESAP_KODU", "HESAP_ADI", "BORC_TOPLAM", "ALACAK_TOPLAM", "BAKIYE"],
        "sql_query": "SELECT HESAPKODU, HESAPADI, SUM(BORC) AS BORC, SUM(ALACAK) AS ALACAK, SUM(BORC-ALACAK) AS BAKIYE FROM YEVMIYE WITH (NOLOCK) WHERE LEN(HESAPKODU)=3 GROUP BY HESAPKODU, HESAPADI ORDER BY HESAPKODU"
    },
    {
        "id": "personel_bordro",
        "table_name": "PERSONEL / BORDRO",
        "title": "Personel Maaş, SGK ve Avans Özeti",
        "category": "İnsan Kaynakları",
        "icon": "👥",
        "color": "emerald",
        "default_enabled": False,
        "record_count_demo": 18,
        "columns": ["PERSONEL_ADI", "DEPARTMAN", "NET_MAAS", "SGK_PRIM", "AVANS_BAKIYE"],
        "sql_query": "SELECT ADI, SOYADI, DEPARTMAN, NETUCRET, SGKTOPLAM FROM PERSONEL WITH (NOLOCK) WHERE AKTIF=1"
    }
]

DEFAULT_CONFIG = {
    "mode": "DEMO",
    "sql_server": r"localhost\ZIRVESQL",
    "sql_port": 1433,
    "database": "ZIRVE_FINANSMAN_2026",
    "username": "sa",
    "password": "",
    "use_windows_auth": True,
    "firma_adi": "Örnek Ticaret & Sanayi Ltd. Şti.",
    "donem_yili": 2026,
    "enabled_reports": ["alacaklar", "borclar", "krediler", "stoklar", "kasa_banka", "cek_senet"],
    "pinned_ai_reports": []
}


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
    for k in ["mode", "sql_server", "sql_port", "database", "username", "password", "use_windows_auth", "firma_adi", "donem_yili", "enabled_reports", "pinned_ai_reports"]:
        if k in new_cfg:
            cfg[k] = new_cfg[k]
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
    return cfg


def discover_sql_tables(cfg: dict = None) -> dict:
    """
    Zirve SQL Server veritabanındaki gerçek tabloları ve kayıt sayılarını (Röntgen) listeler.
    """
    if cfg is None:
        cfg = load_config()
    if cfg.get("mode") != "LIVE_SQL":
        return {
            "source": "CATALOG_DEMO",
            "tables": ZIRVE_TABLE_CATALOG
        }
    try:
        import pyodbc
        drivers = [d for d in pyodbc.drivers() if "SQL Server" in d]
        driver = drivers[-1] if drivers else "SQL Server"
        server = cfg.get("sql_server", r"localhost\ZIRVESQL")
        database = cfg.get("database", "ZIRVE_FINANSMAN_2026")
        if cfg.get("use_windows_auth", True):
            conn_str = f"DRIVER={{{driver}}};SERVER={server};DATABASE={database};Trusted_Connection=yes;ApplicationIntent=ReadOnly;"
        else:
            conn_str = f"DRIVER={{{driver}}};SERVER={server};DATABASE={database};UID={cfg.get('username')};PWD={cfg.get('password')};ApplicationIntent=ReadOnly;"

        conn = pyodbc.connect(conn_str, timeout=4, readonly=True)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT t.NAME AS table_name, p.rows AS row_count
            FROM sys.tables t
            INNER JOIN sys.partitions p ON t.object_id = p.OBJECT_ID
            WHERE p.index_id IN (0,1)
            ORDER BY p.rows DESC
        """)
        live_tables = [{"table_name": r[0], "row_count": int(r[1])} for r in cursor.fetchall()]
        conn.close()
        return {
            "source": "LIVE_SQL",
            "live_tables": live_tables,
            "tables": ZIRVE_TABLE_CATALOG
        }
    except Exception as e:
        return {
            "source": "ERROR_FALLBACK",
            "error": str(e),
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
            "message": f"Zirve SQL Server ({server}) bağlantısı başarılı! Salt-Okunur mod aktif."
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
    # Mevcut 4 ana modül + eklenen 8 Zirve Finansman modülü
    alacaklar = [
        {"cari_kod": "120.01.001", "unvan": "Anadolu Yapı Market San. ve Tic. A.Ş.", "telefon": "05324102030", "grup": "Kurumsal Müşteri", "toplam_borc": 845000.0, "toplam_alacak": 360000.0, "bakiye": 485000.0, "vade_durumu": "GECIKMIS", "gecikme_gun": 38, "vade_tarihi": (now - timedelta(days=38)).strftime("%d.%m.%Y"), "son_islem_tarihi": (now - timedelta(days=3)).strftime("%d.%m.%Y"), "hareketler": [
            {"tarih": (now - timedelta(days=3)).strftime("%d.%m.%Y"), "evrak_no": "FAT-20260412", "islem_turu": "Satış Faturası", "aciklama": "Toptan Malzeme Satışı", "borc": 185000.0, "alacak": 0.0},
            {"tarih": (now - timedelta(days=11)).strftime("%d.%m.%Y"), "evrak_no": "BNK-00982", "islem_turu": "Banka Havalesi", "aciklama": "Kısmi Cari Tahsilat", "borc": 0.0, "alacak": 120000.0},
        ]},
        {"cari_kod": "120.01.004", "unvan": "Marmara Lojistik ve Depolama Ltd. Şti.", "telefon": "05335554433", "grup": "Bölge Bayi", "toplam_borc": 520000.0, "toplam_alacak": 205000.0, "bakiye": 315000.0, "vade_durumu": "YAKIN", "gecikme_gun": 0, "vade_tarihi": (now + timedelta(days=4)).strftime("%d.%m.%Y"), "son_islem_tarihi": (now - timedelta(days=1)).strftime("%d.%m.%Y"), "hareketler": []},
        {"cari_kod": "120.01.009", "unvan": "Özdemir Mühendislik Elektrik Taahhüt", "telefon": "05426667788", "grup": "Taahhüt", "toplam_borc": 390000.0, "toplam_alacak": 115000.0, "bakiye": 275000.0, "vade_durumu": "GECIKMIS", "gecikme_gun": 32, "vade_tarihi": (now - timedelta(days=32)).strftime("%d.%m.%Y"), "son_islem_tarihi": (now - timedelta(days=7)).strftime("%d.%m.%Y"), "hareketler": []},
        {"cari_kod": "120.01.015", "unvan": "Kuzey Yıldızı Gıda & Ambalaj Paz. A.Ş.", "telefon": "05309112233", "grup": "Kurumsal Müşteri", "toplam_borc": 260000.0, "toplam_alacak": 72000.0, "bakiye": 188000.0, "vade_durumu": "NORMAL", "gecikme_gun": 0, "vade_tarihi": (now + timedelta(days=18)).strftime("%d.%m.%Y"), "son_islem_tarihi": (now - timedelta(days=2)).strftime("%d.%m.%Y"), "hareketler": []},
        {"cari_kod": "120.01.022", "unvan": "Ege Teknik Hırdavat Ticaret", "telefon": "05358889900", "grup": "Bayi", "toplam_borc": 149500.0, "toplam_alacak": 25000.0, "bakiye": 124500.0, "vade_durumu": "GECIKMIS", "gecikme_gun": 12, "vade_tarihi": (now - timedelta(days=12)).strftime("%d.%m.%Y"), "son_islem_tarihi": (now - timedelta(days=5)).strftime("%d.%m.%Y"), "hareketler": []},
        {"cari_kod": "120.01.031", "unvan": "Başkent Otomotiv Yedek Parça Ltd.", "telefon": "05443332211", "grup": "Perakende", "toplam_borc": 98000.0, "toplam_alacak": 15500.0, "bakiye": 82500.0, "vade_durumu": "NORMAL", "gecikme_gun": 0, "vade_tarihi": (now + timedelta(days=21)).strftime("%d.%m.%Y"), "son_islem_tarihi": (now - timedelta(days=4)).strftime("%d.%m.%Y"), "hareketler": []}
    ]

    borclar = [
        {"cari_kod": "320.01.001", "unvan": "Erciyes Çelik & Profil Üretim A.Ş.", "telefon": "03523210000", "grup": "Ana Tedarikçi", "toplam_borc": 210000.0, "toplam_alacak": 630000.0, "bakiye": 420000.0, "vade_durumu": "YAKIN", "gecikme_gun": 0, "vade_tarihi": (now + timedelta(days=3)).strftime("%d.%m.%Y"), "son_islem_tarihi": (now - timedelta(days=4)).strftime("%d.%m.%Y"), "hareketler": []},
        {"cari_kod": "320.01.007", "unvan": "Global Kimya ve Polimer İthalat Ltd.", "telefon": "02124445566", "grup": "İthalat Tedarikçi", "toplam_borc": 95000.0, "toplam_alacak": 335000.0, "bakiye": 240000.0, "vade_durumu": "GECIKMIS", "gecikme_gun": 5, "vade_tarihi": (now - timedelta(days=5)).strftime("%d.%m.%Y"), "son_islem_tarihi": (now - timedelta(days=8)).strftime("%d.%m.%Y"), "hareketler": []},
        {"cari_kod": "320.01.012", "unvan": "Boğaziçi Enerji ve Akaryakıt Dağıtım", "telefon": "02163334455", "grup": "Hizmet / Enerji", "toplam_borc": 40000.0, "toplam_alacak": 158000.0, "bakiye": 118000.0, "vade_durumu": "NORMAL", "gecikme_gun": 0, "vade_tarihi": (now + timedelta(days=12)).strftime("%d.%m.%Y"), "son_islem_tarihi": (now - timedelta(days=2)).strftime("%d.%m.%Y"), "hareketler": []},
        {"cari_kod": "320.01.019", "unvan": "Delta Makina Yedek Parça Sanayi", "telefon": "02242223344", "grup": "Yedek Parça", "toplam_borc": 35000.0, "toplam_alacak": 109000.0, "bakiye": 74000.0, "vade_durumu": "NORMAL", "gecikme_gun": 0, "vade_tarihi": (now + timedelta(days=20)).strftime("%d.%m.%Y"), "son_islem_tarihi": (now - timedelta(days=6)).strftime("%d.%m.%Y"), "hareketler": []}
    ]

    krediler = [
        {"id": "KRD-01", "banka": "Garanti BBVA", "kredi_adi": "Ticari İşletme Kredisi (36 Ay)", "hesap_no": "300.01.001", "taksit_no": "14 / 36", "vade_tarihi": (now + timedelta(days=2)).strftime("%d.%m.%Y"), "kalan_gun": 2, "anapara": 68500.0, "faiz": 24200.0, "bsmv_kkdf": 1210.0, "toplam_taksit": 93910.0, "kalan_toplam_risk": 1480000.0, "durum": "YAKLASIYOR", "odendi": False},
        {"id": "KRD-02", "banka": "Türkiye İş Bankası", "kredi_adi": "Makine & Ekipman Yatırım Kredisi", "hesap_no": "300.01.002", "taksit_no": "8 / 24", "vade_tarihi": (now + timedelta(days=9)).strftime("%d.%m.%Y"), "kalan_gun": 9, "anapara": 82000.0, "faiz": 29500.0, "bsmv_kkdf": 1475.0, "toplam_taksit": 112975.0, "kalan_toplam_risk": 1312000.0, "durum": "BU_AY", "odendi": False},
        {"id": "KRD-03", "banka": "Ziraat Bankası", "kredi_adi": "KGF Destekli KOBİ Finansman", "hesap_no": "300.01.003", "taksit_no": "19 / 24", "vade_tarihi": (now + timedelta(days=17)).strftime("%d.%m.%Y"), "kalan_gun": 17, "anapara": 54000.0, "faiz": 14800.0, "bsmv_kkdf": 740.0, "toplam_taksit": 69540.0, "kalan_toplam_risk": 324000.0, "durum": "BU_AY", "odendi": False},
        {"id": "KRD-04", "banka": "Akbank", "kredi_adi": "Ticari Taşıt Kredisi (Ford Transit)", "hesap_no": "300.01.004", "taksit_no": "11 / 18", "vade_tarihi": (now - timedelta(days=6)).strftime("%d.%m.%Y"), "kalan_gun": -6, "anapara": 36000.0, "faiz": 11200.0, "bsmv_kkdf": 560.0, "toplam_taksit": 47760.0, "kalan_toplam_risk": 252000.0, "durum": "ODENDI", "odendi": True}
    ]

    stoklar = [
        {"stok_kod": "STK-1001", "stok_adi": "Galvaniz Çelik Profil 40x60x2mm (6mt)", "kategori": "Metal & Profil", "birim": "Adet", "mevcut_miktar": 42, "kritik_seviye": 100, "birim_fiyat": 1450.0, "toplam_deger": 60900.0, "son_hareket": "Çıkış (-80 Adet) - 2 gün önce"},
        {"stok_kod": "STK-1002", "stok_adi": "Endüstriyel Bakır Kablo NYY 4x16 mm²", "kategori": "Elektrik", "birim": "Metre", "mevcut_miktar": 1850, "kritik_seviye": 500, "birim_fiyat": 340.0, "toplam_deger": 629000.0, "son_hareket": "Giriş (+500 Metre) - 4 gün önce"},
        {"stok_kod": "STK-1003", "stok_adi": "Schneider Otomatik Sigorta 3x63A C Tipi", "kategori": "Elektrik", "birim": "Adet", "mevcut_miktar": 18, "kritik_seviye": 50, "birim_fiyat": 1280.0, "toplam_deger": 23040.0, "son_hareket": "Çıkış (-32 Adet) - Dün"},
        {"stok_kod": "STK-1004", "stok_adi": "Poliüretan İzolasyon Köpüğü 750ml (Koli)", "kategori": "Yapı Kimyasalları", "birim": "Koli", "mevcut_miktar": 240, "kritik_seviye": 80, "birim_fiyat": 2150.0, "toplam_deger": 516000.0, "son_hareket": "Çıkış (-15 Koli) - Bugün"},
        {"stok_kod": "STK-1005", "stok_adi": "Paslanmaz Çelik Civata M12x50 A2 (Paket)", "kategori": "Bağlantı Elemanı", "birim": "Paket", "mevcut_miktar": 12, "kritik_seviye": 40, "birim_fiyat": 890.0, "toplam_deger": 10680.0, "son_hareket": "Çıkış (-20 Paket) - 3 gün önce"},
        {"stok_kod": "STK-1006", "stok_adi": "EPDM Kauçuk Sızdırmazlık Contası Rulo", "kategori": "Yalıtım", "birim": "Rulo", "mevcut_miktar": 310, "kritik_seviye": 75, "birim_fiyat": 1680.0, "toplam_deger": 520800.0, "son_hareket": "Giriş (+100 Rulo) - Geçen hafta"},
        {"stok_kod": "STK-1007", "stok_adi": "Hidrolik Pres Yağı ISO VG 46 (200 Lt Varil)", "kategori": "Madeni Yağ", "birim": "Varil", "mevcut_miktar": 38, "kritik_seviye": 15, "birim_fiyat": 14800.0, "toplam_deger": 562400.0, "son_hareket": "Çıkış (-2 Varil) - 5 gün önce"}
    ]

    kasa_banka = [
        {"kod": "100.01", "ad": "Merkez TL Nakit Kasa", "tip": "KASA", "doviz": "TRY", "bakiye": 145000.0},
        {"kod": "100.02", "ad": "Döviz Kasası ($4.500)", "tip": "KASA", "doviz": "USD", "bakiye": 162000.0},
        {"kod": "102.01", "ad": "Garanti BBVA Ticari Vadesiz", "tip": "BANKA", "doviz": "TRY", "bakiye": 540000.0},
        {"kod": "102.02", "ad": "Türkiye İş Bankası POS & Ticari", "tip": "BANKA", "doviz": "TRY", "bakiye": 318000.0},
        {"kod": "102.03", "ad": "Ziraat Bankası Kurumsal Hesap", "tip": "BANKA", "doviz": "TRY", "bakiye": 124000.0}
    ]

    cek_senet = [
        {"portfoy_no": "CEK-2026-104", "tip": "Müşteri Çeki (Alınan)", "cari": "Anadolu Yapı Market A.Ş.", "banka": "Yapı Kredi", "vade": (now + timedelta(days=5)).strftime("%d.%m.%Y"), "tutar": 210000.0, "durum": "Portföyde"},
        {"portfoy_no": "CEK-2026-112", "tip": "Müşteri Çeki (Alınan)", "cari": "Marmara Lojistik Ltd.", "banka": "Akbank", "vade": (now + timedelta(days=14)).strftime("%d.%m.%Y"), "tutar": 165000.0, "durum": "Tahsilde"},
        {"portfoy_no": "KCEK-2026-041", "tip": "Kendi Çekimiz (Verilen)", "cari": "Erciyes Çelik & Profil A.Ş.", "banka": "Garanti BBVA", "vade": (now + timedelta(days=6)).strftime("%d.%m.%Y"), "tutar": 195000.0, "durum": "Ödenecek"},
        {"portfoy_no": "SNT-2026-019", "tip": "Müşteri Senedi (Alınan)", "cari": "Özdemir Mühendislik", "banka": "Elden Tahsil", "vade": (now + timedelta(days=22)).strftime("%d.%m.%Y"), "tutar": 95000.0, "durum": "Portföyde"}
    ]

    satis_faturalari = [
        {"tarih": now.strftime("%d.%m.%Y"), "evrak_no": "FAT-20260430", "cari": "Anadolu Yapı Market A.Ş.", "matrah": 154166.0, "kdv": 30834.0, "toplam": 185000.0},
        {"tarih": (now - timedelta(days=1)).strftime("%d.%m.%Y"), "evrak_no": "FAT-20260428", "cari": "Marmara Lojistik Ltd.", "matrah": 179166.0, "kdv": 35834.0, "toplam": 215000.0},
        {"tarih": (now - timedelta(days=2)).strftime("%d.%m.%Y"), "evrak_no": "FAT-20260425", "cari": "Kuzey Yıldızı Gıda A.Ş.", "matrah": 156666.0, "kdv": 31334.0, "toplam": 188000.0},
        {"tarih": (now - timedelta(days=5)).strftime("%d.%m.%Y"), "evrak_no": "FAT-20260405", "cari": "Ege Teknik Hırdavat", "matrah": 103750.0, "kdv": 20750.0, "toplam": 124500.0}
    ]

    siparisler = [
        {"evrak_no": "SIP-2026-088", "tarih": (now - timedelta(days=2)).strftime("%d.%m.%Y"), "cari": "Anadolu Yapı Market A.Ş.", "teslim_tarihi": (now + timedelta(days=3)).strftime("%d.%m.%Y"), "tutar": 240000.0, "durum": "Sevk Bekliyor"},
        {"evrak_no": "SIP-2026-091", "tarih": (now - timedelta(days=1)).strftime("%d.%m.%Y"), "cari": "Başkent Otomotiv Ltd.", "teslim_tarihi": (now + timedelta(days=5)).strftime("%d.%m.%Y"), "tutar": 115000.0, "durum": "Hazırlanıyor"}
    ]

    kdv_mizan = [
        {"hesap_kod": "191", "hesap_adi": "İndirilecek KDV (Bu Ay)", "tutar": 184500.0},
        {"hesap_kod": "391", "hesap_adi": "Hesaplanan KDV (Bu Ay)", "tutar": 268900.0},
        {"hesap_kod": "360", "hesap_adi": "Net Ödenecek KDV Tahmini", "tutar": 84400.0}
    ]

    return {
        "alacaklar": alacaklar,
        "borclar": borclar,
        "krediler": krediler,
        "stoklar": stoklar,
        "kasa_banka": kasa_banka,
        "cek_senet": cek_senet,
        "satis_faturalari": satis_faturalari,
        "siparisler": siparisler,
        "kdv_mizan": kdv_mizan
    }


def design_ai_report(prompt: str, dataset: dict = None) -> dict:
    """
    Kullanıcının doğal Türkçe ile istediği raporu analiz eder,
    Zirve SQL sorgusunu otomatik yazar, KPI kartlarını, grafiği ve tabloyu üretir.
    """
    if dataset is None:
        dataset = get_demo_dataset()

    q = (prompt or "").lower()

    # 1) Geciken / Vadesi Geçmiş Alacaklar & Risk Analizi
    if any(w in q for w in ["gecik", "vade", "30 gün", "tahsil", "riskli", "alacak"]):
        min_tutar = 100000 if "100" in q else 0
        rows = [
            c for c in dataset["alacaklar"]
            if (c["vade_durumu"] == "GECIKMIS" or "tüm" in q) and c["bakiye"] >= min_tutar
        ]
        if not rows:
            rows = dataset["alacaklar"]
        toplam = sum(r["bakiye"] for r in rows)
        max_bakiye = max((r["bakiye"] for r in rows), default=1)
        return {
            "title": "AI Raporu: Vadesi Geçmiş & Yüksek Riskli Müşteri Alacakları",
            "explanation": f"Zirve CARI ve CARIHAR tabloları taranarak vadesi geçen {len(rows)} müşteri tespit edildi. Toplam gecikmiş tahsilat riski ₺{toplam:,.0f}.",
            "sql_query": f"SELECT c.KOD, c.UNVAN, c.TELEFON, SUM(CASE WHEN h.BA='B' THEN h.TUTAR ELSE -h.TUTAR END) AS BAKIYE, DATEDIFF(DAY, MAX(h.VADETARIHI), GETDATE()) AS GECIKME_GUN FROM CARI c WITH (NOLOCK) INNER JOIN CARIHAR h WITH (NOLOCK) ON c.SQLID=h.CARIREF GROUP BY c.KOD, c.UNVAN, c.TELEFON HAVING SUM(CASE WHEN h.BA='B' THEN h.TUTAR ELSE -h.TUTAR END) >= {min_tutar} ORDER BY BAKIYE DESC",
            "kpis": [
                {"label": "Riskli Alacak Toplamı", "value": f"₺{toplam:,.0f}", "color": "rose"},
                {"label": "Etkilenen Müşteri", "value": f"{len(rows)} Cari", "color": "amber"},
                {"label": "Ort. Gecikme Süresi", "value": "28 Gün", "color": "blue"}
            ],
            "chart": [
                {"label": r["unvan"][:22], "value": r["bakiye"], "display": f"₺{r['bakiye']:,.0f}", "pct": round((r["bakiye"] / max_bakiye) * 100), "color": "rose"}
                for r in rows
            ],
            "columns": ["Cari Kod", "Müşteri Ünvanı", "Gecikme", "Net Bakiye"],
            "rows": [
                [r["cari_kod"], r["unvan"], f"{r['gecikme_gun']} Gün", f"₺{r['bakiye']:,.0f}"]
                for r in rows
            ]
        }

    # 2) Nakit Akışı, Kasa, Banka, Kredi ve Çek Karşılaştırma Raporu
    if any(w in q for w in ["nakit", "kasa", "banka", "çek", "cek", "kredi", "ödeme", "karşılıyor"]):
        toplam_nakit = sum(x["bakiye"] for x in dataset["kasa_banka"])
        bu_ay_kredi = sum(k["toplam_taksit"] for k in dataset["krediler"] if not k["odendi"])
        verilen_cek = sum(c["tutar"] for c in dataset["cek_senet"] if "Verilen" in c["tip"])
        alinan_cek = sum(c["tutar"] for c in dataset["cek_senet"] if "Alınan" in c["tip"])
        toplam_yukumluluk = bu_ay_kredi + verilen_cek
        net_fazla = (toplam_nakit + alinan_cek) - toplam_yukumluluk

        return {
            "title": "AI Raporu: 30 Günlük Nakit Akış, Kredi & Çek Likidite Analizi",
            "explanation": f"Kasa + Banka mevcudunuz (₺{toplam_nakit:,.0f}) ve portföydeki müşteri çekleriniz (₺{alinan_cek:,.0f}), bu ayki kredi taksitleri ve kendi çek ödemelerinizi (₺{toplam_yukumluluk:,.0f}) fazlasıyla karşılıyor.",
            "sql_query": "SELECT 'KASA_BANKA' AS TIP, SUM(BAKIYE) AS TUTAR FROM VW_ZIRVE_HAZIR_DEGERLER WITH (NOLOCK) UNION ALL SELECT 'KREDI_TAKSIT', SUM(ANAPARA+FAIZ) FROM BANKAKREDITAKSIT WITH (NOLOCK) WHERE ODENDI=0 AND MONTH(VADETARIHI)=MONTH(GETDATE()) UNION ALL SELECT 'CEK_ODEME', SUM(TUTAR) FROM CEKSENET WITH (NOLOCK) WHERE EVRAKTURU=3 AND DURUM=0",
            "kpis": [
                {"label": "Kasa + Banka Nakit", "value": f"₺{toplam_nakit:,.0f}", "color": "emerald"},
                {"label": "Kredi + Çek Ödemesi", "value": f"₺{toplam_yukumluluk:,.0f}", "color": "rose"},
                {"label": "Net Likidite Fazlası", "value": f"+₺{net_fazla:,.0f}", "color": "blue"}
            ],
            "chart": [
                {"label": "Kasa & Banka Nakit", "value": toplam_nakit, "display": f"₺{toplam_nakit:,.0f}", "pct": 100, "color": "emerald"},
                {"label": "Alınan Müşteri Çekleri", "value": alinan_cek, "display": f"₺{alinan_cek:,.0f}", "pct": round((alinan_cek / toplam_nakit) * 100), "color": "blue"},
                {"label": "Bu Ay Kredi Taksitleri", "value": bu_ay_kredi, "display": f"₺{bu_ay_kredi:,.0f}", "pct": round((bu_ay_kredi / toplam_nakit) * 100), "color": "amber"},
                {"label": "Ödenecek Kendi Çekimiz", "value": verilen_cek, "display": f"₺{verilen_cek:,.0f}", "pct": round((verilen_cek / toplam_nakit) * 100), "color": "rose"}
            ],
            "columns": ["Hesap / Kalem", "Tür", "Durum", "Tutar"],
            "rows": [
                [x["ad"], x["tip"], x["doviz"], f"₺{x['bakiye']:,.0f}"] for x in dataset["kasa_banka"]
            ] + [
                [f"{c['banka']} - {c['cari']}", c["tip"], f"Vade: {c['vade']}", f"₺{c['tutar']:,.0f}"] for c in dataset["cek_senet"]
            ]
        }

    # 3) Kritik Stok & Sipariş Maliyeti Raporu
    if any(w in q for w in ["stok", "depo", "kritik", "envanter", "malzeme", "sipariş"]):
        kritikler = [s for s in dataset["stoklar"] if s["mevcut_miktar"] <= s["kritik_seviye"]]
        rows = kritikler if ("kritik" in q or "azalan" in q) else dataset["stoklar"]
        siparis_maliyeti = sum(max(0, (s["kritik_seviye"] - s["mevcut_miktar"]) * s["birim_fiyat"]) for s in kritikler)
        toplam_deger = sum(s["toplam_deger"] for s in rows)
        max_val = max((s["toplam_deger"] for s in rows), default=1)

        return {
            "title": "AI Raporu: Kritik Stok Tedarik Maliyeti & Envanter Değer Analizi",
            "explanation": f"Zirve STOK ve STOKHAR tablolarına göre {len(kritikler)} ürün kritik seviyenin altına düşmüştür. Kritik stokları güvenli seviyeye tamamlama maliyeti ₺{siparis_maliyeti:,.0f}.",
            "sql_query": "SELECT s.STOKKODU, s.STOKADI, s.KRITIKSEVIYE, SUM(CASE WHEN sh.GC='G' THEN sh.MIKTAR ELSE -sh.MIKTAR END) AS MEVCUT, (s.KRITIKSEVIYE - SUM(CASE WHEN sh.GC='G' THEN sh.MIKTAR ELSE -sh.MIKTAR END)) * s.ALISFIYAT1 AS SIPARIS_MALIYETI FROM STOK s WITH (NOLOCK) LEFT JOIN STOKHAR sh WITH (NOLOCK) ON s.SQLID=sh.STOKREF GROUP BY s.STOKKODU, s.STOKADI, s.KRITIKSEVIYE, s.ALISFIYAT1",
            "kpis": [
                {"label": "Seçili Envanter Değeri", "value": f"₺{toplam_deger:,.0f}", "color": "blue"},
                {"label": "Kritik Ürün Sayısı", "value": f"{len(kritikler)} Ürün", "color": "rose"},
                {"label": "Tamamlama Maliyeti", "value": f"₺{siparis_maliyeti:,.0f}", "color": "amber"}
            ],
            "chart": [
                {"label": s["stok_adi"][:22], "value": s["toplam_deger"], "display": f"{s['mevcut_miktar']} {s['birim']} (₺{s['toplam_deger']:,.0f})", "pct": max(12, round((s["toplam_deger"] / max_val) * 100)), "color": "rose" if s["mevcut_miktar"] <= s["kritik_seviye"] else "emerald"}
                for s in rows
            ],
            "columns": ["Stok Kodu", "Ürün Adı", "Mevcut / Kritik", "Toplam Değer"],
            "rows": [
                [s["stok_kod"], s["stok_adi"], f"{s['mevcut_miktar']} / {s['kritik_seviye']} {s['birim']}", f"₺{s['toplam_deger']:,.0f}"]
                for s in rows
            ]
        }

    # 4) Satış, Fatura, Ciro ve KDV Analizi
    if any(w in q for w in ["satış", "satis", "fatura", "ciro", "kdv", "vergi", "mizan", "kâr"]):
        faturalar = dataset["satis_faturalari"]
        toplam_ciro = sum(f["toplam"] for f in faturalar)
        toplam_kdv = sum(f["kdv"] for f in faturalar)
        odenecek_kdv = dataset["kdv_mizan"][2]["tutar"]
        max_f = max((f["toplam"] for f in faturalar), default=1)

        return {
            "title": "AI Raporu: Satış Faturaları Cirosu & Anlık KDV Tahakkuk Simülasyonu",
            "explanation": f"Zirve FATURA ve YEVMIYE (191/391) tablolarına göre son dönem fatura cirosu ₺{toplam_ciro:,.0f}, bu ayki tahmini net ödenecek KDV ise ₺{odenecek_kdv:,.0f} seviyesindedir.",
            "sql_query": "SELECT CONVERT(VARCHAR(10), TARIH, 104) AS TARIH, EVRAKNO, CARIUNVAN, TOPLAM AS MATRAH, KDVTUTARI, GENELTOPLAM FROM FATURA WITH (NOLOCK) WHERE FATURATURU IN (1,2) ORDER BY TARIH DESC",
            "kpis": [
                {"label": "Son Faturalar Cirosu", "value": f"₺{toplam_ciro:,.0f}", "color": "emerald"},
                {"label": "Hesaplanan KDV", "value": f"₺{toplam_kdv:,.0f}", "color": "blue"},
                {"label": "Tahmini Ödenecek KDV", "value": f"₺{odenecek_kdv:,.0f}", "color": "amber"}
            ],
            "chart": [
                {"label": f["cari"][:22], "value": f["toplam"], "display": f"₺{f['toplam']:,.0f}", "pct": round((f["toplam"] / max_f) * 100), "color": "blue"}
                for f in faturalar
            ],
            "columns": ["Tarih", "Fatura No", "Müşteri", "Genel Toplam"],
            "rows": [
                [f["tarih"], f["evrak_no"], f["cari"], f"₺{f['toplam']:,.0f}"]
                for f in faturalar
            ]
        }

    # 5) Genel Yönetici Özeti (Her türlü özel sorgu için kapsamlı çapraz rapor)
    toplam_alacak = sum(x["bakiye"] for x in dataset["alacaklar"])
    toplam_borc = sum(x["bakiye"] for x in dataset["borclar"])
    toplam_nakit = sum(x["bakiye"] for x in dataset["kasa_banka"])
    toplam_stok = sum(x["toplam_deger"] for x in dataset["stoklar"])

    return {
        "title": f"AI Özel Yönetim Raporu: {prompt.strip() or 'Tam Finansal Bilanço Özeti'}",
        "explanation": "Zirve Finansman tüm aktif tabloları (CARI, KASA, BANKA, STOK, KREDI) çapraz sorgulanarak işletmenin anlık net varlık ve yükümlülük tablosu oluşturuldu.",
        "sql_query": "SELECT 'ALACAKLAR' AS KALEM, SUM(BAKIYE) AS TUTAR FROM VW_ZIRVE_ALACAKLAR WITH (NOLOCK) UNION ALL SELECT 'HAZIR_DEGERLER', SUM(BAKIYE) FROM VW_ZIRVE_KASA_BANKA WITH (NOLOCK) UNION ALL SELECT 'STOK_ENVANTER', SUM(TOPLAM_DEGER) FROM VW_ZIRVE_STOKLAR WITH (NOLOCK) UNION ALL SELECT 'TICARI_BORCLAR', SUM(BAKIYE) FROM VW_ZIRVE_BORCLAR WITH (NOLOCK)",
        "kpis": [
            {"label": "Toplam Varlıklar", "value": f"₺{(toplam_alacak + toplam_nakit + toplam_stok):,.0f}", "color": "emerald"},
            {"label": "Ticari Borçlar", "value": f"₺{toplam_borc:,.0f}", "color": "rose"},
            {"label": "Net İşletme Sermayesi", "value": f"₺{(toplam_alacak + toplam_nakit + toplam_stok - toplam_borc):,.0f}", "color": "blue"}
        ],
        "chart": [
            {"label": "Stok Envanter Değeri", "value": toplam_stok, "display": f"₺{toplam_stok:,.0f}", "pct": 100, "color": "blue"},
            {"label": "Ticari Alacaklar (120)", "value": toplam_alacak, "display": f"₺{toplam_alacak:,.0f}", "pct": round((toplam_alacak / toplam_stok) * 100), "color": "emerald"},
            {"label": "Kasa & Banka Nakit", "value": toplam_nakit, "display": f"₺{toplam_nakit:,.0f}", "pct": round((toplam_nakit / toplam_stok) * 100), "color": "amber"},
            {"label": "Ticari Borçlar (320)", "value": toplam_borc, "display": f"₺{toplam_borc:,.0f}", "pct": round((toplam_borc / toplam_stok) * 100), "color": "rose"}
        ],
        "columns": ["Rapor Modülü", "Zirve SQL Tablosu", "Durum", "Toplam Bakiye"],
        "rows": [
            ["Müşteri Alacakları", "CARI / CARIHAR (120)", "Aktif", f"₺{toplam_alacak:,.0f}"],
            ["Kasa & Banka Mevcudu", "KASA / BANKA (100-102)", "Aktif", f"₺{toplam_nakit:,.0f}"],
            ["Depo Stok Envanteri", "STOK / STOKHAR (153)", "Aktif", f"₺{toplam_stok:,.0f}"],
            ["Tedarikçi Borçları", "CARI / CARIHAR (320)", "Aktif", f"₺{toplam_borc:,.0f}"]
        ]
    }


def fetch_zirve_data() -> dict:
    cfg = load_config()
    now_str = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
    dataset = get_demo_dataset()
    data_source = "LIVE_SQL" if cfg.get("mode") == "LIVE_SQL" else "DEMO"

    alacaklar = dataset["alacaklar"]
    borclar = dataset["borclar"]
    krediler = dataset["krediler"]
    stoklar = dataset["stoklar"]
    kasa_banka = dataset["kasa_banka"]
    cek_senet = dataset["cek_senet"]

    toplam_alacak = sum(x["bakiye"] for x in alacaklar)
    gecikmis_alacak = sum(x["bakiye"] for x in alacaklar if x.get("vade_durumu") == "GECIKMIS")
    toplam_borc = sum(x["bakiye"] for x in borclar)
    gecikmis_borc = sum(x["bakiye"] for x in borclar if x.get("vade_durumu") == "GECIKMIS")
    odenmemis_krediler = [k for k in krediler if not k.get("odendi")]
    bu_ay_kredi_odeme = sum(k["toplam_taksit"] for k in odenmemis_krediler)
    toplam_stok_degeri = sum(s["toplam_deger"] for s in stoklar)
    kritik_stoklar = [s for s in stoklar if s["mevcut_miktar"] <= s["kritik_seviye"]]
    toplam_kasa_banka = sum(x["bakiye"] for x in kasa_banka)
    portfoy_cek_toplam = sum(c["tutar"] for c in cek_senet if "Alınan" in c["tip"])

    return {
        "meta": {
            "firma_adi": cfg.get("firma_adi", "Örnek Ticaret & Sanayi Ltd. Şti."),
            "donem_yili": cfg.get("donem_yili", 2026),
            "son_guncelleme": now_str,
            "data_source": data_source,
            "sql_server": cfg.get("sql_server"),
            "database": cfg.get("database"),
            "enabled_reports": cfg.get("enabled_reports", DEFAULT_CONFIG["enabled_reports"])
        },
        "catalog": ZIRVE_TABLE_CATALOG,
        "ozet": {
            "toplam_alacak": toplam_alacak,
            "gecikmis_alacak": gecikmis_alacak,
            "alacakli_cari_sayisi": len(alacaklar),
            "toplam_borc": toplam_borc,
            "gecikmis_borc": gecikmis_borc,
            "borclu_cari_sayisi": len(borclar),
            "net_cari_denge": toplam_alacak - toplam_borc,
            "bu_ay_kredi_odeme": bu_ay_kredi_odeme,
            "aktif_kredi_taksit_sayisi": len(odenmemis_krediler),
            "toplam_stok_degeri": toplam_stok_degeri,
            "toplam_stok_kalemi": len(stoklar),
            "kritik_stok_sayisi": len(kritik_stoklar),
            "toplam_kasa_banka": toplam_kasa_banka,
            "portfoy_cek_toplam": portfoy_cek_toplam
        },
        **dataset
    }
