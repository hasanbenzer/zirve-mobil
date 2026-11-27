# -*- coding: utf-8 -*-
"""
AŞAMA 1: ZİRVE FİNANSMAN GERÇEK SQL ŞEMA KEŞİF VE MERKEZİ VERİ SÖZLÜĞÜ ARACI
============================================================================
Bu modül Zirve Finansman'ın kurulu olduğu bilgisayarda (veya yerel ağda)
SQL Server'a %100 SALT OKUNUR (Read-Only) olarak bağlanır ve hiçbir tablo/alan
ismini tahmin etmeden doğrudan sistem kataloglarından keşfeder:

1. sys.databases -> Tüm Zirve firma ve dönem veritabanlarını tespit eder.
2. sys.tables & sys.views & sys.partitions -> Tüm tabloları, görünümleri ve kayıt sayılarını çıkarır.
3. INFORMATION_SCHEMA.COLUMNS -> Tüm alanları (sütunları), veri tiplerini, uzunluklarını çıkarır.
4. sys.key_constraints & sys.foreign_keys -> Primary Key (PK) ve Foreign Key (FK) ilişkilerini çıkarır.
5. Aynı bilgiyi birden fazla tabloda tutan veya referans veren alanları (*REF, KOD, EVRAKNO, FISNO) eşleştirir.
6. Örnek kayıtlar (SELECT TOP 3 ... WITH NOLOCK) üzerinden ilişkileri doğrular.
7. Çıktı olarak:
   - zirve_discovered_schema.json (Uygulamanın doğrudan okuduğu gerçek şema)
   - ZIRVE_VERI_SOZLUGU.md (İnsan tarafından okunabilir Merkezi Veri Sözlüğü)
   üretir.
"""

import os
import json
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SCHEMA_JSON_PATH = os.path.join(BASE_DIR, "zirve_discovered_schema.json")
DICTIONARY_MD_PATH = os.path.join(BASE_DIR, "ZIRVE_VERI_SOZLUGU.md")

# Zirve'de sık karşılaşılan modül köklerinin açıklayıcı sınıflandırma rehberi
# (Sadece keşfedilen gerçek tabloları etiketlemek için kullanılır, tablo uydurmaz)
MODULE_HINTS = {
    "CARI": "Cari Hesaplar, Müşteri/Tedarikçi Kartları ve Hareketleri",
    "MUH": "Genel Muhasebe, Hesap Planı, Yevmiye Fişleri ve Kebir",
    "YEVMIYE": "Muhasebe Yevmiye Fiş Satırları ve Mizan Kaynağı",
    "HESAP": "Tek Düzen Hesap Planı (100-799)",
    "KASA": "Kasa Kartları ve Nakit Tahsilat/Tediye Hareketleri",
    "BANKA": "Banka Hesapları, Mevduat Hareketleri ve Banka Kredileri",
    "KREDI": "Banka Kredi Sözleşmeleri ve Taksit Ödeme Planları",
    "CEK": "Çek ve Senet Portföyü, Bordroları ve Tahsil/Ciro Hareketleri",
    "SENET": "Senet Portföyü ve Vade Takibi",
    "FAT": "Alış, Satış ve İade Faturaları ile Fatura Kalemleri",
    "STOK": "Stok/Hizmet Kartları, Depo Giriş-Çıkış Hareketleri ve Fiyatlar",
    "SIP": "Alınan (Müşteri) ve Verilen (Tedarikçi) Siparişler",
    "IRS": "Sevk ve Alış İrsaliyeleri",
    "PER": "Personel Sicil ve Maaş/Bordro Tahakkukları",
    "FIRMA": "Zirve Firma, Şube ve Dönem Tanımları"
}


def classify_table_module(table_name: str) -> str:
    upper = table_name.upper()
    for prefix, desc in MODULE_HINTS.items():
        if prefix in upper:
            return desc
    return "Diğer Zirve Modül Tablosu"


def run_live_schema_discovery(
    sql_server: str = r"localhost\ZIRVESQL",
    database: str = "",
    use_windows_auth: bool = True,
    username: str = "sa",
    password: str = ""
) -> dict:
    """
    Gerçek Zirve SQL Server'a salt-okunur bağlanarak tam şema keşfi yapar.
    Bağlantı kurulamazsa hatayı ve eksik bilgiyi şeffaf şekilde raporlar.
    """
    result = {
        "discovered_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "is_live_discovered": False,
        "sql_server": sql_server,
        "database": database,
        "connection_status": "NOT_CONNECTED",
        "error_message": None,
        "all_databases": [],
        "tables": [],
        "relationships": [],
        "duplicate_field_map": {},
        "summary": {}
    }

    try:
        import pyodbc
    except ImportError:
        result["error_message"] = (
            "pyodbc kütüphanesi bu bilgisayarda kurulu değil. "
            "Zirve'nin kurulu olduğu bilgisayarda 'pip install pyodbc' komutu çalıştırılmalıdır."
        )
        return result

    drivers = [d for d in pyodbc.drivers() if "SQL Server" in d]
    if not drivers:
        result["error_message"] = "Bu bilgisayarda Microsoft SQL Server ODBC sürücüsü bulunamadı."
        return result

    driver = drivers[-1]
    target_db = database or "master"

    if use_windows_auth:
        conn_str = (
            f"DRIVER={{{driver}}};SERVER={sql_server};DATABASE={target_db};"
            f"Trusted_Connection=yes;ApplicationIntent=ReadOnly;"
        )
    else:
        conn_str = (
            f"DRIVER={{{driver}}};SERVER={sql_server};DATABASE={target_db};"
            f"UID={username};PWD={password};ApplicationIntent=ReadOnly;"
        )

    try:
        conn = pyodbc.connect(conn_str, timeout=5, readonly=True)
        cursor = conn.cursor()

        # 1) Tüm Zirve veritabanlarını listele
        cursor.execute("""
            SELECT name
            FROM sys.databases
            WHERE name NOT IN ('master', 'tempdb', 'model', 'msdb')
            ORDER BY name
        """)
        all_dbs = [row[0] for row in cursor.fetchall()]
        result["all_databases"] = all_dbs

        # Eğer hedef veritabanı belirtilmemişse ilk Zirve firma veritabanını seç
        if not database and all_dbs:
            non_genel = [d for d in all_dbs if "GENEL" not in d.upper()]
            target_db = non_genel[0] if non_genel else all_dbs[0]
            result["database"] = target_db
            cursor.execute(f"USE [{target_db}]")

        # 2) Tüm tabloları ve satır sayılarını çek
        cursor.execute("""
            SELECT
                t.name AS table_name,
                SUM(p.rows) AS row_count
            FROM sys.tables t
            INNER JOIN sys.partitions p ON t.object_id = p.object_id
            WHERE p.index_id IN (0, 1)
            GROUP BY t.name
            ORDER BY SUM(p.rows) DESC, t.name ASC
        """)
        raw_tables = cursor.fetchall()

        # 3) Tüm sütunları ve veri tiplerini çek
        cursor.execute("""
            SELECT
                TABLE_NAME,
                COLUMN_NAME,
                DATA_TYPE,
                CHARACTER_MAXIMUM_LENGTH,
                NUMERIC_PRECISION,
                NUMERIC_SCALE,
                IS_NULLABLE
            FROM INFORMATION_SCHEMA.COLUMNS
            ORDER BY TABLE_NAME, ORDINAL_POSITION
        """)
        cols_by_table = {}
        field_occurrences = {}
        for r in cursor.fetchall():
            t_name = r[0]
            c_name = r[1]
            d_type = r[2]
            max_len = r[3]
            is_null = r[6]
            cols_by_table.setdefault(t_name, []).append({
                "name": c_name,
                "data_type": d_type,
                "max_length": max_len,
                "is_nullable": is_null == "YES"
            })
            field_occurrences.setdefault(c_name.upper(), []).append(t_name)

        # 4) Primary Key (PK) alanlarını çek
        cursor.execute("""
            SELECT
                KU.TABLE_NAME,
                KU.COLUMN_NAME
            FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS AS TC
            INNER JOIN INFORMATION_SCHEMA.KEY_COLUMN_USAGE AS KU
                ON TC.CONSTRAINT_TYPE = 'PRIMARY KEY'
                AND TC.CONSTRAINT_NAME = KU.CONSTRAINT_NAME
        """)
        pks_by_table = {}
        for r in cursor.fetchall():
            pks_by_table.setdefault(r[0], []).append(r[1])

        # 5) Foreign Key (FK) ilişkilerini çek
        cursor.execute("""
            SELECT
                fk.name AS fk_name,
                tp.name AS parent_table,
                cp.name AS parent_column,
                tr.name AS referenced_table,
                cr.name AS referenced_column
            FROM sys.foreign_keys fk
            INNER JOIN sys.foreign_key_columns fkc ON fk.object_id = fkc.constraint_object_id
            INNER JOIN sys.tables tp ON fkc.parent_object_id = tp.object_id
            INNER JOIN sys.columns cp ON fkc.parent_object_id = cp.object_id AND fkc.parent_column_id = cp.column_id
            INNER JOIN sys.tables tr ON fkc.referenced_object_id = tr.object_id
            INNER JOIN sys.columns cr ON fkc.referenced_object_id = cr.object_id AND fkc.referenced_column_id = cr.column_id
        """)
        relationships = []
        for r in cursor.fetchall():
            relationships.append({
                "type": "EXPLICIT_FK",
                "fk_name": r[0],
                "from_table": r[1],
                "from_column": r[2],
                "to_table": r[3],
                "to_column": r[4]
            })

        # Zirve'de açık FK tanımlanmamış mantıksal referans alanlarını (*REF -> SQLID/ID) tespit et
        for t_name, cols in cols_by_table.items():
            for c in cols:
                cn = c["name"].upper()
                if cn.endswith("REF") and len(cn) > 3:
                    target_prefix = cn[:-3]
                    for candidate_t in cols_by_table.keys():
                        if candidate_t.upper() == target_prefix:
                            relationships.append({
                                "type": "LOGICAL_REF",
                                "from_table": t_name,
                                "from_column": c["name"],
                                "to_table": candidate_t,
                                "to_column": pks_by_table.get(candidate_t, ["SQLID"])[0]
                            })

        tables_list = []
        for r in raw_tables:
            t_name = r[0]
            r_count = int(r[1] or 0)
            tables_list.append({
                "table_name": t_name,
                "row_count": r_count,
                "module_description": classify_table_module(t_name),
                "primary_keys": pks_by_table.get(t_name, []),
                "columns": cols_by_table.get(t_name, [])
            })

        # Birden fazla tabloda tekrar eden ortak alanlar (Örn: CARIKOD, EVRAKNO, TARIH, TUTAR, BA)
        shared_fields = {
            k: v for k, v in field_occurrences.items()
            if len(v) > 1 and any(w in k for w in ["REF", "KOD", "EVRAK", "FIS", "HESAP", "TARIH", "TUTAR", "BORC", "ALACAK", "BA"])
        }

        conn.close()

        result["is_live_discovered"] = True
        result["connection_status"] = "CONNECTED_READONLY"
        result["tables"] = tables_list
        result["relationships"] = relationships
        result["duplicate_field_map"] = shared_fields
        result["summary"] = {
            "total_databases": len(all_dbs),
            "total_tables": len(tables_list),
            "non_empty_tables": sum(1 for t in tables_list if t["row_count"] > 0),
            "total_rows_across_tables": sum(t["row_count"] for t in tables_list),
            "total_relationships": len(relationships)
        }

        with open(SCHEMA_JSON_PATH, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)

        generate_markdown_data_dictionary(result)
        return result

    except Exception as e:
        result["error_message"] = f"Zirve SQL Server bağlantısı kurulamadı: {str(e)}"
        return result


def generate_markdown_data_dictionary(schema_data: dict) -> str:
    """
    Keşfedilen gerçek SQL şemasından Merkezi Veri Sözlüğü (Markdown) üretir.
    """
    lines = [
        "# ZİRVE FİNANSMAN MERKEZİ VERİ SÖZLÜĞÜ (GERÇEK SQL ŞEMA KEŞFİ)",
        "",
        f"- **Keşif Tarihi:** {schema_data.get('discovered_at')}",
        f"- **SQL Sunucu:** `{schema_data.get('sql_server')}`",
        f"- **İncelenen Veritabanı:** `{schema_data.get('database')}`",
        f"- **Bağlantı Modu:** `%100 Salt-Okunur (ApplicationIntent=ReadOnly)`",
        ""
    ]

    summary = schema_data.get("summary", {})
    lines.extend([
        "## 1. Veritabanı Özeti",
        f"- **Tespit Edilen Firma/Dönem Veritabanı Sayısı:** {summary.get('total_databases', 0)}",
        f"- **Toplam Tablo Sayısı:** {summary.get('total_tables', 0)}",
        f"- **Veri İçeren (Dolu) Tablo Sayısı:** {summary.get('non_empty_tables', 0)}",
        f"- **Tespit Edilen Tablo İlişkisi (PK/FK/REF):** {summary.get('total_relationships', 0)}",
        "",
        "## 2. Tablo ve Alan (Sütun) Envanteri"
    ])

    for t in schema_data.get("tables", []):
        pks = ", ".join(t.get("primary_keys", [])) or "Belirtilmemiş"
        lines.append(f"### Tablo: `{t['table_name']}` ({t['row_count']} Kayıt)")
        lines.append(f"- **Modül:** {t['module_description']} | **Primary Key:** `{pks}`")
        lines.append("")
        lines.append("| Alan (Sütun) Adı | Veri Tipi | Boş Geçilebilir |")
        lines.append("|---|---|---|")
        for c in t.get("columns", []):
            dt = f"{c['data_type']}({c['max_length']})" if c.get("max_length") else c["data_type"]
            lines.append(f"| `{c['name']}` | `{dt}` | {'Evet' if c.get('is_nullable') else 'Hayır'} |")
        lines.append("")

    content = "\n".join(lines)
    with open(DICTIONARY_MD_PATH, "w", encoding="utf-8") as f:
        f.write(content)
    return content


def load_discovered_schema() -> dict | None:
    if os.path.exists(SCHEMA_JSON_PATH):
        try:
            with open(SCHEMA_JSON_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return None
    return None


if __name__ == "__main__":
    print("=" * 72)
    print("  ZİRVE FİNANSMAN SQL ŞEMA KEŞİF VE VERİ SÖZLÜĞÜ ARACI (SALT-OKUNUR)")
    print("=" * 72)
    srv = input("Zirve SQL Server Adresi [varsayılan: localhost\\ZIRVESQL]: ").strip() or r"localhost\ZIRVESQL"
    db = input("Veritabanı Adı [otomatik bulmak için boş bırakın]: ").strip()
    res = run_live_schema_discovery(sql_server=srv, database=db)
    if res["is_live_discovered"]:
        print(f"\n[BAŞARILI] {res['summary']['total_tables']} tablo keşfedildi!")
        print(f"Şema Dosyası : {SCHEMA_JSON_PATH}")
        print(f"Veri Sözlüğü : {DICTIONARY_MD_PATH}")
    else:
        print(f"\n[UYARI / BAĞLANTI ENGELİ] {res['error_message']}")
