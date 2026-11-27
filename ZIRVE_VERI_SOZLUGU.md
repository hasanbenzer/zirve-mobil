# ZİRVE FİNANSMAN MERKEZİ VERİ SÖZLÜĞÜ VE SQL ŞEMA MİMARİSİ

> **ÖNEMLİ TEKNİK BİLDİRİM:** Bu belge Zirve Finansman SQL Server (`ZIRVESQL`) veritabanının referans veri sözlüğüdür. Zirve'nin kurulu olduğu bilgisayarda `Zirve_SQL_Sema_Kesif.bat` (`zirve_schema_discovery.py`) çalıştırıldığında, bu belge ve `zirve_discovered_schema.json` dosyası gerçek veritabanındaki `sys.tables`, `INFORMATION_SCHEMA.COLUMNS`, `sys.key_constraints` ve `sys.foreign_keys` kataloglarından **%100 Salt-Okunur (`ApplicationIntent=ReadOnly`)** olarak otomatik güncellenir.

## 1. Çoklu Firma ve Dönem Veritabanı Yapısı
- **`ZIRVEGENEL`**: Zirve'de tanımlı tüm firmaların kısa kodlarını, ticari ünvanlarını, vergi numaralarını ve mali yıl dönemlerini tutan ana indeks veritabanıdır.
- **`[FIRMA_KODU]_[YIL]`** (Örn: `ZRV_ANADOLU_2026`): Her firmanın ilgili mali yıla ait muhasebe ve finans hareketlerini tutan veritabanıdır.

## 2. Ana Modül Tabloları, Primary Key (PK) ve Foreign Key (FK) İlişkileri

| Tablo Adı | Modül | Primary Key (PK) | İlişkili Tablo / Foreign Key (FK / Referans) | Açıklama ve Hesaplama Mantığı |
|---|---|---|---|---|
| `CARI` | Cari Hesap | `SQLID` (veya `KOD`) | - | Müşteri (120) ve Tedarikçi (320) ana kartları (`KOD`, `UNVAN`, `VERGINO`, `SEHIR`, `TELEFON`, `OZELKOD1`). |
| `CARIHAR` | Cari Hareket | `SQLID` | `CARIREF -> CARI.SQLID` | Cari hesap borç/alacak hareketleri (`TARIH`, `VADETARIHI`, `EVRAKNO`, `ISLEMTURU`, `BA`, `TUTAR`). Net Bakiye = `SUM(CASE WHEN BA='B' THEN TUTAR ELSE -TUTAR END)`. |
| `HESAPPLANI` | Muhasebe | `KOD` | - | Tek Düzen Hesap Planı (`100`..`799`). Kebir ve alt hesap tanımları. |
| `YEVMIYE` | Muhasebe Fişleri | `SQLID` | `HESAPKODU -> HESAPPLANI.KOD` | Mahsup, Tahsil ve Tediye fiş satırları (`FISNO`, `FISTARIHI`, `HESAPKODU`, `ACIKLAMA`, `BORC`, `ALACAK`). Mizan, Bilanço, Gelir Tablosu ve Muavin Defterin ana kaynağıdır. |
| `KASA` / `KASAHAR` | Kasa | `SQLID` | `KASAREF -> KASA.SQLID` | TL ve Döviz nakit kasaları. Giriş/Çıkış (`GC = 'G'` / `'C'`) üzerinden anlık nakit bakiye hesaplanır. |
| `BANKA` / `BANKAHAR` | Banka | `SQLID` | `BANKAREF -> BANKA.SQLID` | Banka mevduat ve POS hesapları (`102`) ile günlük giriş/çıkış hareketleri. |
| `BANKAKREDI` / `BANKAKREDITAKSIT` | Kredi | `SQLID` | `KREDIREF -> BANKAKREDI.SQLID` | Banka kredi sözleşmeleri (`300`) ve taksit ödeme planları (`VADETARIHI`, `ANAPARA`, `FAIZ`, `VERGI`, `ODENDI`). |
| `CEKSENET` / `CEKSENETHAR` | Çek & Senet | `SQLID` | `CARIREF -> CARI.SQLID` | Müşteri çek/senetleri (`101`) ve kendi verdiğimiz firma çekleri (`103`). Durumları: Portföyde, Bankada Tahsilde, Ciroda, Tahsil Edildi, Ödenecek. |
| `FATURA` / `FATURAHAR` | Fatura | `SQLID` | `CARIREF -> CARI.SQLID`, `STOKREF -> STOK.SQLID` | Satış ve alış faturaları başlık ve satır kalemleri (`EVRAKNO`, `TARIH`, `MATRAH`, `KDVTUTARI`, `GENELTOPLAM`). |
| `STOK` / `STOKHAR` | Stok & Depo | `SQLID` | `STOKREF -> STOK.SQLID` | Stok kartları (`153`) ve depo giriş/çıkış miktar hareketleri (`GC = 'G'` / `'C'`, `MIKTAR`, `KRITIKSEVIYE`, `ALISFIYAT1`, `SATISFIYAT1`). |

## 3. Birden Fazla Tabloda Bulunan Ortak Alanlar (Cross-Module Keys)
- **`CARIREF` / `CARIKOD`**: `CARI`, `CARIHAR`, `FATURA`, `CEKSENET`, `SIPARIS`, `IRSALIYE` tablolarını birbirine bağlar.
- **`EVRAKNO` / `BELGENO`**: Fatura, Cari Hareket, Çek Bordrosu ve Yevmiye Fişi arasındaki belge izini sağlar.
- **`HESAPKODU`**: Ticari modüllerin (Cari, Kasa, Banka, Fatura, Stok) Genel Muhasebe (`YEVMIYE` / `HESAPPLANI`) entegrasyon anahtarıdır.
