# -*- coding: utf-8 -*-
"""
ZİRVE FİNANSMAN - SALT OKUNUR (READ-ONLY) MSSQL VERİ KÖPRÜSÜ
============================================================
Bu modül Zirve Finansman SQL Server (MSSQL) veritabanına yalnızca SELECT (okuma)
yetkisiyle bağlanır. Zirve veritabanında hiçbir INSERT/UPDATE/DELETE işlemi yapmaz.

Desteklenen Raporlar:
1. Alacaklarım (Müşteri Cari Bakiyeleri, Vade Yaşlandırma ve Cari Ekstre)
2. Borçlarım (Tedarikçi Cari Bakiyeleri ve Ödeme Planı)
3. Kredi Ödemelerim (Banka Kredi Taksitleri, Anapara/Faiz ve Yaklaşan Ödemeler)
4. Stoklarım (Mevcut Miktar, Kritik Stok Uyarıları ve Envanter Değeri)
"""

import os
import json
from datetime import datetime, timedelta

CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "zirve_config.json")

DEFAULT_CONFIG = {
    "mode": "DEMO",  # "DEMO" veya "LIVE_SQL"
    "sql_server": r"localhost\ZIRVESQL",
    "sql_port": 1433,
    "database": "ZIRVE_FINANSMAN_2026",
    "username": "sa",
    "password": "",
    "use_windows_auth": True,
    "firma_adi": "Örnek Ticaret & Sanayi Ltd. Şti.",
    "donem_yili": 2026,
    # Zirve Finansman özelleştirilebilir SQL sorgu şablonları
    # (Farklı Zirve versiyonlarında tablo/kolon adları buradan kolayca uyarlanabilir)
    "queries": {
        "cariler": """
            SELECT
                c.KOD AS cari_kod,
                c.UNVAN AS unvan,
                c.TELEFON AS telefon,
                c.OZELKOD1 AS grup,
                ISNULL(SUM(CASE WHEN h.BA = 'B' THEN h.TUTAR ELSE 0 END), 0) AS toplam_borc,
                ISNULL(SUM(CASE WHEN h.BA = 'A' THEN h.TUTAR ELSE 0 END), 0) AS toplam_alacak,
                ISNULL(SUM(CASE WHEN h.BA = 'B' THEN h.TUTAR ELSE -h.TUTAR END), 0) AS bakiye,
                MAX(h.TARIH) AS son_islem_tarihi
            FROM CARI c WITH (NOLOCK)
            LEFT JOIN CARIHAR h WITH (NOLOCK) ON c.SQLID = h.CARIREF
            GROUP BY c.KOD, c.UNVAN, c.TELEFON, c.OZELKOD1
            HAVING ABS(ISNULL(SUM(CASE WHEN h.BA = 'B' THEN h.TUTAR ELSE -h.TUTAR END), 0)) > 0.01
            ORDER BY ABS(ISNULL(SUM(CASE WHEN h.BA = 'B' THEN h.TUTAR ELSE -h.TUTAR END), 0)) DESC
        """,
        "cari_hareketler": """
            SELECT TOP 30
                CONVERT(VARCHAR(10), h.TARIH, 120) AS tarih,
                h.EVRAKNO AS evrak_no,
                h.ACIKLAMA AS aciklama,
                h.ISLEMTURU AS islem_turu,
                CASE WHEN h.BA = 'B' THEN h.TUTAR ELSE 0 END AS borc,
                CASE WHEN h.BA = 'A' THEN h.TUTAR ELSE 0 END AS alacak
            FROM CARIHAR h WITH (NOLOCK)
            INNER JOIN CARI c WITH (NOLOCK) ON c.SQLID = h.CARIREF
            WHERE c.KOD = ?
            ORDER BY h.TARIH DESC, h.SQLID DESC
        """,
        "stoklar": """
            SELECT
                s.STOKKODU AS stok_kod,
                s.STOKADI AS stok_adi,
                s.BIRIM AS birim,
                ISNULL(s.KRITIKSEVIYE, 0) AS kritik_seviye,
                ISNULL(s.SATISFIYAT1, 0) AS birim_fiyat,
                ISNULL(SUM(CASE WHEN sh.GC = 'G' THEN sh.MIKTAR ELSE -sh.MIKTAR END), 0) AS mevcut_miktar
            FROM STOK s WITH (NOLOCK)
            LEFT JOIN STOKHAR sh WITH (NOLOCK) ON s.SQLID = sh.STOKREF
            GROUP BY s.STOKKODU, s.STOKADI, s.BIRIM, s.KRITIKSEVIYE, s.SATISFIYAT1
            ORDER BY s.STOKADI ASC
        """,
        "krediler": """
            SELECT
                k.BANKAADI AS banka,
                k.KREDIADI AS kredi_adi,
                k.HESAPNO AS hesap_no,
                t.TAKSITNO AS taksit_no,
                CONVERT(VARCHAR(10), t.VADETARIHI, 120) AS vade_tarihi,
                t.ANAPARA AS anapara,
                t.FAIZ AS faiz,
                t.VERGI AS bsmv_kkdf,
                (t.ANAPARA + t.FAIZ + ISNULL(t.VERGI, 0)) AS toplam_taksit,
                t.ODENDI AS odendi
            FROM BANKAKREDI k WITH (NOLOCK)
            INNER JOIN BANKAKREDITAKSIT t WITH (NOLOCK) ON k.SQLID = t.KREDIREF
            ORDER BY t.VADETARIHI ASC
        """
    }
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
    for k in ["mode", "sql_server", "sql_port", "database", "username", "password", "use_windows_auth", "firma_adi", "donem_yili"]:
        if k in new_cfg:
            cfg[k] = new_cfg[k]
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
    return cfg


def test_sql_connection(cfg: dict = None) -> dict:
    """
    Zirve MSSQL bağlantısını test eder ve mevcut Zirve veritabanlarını listeler.
    """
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
        uid = cfg.get("username", "sa")
        pwd = cfg.get("password", "")
        conn_str = f"DRIVER={{{driver}}};SERVER={server};DATABASE={database};UID={uid};PWD={pwd};ApplicationIntent=ReadOnly;"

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
    """
    Zirve Finansman gerçek veri yapısına birebir uyumlu zengin demo veri seti.
    """
    now = datetime.now()

    alacaklar = [
        {
            "cari_kod": "120.01.001",
            "unvan": "Anadolu Yapı Market San. ve Tic. A.Ş.",
            "telefon": "05324102030",
            "grup": "Kurumsal Müşteri",
            "toplam_borc": 845000.00,
            "toplam_alacak": 360000.00,
            "bakiye": 485000.00,
            "vade_durumu": "GECIKMIS",
            "gecikme_gun": 14,
            "vade_tarihi": (now - timedelta(days=14)).strftime("%Y-%m-%d"),
            "son_islem_tarihi": (now - timedelta(days=3)).strftime("%Y-%m-%d"),
            "hareketler": [
                {"tarih": (now - timedelta(days=3)).strftime("%Y-%m-%d"), "evrak_no": "FAT-20260412", "islem_turu": "Satış Faturası", "aciklama": "Toptan Malzeme Satışı", "borc": 185000.0, "alacak": 0.0},
                {"tarih": (now - timedelta(days=11)).strftime("%Y-%m-%d"), "evrak_no": "BNK-00982", "islem_turu": "Banka Havalesi", "aciklama": "Kısmi Cari Tahsilat", "borc": 0.0, "alacak": 120000.0},
                {"tarih": (now - timedelta(days=25)).strftime("%Y-%m-%d"), "evrak_no": "FAT-20260355", "islem_turu": "Satış Faturası", "aciklama": "Proje Sevkiyatı #2", "borc": 420000.0, "alacak": 0.0},
            ]
        },
        {
            "cari_kod": "120.01.004",
            "unvan": "Marmara Lojistik ve Depolama Ltd. Şti.",
            "telefon": "05335554433",
            "grup": "Bölge Bayi",
            "toplam_borc": 520000.00,
            "toplam_alacak": 205000.00,
            "bakiye": 315000.00,
            "vade_durumu": "YAKIN",
            "gecikme_gun": 0,
            "vade_tarihi": (now + timedelta(days=4)).strftime("%Y-%m-%d"),
            "son_islem_tarihi": (now - timedelta(days=1)).strftime("%Y-%m-%d"),
            "hareketler": [
                {"tarih": (now - timedelta(days=1)).strftime("%Y-%m-%d"), "evrak_no": "FAT-20260428", "islem_turu": "Satış Faturası", "aciklama": "Aylık Sevkiyat Faturası", "borc": 215000.0, "alacak": 0.0},
                {"tarih": (now - timedelta(days=15)).strftime("%Y-%m-%d"), "evrak_no": "CEK-8821", "islem_turu": "Müşteri Çeki", "aciklama": "30 Gün Vadeli Çek Tahsilatı", "borc": 0.0, "alacak": 205000.0},
            ]
        },
        {
            "cari_kod": "120.01.009",
            "unvan": "Özdemir Mühendislik Elektrik Taahhüt",
            "telefon": "05426667788",
            "grup": "Taahhüt",
            "toplam_borc": 390000.00,
            "toplam_alacak": 115000.00,
            "bakiye": 275000.00,
            "vade_durumu": "GECIKMIS",
            "gecikme_gun": 7,
            "vade_tarihi": (now - timedelta(days=7)).strftime("%Y-%m-%d"),
            "son_islem_tarihi": (now - timedelta(days=7)).strftime("%Y-%m-%d"),
            "hareketler": [
                {"tarih": (now - timedelta(days=7)).strftime("%Y-%m-%d"), "evrak_no": "FAT-20260399", "islem_turu": "Satış Faturası", "aciklama": "Pano & Kablo Grubu Satışı", "borc": 275000.0, "alacak": 0.0},
            ]
        },
        {
            "cari_kod": "120.01.015",
            "unvan": "Kuzey Yıldızı Gıda & Ambalaj Paz. A.Ş.",
            "telefon": "05309112233",
            "grup": "Kurumsal Müşteri",
            "toplam_borc": 260000.00,
            "toplam_alacak": 72000.00,
            "bakiye": 188000.00,
            "vade_durumu": "NORMAL",
            "gecikme_gun": 0,
            "vade_tarihi": (now + timedelta(days=18)).strftime("%Y-%m-%d"),
            "son_islem_tarihi": (now - timedelta(days=2)).strftime("%Y-%m-%d"),
            "hareketler": [
                {"tarih": (now - timedelta(days=2)).strftime("%Y-%m-%d"), "evrak_no": "FAT-20260425", "islem_turu": "Satış Faturası", "aciklama": "Endüstriyel Streç & Koli", "borc": 188000.0, "alacak": 0.0},
            ]
        },
        {
            "cari_kod": "120.01.022",
            "unvan": "Ege Teknik Hırdavat Ticaret",
            "telefon": "05358889900",
            "grup": "Bayi",
            "toplam_borc": 149500.00,
            "toplam_alacak": 25000.00,
            "bakiye": 124500.00,
            "vade_durumu": "YAKIN",
            "gecikme_gun": 0,
            "vade_tarihi": (now + timedelta(days=2)).strftime("%Y-%m-%d"),
            "son_islem_tarihi": (now - timedelta(days=5)).strftime("%Y-%m-%d"),
            "hareketler": [
                {"tarih": (now - timedelta(days=5)).strftime("%Y-%m-%d"), "evrak_no": "FAT-20260405", "islem_turu": "Satış Faturası", "aciklama": "El Aletleri Sevkiyatı", "borc": 124500.0, "alacak": 0.0},
            ]
        },
        {
            "cari_kod": "120.01.031",
            "unvan": "Başkent Otomotiv Yedek Parça Ltd.",
            "telefon": "05443332211",
            "grup": "Perakende",
            "toplam_borc": 98000.00,
            "toplam_alacak": 15500.00,
            "bakiye": 82500.00,
            "vade_durumu": "NORMAL",
            "gecikme_gun": 0,
            "vade_tarihi": (now + timedelta(days=21)).strftime("%Y-%m-%d"),
            "son_islem_tarihi": (now - timedelta(days=4)).strftime("%Y-%m-%d"),
            "hareketler": []
        }
    ]

    borclar = [
        {
            "cari_kod": "320.01.001",
            "unvan": "Erciyes Çelik & Profil Üretim A.Ş.",
            "telefon": "03523210000",
            "grup": "Ana Tedarikçi",
            "toplam_borc": 210000.00,
            "toplam_alacak": 630000.00,
            "bakiye": 420000.00,
            "vade_durumu": "YAKIN",
            "gecikme_gun": 0,
            "vade_tarihi": (now + timedelta(days=3)).strftime("%Y-%m-%d"),
            "son_islem_tarihi": (now - timedelta(days=4)).strftime("%Y-%m-%d"),
            "hareketler": [
                {"tarih": (now - timedelta(days=4)).strftime("%Y-%m-%d"), "evrak_no": "ALIS-9921", "islem_turu": "Alış Faturası", "aciklama": "Hammadde & Profil Alımı", "borc": 0.0, "alacak": 320000.0},
                {"tarih": (now - timedelta(days=12)).strftime("%Y-%m-%d"), "evrak_no": "EFT-4402", "islem_turu": "Banka EFT", "aciklama": "Cari Hesap Ödemesi", "borc": 210000.0, "alacak": 0.0},
            ]
        },
        {
            "cari_kod": "320.01.007",
            "unvan": "Global Kimya ve Polimer İthalat Ltd.",
            "telefon": "02124445566",
            "grup": "İthalat Tedarikçi",
            "toplam_borc": 95000.00,
            "toplam_alacak": 335000.00,
            "bakiye": 240000.00,
            "vade_durumu": "GECIKMIS",
            "gecikme_gun": 5,
            "vade_tarihi": (now - timedelta(days=5)).strftime("%Y-%m-%d"),
            "son_islem_tarihi": (now - timedelta(days=8)).strftime("%Y-%m-%d"),
            "hareketler": [
                {"tarih": (now - timedelta(days=8)).strftime("%Y-%m-%d"), "evrak_no": "ALIS-9840", "islem_turu": "Alış Faturası", "aciklama": "Polimer Granül Sevkiyatı", "borc": 0.0, "alacak": 240000.0},
            ]
        },
        {
            "cari_kod": "320.01.012",
            "unvan": "Boğaziçi Enerji ve Akaryakıt Dağıtım",
            "telefon": "02163334455",
            "grup": "Hizmet / Enerji",
            "toplam_borc": 40000.00,
            "toplam_alacak": 158000.00,
            "bakiye": 118000.00,
            "vade_durumu": "NORMAL",
            "gecikme_gun": 0,
            "vade_tarihi": (now + timedelta(days=12)).strftime("%Y-%m-%d"),
            "son_islem_tarihi": (now - timedelta(days=2)).strftime("%Y-%m-%d"),
            "hareketler": []
        },
        {
            "cari_kod": "320.01.019",
            "unvan": "Delta Makina Yedek Parça Sanayi",
            "telefon": "02242223344",
            "grup": "Yedek Parça",
            "toplam_borc": 35000.00,
            "toplam_alacak": 109000.00,
            "bakiye": 74000.00,
            "vade_durumu": "NORMAL",
            "gecikme_gun": 0,
            "vade_tarihi": (now + timedelta(days=20)).strftime("%Y-%m-%d"),
            "son_islem_tarihi": (now - timedelta(days=6)).strftime("%Y-%m-%d"),
            "hareketler": []
        }
    ]

    krediler = [
        {
            "id": "KRD-01",
            "banka": "Garanti BBVA",
            "kredi_adi": "Ticari İşletme Kredisi (36 Ay)",
            "hesap_no": "300.01.001",
            "taksit_no": "14 / 36",
            "vade_tarihi": (now + timedelta(days=2)).strftime("%Y-%m-%d"),
            "kalan_gun": 2,
            "anapara": 68500.00,
            "faiz": 24200.00,
            "bsmv_kkdf": 1210.00,
            "toplam_taksit": 93910.00,
            "kalan_toplam_risk": 1480000.00,
            "durum": "YAKLASIYOR",
            "odendi": False
        },
        {
            "id": "KRD-02",
            "banka": "Türkiye İş Bankası",
            "kredi_adi": "Makine & Ekipman Yatırım Kredisi",
            "hesap_no": "300.01.002",
            "taksit_no": "8 / 24",
            "vade_tarihi": (now + timedelta(days=9)).strftime("%Y-%m-%d"),
            "kalan_gun": 9,
            "anapara": 82000.00,
            "faiz": 29500.00,
            "bsmv_kkdf": 1475.00,
            "toplam_taksit": 112975.00,
            "kalan_toplam_risk": 1312000.00,
            "durum": "BU_AY",
            "odendi": False
        },
        {
            "id": "KRD-03",
            "banka": "Ziraat Bankası",
            "kredi_adi": "KGF Destekli KOBİ Finansman",
            "hesap_no": "300.01.003",
            "taksit_no": "19 / 24",
            "vade_tarihi": (now + timedelta(days=17)).strftime("%Y-%m-%d"),
            "kalan_gun": 17,
            "anapara": 54000.00,
            "faiz": 14800.00,
            "bsmv_kkdf": 740.00,
            "toplam_taksit": 69540.00,
            "kalan_toplam_risk": 324000.00,
            "durum": "BU_AY",
            "odendi": False
        },
        {
            "id": "KRD-04",
            "banka": "Akbank",
            "kredi_adi": "Ticari Taşıt Kredisi (Ford Transit)",
            "hesap_no": "300.01.004",
            "taksit_no": "11 / 18",
            "vade_tarihi": (now - timedelta(days=6)).strftime("%Y-%m-%d"),
            "kalan_gun": -6,
            "anapara": 36000.00,
            "faiz": 11200.00,
            "bsmv_kkdf": 560.00,
            "toplam_taksit": 47760.00,
            "kalan_toplam_risk": 252000.00,
            "durum": "ODENDI",
            "odendi": True
        },
        {
            "id": "KRD-05",
            "banka": "Garanti BBVA",
            "kredi_adi": "Ticari İşletme Kredisi (36 Ay)",
            "hesap_no": "300.01.001",
            "taksit_no": "15 / 36",
            "vade_tarihi": (now + timedelta(days=32)).strftime("%Y-%m-%d"),
            "kalan_gun": 32,
            "anapara": 70100.00,
            "faiz": 22600.00,
            "bsmv_kkdf": 1130.00,
            "toplam_taksit": 93830.00,
            "kalan_toplam_risk": 1410000.00,
            "durum": "GELECEK_AY",
            "odendi": False
        }
    ]

    stoklar = [
        {
            "stok_kod": "STK-1001",
            "stok_adi": "Galvaniz Çelik Profil 40x60x2mm (6mt)",
            "kategori": "Metal & Profil",
            "birim": "Adet",
            "mevcut_miktar": 42,
            "kritik_seviye": 100,
            "birim_fiyat": 1450.00,
            "toplam_deger": 42 * 1450.00,
            "son_hareket": "Çıkış (-80 Adet) - 2 gün önce"
        },
        {
            "stok_kod": "STK-1002",
            "stok_adi": "Endüstriyel Bakır Kablo NYY 4x16 mm²",
            "kategori": "Elektrik",
            "birim": "Metre",
            "mevcut_miktar": 1850,
            "kritik_seviye": 500,
            "birim_fiyat": 340.00,
            "toplam_deger": 1850 * 340.00,
            "son_hareket": "Giriş (+500 Metre) - 4 gün önce"
        },
        {
            "stok_kod": "STK-1003",
            "stok_adi": "Schneider Otomatik Sigorta 3x63A C Tipi",
            "kategori": "Elektrik",
            "birim": "Adet",
            "mevcut_miktar": 18,
            "kritik_seviye": 50,
            "birim_fiyat": 1280.00,
            "toplam_deger": 18 * 1280.00,
            "son_hareket": "Çıkış (-32 Adet) - Dün"
        },
        {
            "stok_kod": "STK-1004",
            "stok_adi": "Poliüretan İzolasyon Köpüğü 750ml (Koli)",
            "kategori": "Yapı Kimyasalları",
            "birim": "Koli",
            "mevcut_miktar": 240,
            "kritik_seviye": 80,
            "birim_fiyat": 2150.00,
            "toplam_deger": 240 * 2150.00,
            "son_hareket": "Çıkış (-15 Koli) - Bugün"
        },
        {
            "stok_kod": "STK-1005",
            "stok_adi": "Paslanmaz Çelik Civata M12x50 A2 (Paket)",
            "kategori": "Bağlantı Elemanı",
            "birim": "Paket",
            "mevcut_miktar": 12,
            "kritik_seviye": 40,
            "birim_fiyat": 890.00,
            "toplam_deger": 12 * 890.00,
            "son_hareket": "Çıkış (-20 Paket) - 3 gün önce"
        },
        {
            "stok_kod": "STK-1006",
            "stok_adi": "EPDM Kauçuk Sızdırmazlık Contası Rulo",
            "kategori": "Yalıtım",
            "birim": "Rulo",
            "mevcut_miktar": 310,
            "kritik_seviye": 75,
            "birim_fiyat": 1680.00,
            "toplam_deger": 310 * 1680.00,
            "son_hareket": "Giriş (+100 Rulo) - Geçen hafta"
        },
        {
            "stok_kod": "STK-1007",
            "stok_adi": "Hidrolik Pres Yağı ISO VG 46 (200 Lt Varil)",
            "kategori": "Madeni Yağ",
            "birim": "Varil",
            "mevcut_miktar": 38,
            "kritik_seviye": 15,
            "birim_fiyat": 14800.00,
            "toplam_deger": 38 * 14800.00,
            "son_hareket": "Çıkış (-2 Varil) - 5 gün önce"
        }
    ]

    return {
        "alacaklar": alacaklar,
        "borclar": borclar,
        "krediler": krediler,
        "stoklar": stoklar
    }


def fetch_zirve_data() -> dict:
    """
    Aktif moda göre (LIVE_SQL veya DEMO) Zirve Finansman rapor verilerini döndürür.
    Eğer LIVE_SQL seçiliyse ve bağlantı kurulursa gerçek MSSQL verilerini çeker.
    """
    cfg = load_config()
    now_str = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
    data_source = "DEMO"
    sql_error = None

    dataset = None

    if cfg.get("mode") == "LIVE_SQL":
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

            conn = pyodbc.connect(conn_str, timeout=5, readonly=True)
            cursor = conn.cursor()

            # 1) Cariler (Alacaklar ve Borçlar)
            alacaklar = []
            borclar = []
            cursor.execute(cfg["queries"]["cariler"])
            for r in cursor.fetchall():
                bakiye = float(r.bakiye or 0)
                item = {
                    "cari_kod": str(r.cari_kod or ""),
                    "unvan": str(r.unvan or ""),
                    "telefon": str(r.telefon or ""),
                    "grup": str(r.grup or "Genel"),
                    "toplam_borc": float(r.toplam_borc or 0),
                    "toplam_alacak": float(r.toplam_alacak or 0),
                    "bakiye": abs(bakiye),
                    "vade_durumu": "NORMAL",
                    "gecikme_gun": 0,
                    "vade_tarihi": str(r.son_islem_tarihi or "")[:10],
                    "son_islem_tarihi": str(r.son_islem_tarihi or "")[:10],
                    "hareketler": []
                }
                if bakiye > 0:
                    alacaklar.append(item)
                elif bakiye < 0:
                    borclar.append(item)

            # 2) Stoklar
            stoklar = []
            cursor.execute(cfg["queries"]["stoklar"])
            for r in cursor.fetchall():
                miktar = float(r.mevcut_miktar or 0)
                fiyat = float(r.birim_fiyat or 0)
                stoklar.append({
                    "stok_kod": str(r.stok_kod or ""),
                    "stok_adi": str(r.stok_adi or ""),
                    "kategori": "Genel Stok",
                    "birim": str(r.birim or "Adet"),
                    "mevcut_miktar": miktar,
                    "kritik_seviye": float(r.kritik_seviye or 0),
                    "birim_fiyat": fiyat,
                    "toplam_deger": miktar * fiyat,
                    "son_hareket": "Zirve SQL Canlı Veri"
                })

            # 3) Krediler
            krediler = []
            try:
                cursor.execute(cfg["queries"]["krediler"])
                for idx, r in enumerate(cursor.fetchall(), 1):
                    odendi = bool(r.odendi)
                    krediler.append({
                        "id": f"KRD-{idx:02d}",
                        "banka": str(r.banka or "Banka"),
                        "kredi_adi": str(r.kredi_adi or "Ticari Kredi"),
                        "hesap_no": str(r.hesap_no or "300.01"),
                        "taksit_no": str(r.taksit_no or "1"),
                        "vade_tarihi": str(r.vade_tarihi or ""),
                        "kalan_gun": 0,
                        "anapara": float(r.anapara or 0),
                        "faiz": float(r.faiz or 0),
                        "bsmv_kkdf": float(r.bsmv_kkdf or 0),
                        "toplam_taksit": float(r.toplam_taksit or 0),
                        "kalan_toplam_risk": float(r.toplam_taksit or 0),
                        "durum": "ODENDI" if odendi else "BU_AY",
                        "odendi": odendi
                    })
            except Exception:
                # Kredi tablosu opsiyonel veya farklı isimdeyse boş döner
                pass

            conn.close()
            dataset = {
                "alacaklar": alacaklar,
                "borclar": borclar,
                "krediler": krediler,
                "stoklar": stoklar
            }
            data_source = "LIVE_SQL"
        except Exception as e:
            sql_error = str(e)
            dataset = get_demo_dataset()
            data_source = "DEMO_FALLBACK"
    else:
        dataset = get_demo_dataset()

    # Özet KPI Hesaplamaları
    alacaklar = dataset["alacaklar"]
    borclar = dataset["borclar"]
    krediler = dataset["krediler"]
    stoklar = dataset["stoklar"]

    toplam_alacak = sum(x["bakiye"] for x in alacaklar)
    gecikmis_alacak = sum(x["bakiye"] for x in alacaklar if x.get("vade_durumu") == "GECIKMIS")

    toplam_borc = sum(x["bakiye"] for x in borclar)
    gecikmis_borc = sum(x["bakiye"] for x in borclar if x.get("vade_durumu") == "GECIKMIS")

    odenmemis_krediler = [k for k in krediler if not k.get("odendi")]
    bu_ay_kredi_odeme = sum(k["toplam_taksit"] for k in odenmemis_krediler if k.get("durum") in ("YAKLASIYOR", "BU_AY"))
    en_yakin_kredi = odenmemis_krediler[0] if odenmemis_krediler else None

    toplam_stok_degeri = sum(s["toplam_deger"] for s in stoklar)
    kritik_stoklar = [s for s in stoklar if s["mevcut_miktar"] <= s["kritik_seviye"]]

    return {
        "meta": {
            "firma_adi": cfg.get("firma_adi", "Örnek Ticaret & Sanayi Ltd. Şti."),
            "donem_yili": cfg.get("donem_yili", 2026),
            "son_guncelleme": now_str,
            "data_source": data_source,
            "sql_server": cfg.get("sql_server"),
            "database": cfg.get("database"),
            "sql_error": sql_error
        },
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
            "en_yakin_kredi": en_yakin_kredi,
            "toplam_stok_degeri": toplam_stok_degeri,
            "toplam_stok_kalemi": len(stoklar),
            "kritik_stok_sayisi": len(kritik_stoklar)
        },
        "alacaklar": alacaklar,
        "borclar": borclar,
        "krediler": krediler,
        "stoklar": stoklar
    }
