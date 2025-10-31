import sqlite3
import pandas as pd
import datetime

# ----------------------------------------------------------------------
# 0. GENEL TANIMLAMALAR VE VERİTABANI BAĞLANTISI
# ----------------------------------------------------------------------
VT_ADI = 'firin_veri.db'

def get_db_connection():
    """Veritabanı bağlantısını kurar."""
    conn = sqlite3.connect(VT_ADI, check_same_thread=False)
    conn.row_factory = sqlite3.Row 
    return conn

def setup_database():
    """Tüm veritabanı tablolarını oluşturur."""
    conn = get_db_connection()
    imlec = conn.cursor()
    
    tablolar = [
        # Urunler
        """
        CREATE TABLE IF NOT EXISTS Urunler(
            urun_id INTEGER PRIMARY KEY,
            urun_adi TEXT NOT NULL UNIQUE,
            aktif INTEGER DEFAULT 1
        );
        """,
        # Urun_Fiyat_Tarihce
        """
        CREATE TABLE IF NOT EXISTS Urun_Fiyat_Tarihce(
            tarihce_id INTEGER PRIMARY KEY,
            urun_id INTEGER NOT NULL,
            gecerlilik_tarihi TEXT NOT NULL,
            fiyat_kdv_dahil REAL NOT NULL,
            kdv_orani REAL NOT NULL,
            UNIQUE(urun_id, gecerlilik_tarihi),
            FOREIGN KEY(urun_id) REFERENCES Urunler(urun_id)
        );
        """,
        # Subeler
        """
        CREATE TABLE IF NOT EXISTS Subeler(
            sube_id INTEGER PRIMARY KEY,
            sube_adi TEXT NOT NULL UNIQUE,
            adres TEXT,
            vergi_no TEXT,  
            vergi_dairesi TEXT
        );
        """,
        # Gunluk_Sevkiyat
        """
        CREATE TABLE IF NOT EXISTS Gunluk_Sevkiyat(
            sevkiyat_id INTEGER PRIMARY KEY,
            sevkiyat_tarihi TEXT NOT NULL,
            sube_id INTEGER NOT NULL,
            urun_id INTEGER NOT NULL,
            sevk_adet INTEGER NOT NULL,
            kayit_birim_fiyat REAL NOT NULL,
            kayit_kdv_orani REAL NOT NULL,
            FOREIGN KEY(sube_id) REFERENCES Subeler(sube_id),
            FOREIGN KEY(urun_id) REFERENCES Urunler(urun_id)
        );
        """,
        # Sube_Urun_Fiyat (Özel Fiyatlar)
        """
        CREATE TABLE IF NOT EXISTS Sube_Urun_Fiyat(
            fiyat_id INTEGER PRIMARY KEY,
            sube_id INTEGER NOT NULL,
            urun_id INTEGER NOT NULL,
            ozel_fiyat_kdv_dahil REAL NOT NULL,
            ozel_kdv_orani REAL, 
            UNIQUE(sube_id, urun_id),
            FOREIGN KEY(sube_id) REFERENCES Subeler(sube_id),
            FOREIGN KEY(urun_id) REFERENCES Urunler(urun_id) 
        );
        """
    ]
    
    try:
        for sql in tablolar:
            imlec.execute(sql)
        conn.commit()
    except sqlite3.Error as e:
        print(f"Veritabanı kurulum hatası oluştu: {e}")
    finally:
        conn.close()


# ----------------------------------------------------------------------
# 1. FİYAT ÇEKME VE YÖNETİMİ FONKSİYONLARI 
# ----------------------------------------------------------------------

def get_tarihli_fiyat_ve_kdv(urun_id, tarih_str):
    """
    Verilen tarihte geçerli olan, o tarihten önceki en son fiyatı bulur.
    Tarih formatı hatasına karşı koruma eklendi.
    """
    conn = get_db_connection()
    
    #Tarih formatını kontrol etme
    try:
        tarih_obj = datetime.datetime.strptime(tarih_str, '%Y-%m-%d')
        formatted_tarih = tarih_obj.strftime('%Y-%m-%d')
    except ValueError:
        print(f"HATA: get_tarihli_fiyat_ve_kdv -> Geçersiz tarih formatı: {tarih_str}")
        conn.close()
        return 0.0, 0.0
    
    sorgu = """
    SELECT fiyat_kdv_dahil, kdv_orani
    FROM Urun_Fiyat_Tarihce
    WHERE urun_id = ? AND gecerlilik_tarihi <= ?
    ORDER BY gecerlilik_tarihi DESC
    LIMIT 1
    """
    
    fiyat_kaydi = conn.execute(sorgu, (urun_id, formatted_tarih)).fetchone()
    conn.close()
    
    if fiyat_kaydi:
        return fiyat_kaydi['fiyat_kdv_dahil'], fiyat_kaydi['kdv_orani']
    else:
        return 0.0, 0.0

def get_mevcut_genel_fiyat(urun_id):
    """Arayüzde göstermek için en son geçerli olan genel fiyatı çeker."""
    return get_tarihli_fiyat_ve_kdv(urun_id, datetime.date.today().isoformat())

def add_fiyat_tarihce(urun_id, fiyat_kdv_dahil, kdv_orani, tarih_str):
    """Fiyat tarihçesine yeni kayıt ekler veya çakışan kaydı günceller."""
    conn = get_db_connection()
    try:
        conn.execute(
            """
            INSERT INTO Urun_Fiyat_Tarihce (urun_id, gecerlilik_tarihi, fiyat_kdv_dahil, kdv_orani)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(urun_id, gecerlilik_tarihi) DO UPDATE SET 
                fiyat_kdv_dahil = excluded.fiyat_kdv_dahil, 
                kdv_orani = excluded.kdv_orani;
            """,
            (urun_id, tarih_str, fiyat_kdv_dahil, kdv_orani)
        )
        conn.commit()
        return True
    except sqlite3.Error as e:
        print(f"HATA: Fiyat tarihçesi ekleme başarısız: {e}")
        return False
    finally:
        conn.close()

def add_ozel_fiyat(sube_id, urun_id, ozel_fiyat_kdv_dahil, ozel_kdv_orani=None):
    """Şubeye özel fiyatı ekler veya günceller."""
    conn = get_db_connection()
    try:
        conn.execute(
            """
            INSERT INTO Sube_Urun_Fiyat (sube_id, urun_id, ozel_fiyat_kdv_dahil, ozel_kdv_orani)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(sube_id, urun_id) DO UPDATE SET 
                ozel_fiyat_kdv_dahil = excluded.ozel_fiyat_kdv_dahil, 
                ozel_kdv_orani = excluded.ozel_kdv_orani;
            """,
            (sube_id, urun_id, ozel_fiyat_kdv_dahil, ozel_kdv_orani)
        )
        conn.commit()
        return True
    except sqlite3.Error as e:
        print(f"HATA: Özel fiyat ekleme başarısız: {e}")
        return False
    finally:
        conn.close()

def get_fiyat_ve_kdv(sube_id, urun_id, tarih_str):
    """Özel fiyat (varsa) veya tarihe göre genel fiyatı çeker."""
    
    # 2. Tarihe göre genel fiyatı ve KDV'yi çek 
    genel_birim_fiyat, genel_kdv_orani = get_tarihli_fiyat_ve_kdv(urun_id, tarih_str)
    
    # Fiyat bulunamadıysa hemen geri dön
    if genel_birim_fiyat == 0.0 and genel_kdv_orani == 0.0:
        return 0.0, 0.0, "Fiyat Bulunamadı"

    conn = get_db_connection()
    # 1. Şubeye özel fiyatı ve özel KDV oranını çekmeye çalış
    ozel_fiyat_kaydi = conn.execute(
        "SELECT ozel_fiyat_kdv_dahil, ozel_kdv_orani FROM Sube_Urun_Fiyat WHERE sube_id=? AND urun_id=?", 
        (sube_id, urun_id)
    ).fetchone()
    conn.close()
    
    if ozel_fiyat_kaydi:
        fiyat_kdv_dahil = ozel_fiyat_kaydi['ozel_fiyat_kdv_dahil']
        
        # Özel KDV oranı kaydedilmişse onu kullan, yoksa genel KDV'yi kullan
        kdv_orani = ozel_fiyat_kaydi['ozel_kdv_orani'] if ozel_fiyat_kaydi['ozel_kdv_orani'] is not None else genel_kdv_orani
        
        return fiyat_kdv_dahil, kdv_orani, "Özel Fiyat"
    else:
        # Özel fiyat yoksa, tarihi genel fiyat ve KDV'sini kullan
        return genel_birim_fiyat, genel_kdv_orani, "Genel Fiyat"

# ----------------------------------------------------------------------
# 2. CRUD VE VERİ ÇEKME FONKSİYONLARI 
# ----------------------------------------------------------------------

def add_sube(sube_adi, adres, vergi_no, vergi_dairesi):
    conn = get_db_connection()
    try:
        conn.execute("INSERT INTO Subeler (sube_adi, adres, vergi_no, vergi_dairesi) VALUES (?, ?, ?, ?)",
            (sube_adi, adres or None, vergi_no or None, vergi_dairesi or None))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def add_urun(urun_adi):
    """Yeni ürün ekler."""
    conn = get_db_connection()
    try:
        conn.execute("INSERT INTO Urunler (urun_adi) VALUES (?)", (urun_adi,))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def add_sevkiyat(sevkiyat_tarihi, sube_id, urun_id, sevk_adet, birim_fiyat, kdv_orani):
    """Yeni sevkiyat kaydı ekler."""
    conn = get_db_connection()
    try:
        conn.execute(
            """
            INSERT INTO Gunluk_Sevkiyat (sevkiyat_tarihi, sube_id, urun_id, sevk_adet, kayit_birim_fiyat, kayit_kdv_orani) 
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (sevkiyat_tarihi, sube_id, urun_id, sevk_adet, birim_fiyat, kdv_orani)
        )
        conn.commit()
        return True
    except sqlite3.Error as e:
        print(f"HATA: Sevkiyat kaydı başarısız oldu: {e}")
        return False
    finally:
        conn.close()
        
# --- Raporlama Fonksiyonları---

def get_sevkiyat_gecmisi_df():
    """
    Tüm sevkiyat kayıtlarını çeker ve gerekli hesaplamaları ekleyerek 
    Pandas DataFrame olarak döndürür. (Raporlama için güncellendi)
    """
    conn = get_db_connection()
    df = pd.read_sql_query(
        """
        SELECT 
            T1.sevkiyat_tarihi AS Tarih, 
            T2.sube_adi AS Sube, 
            T3.urun_adi AS Urun, 
            T1.sevk_adet AS Adet,
            T1.kayit_birim_fiyat AS Birim_Fiyat,
            T1.kayit_kdv_orani AS KDV_Orani
        FROM Gunluk_Sevkiyat AS T1
        INNER JOIN Subeler AS T2 ON T1.sube_id = T2.sube_id
        INNER JOIN Urunler AS T3 ON T1.urun_id = T3.urun_id
        ORDER BY T1.sevkiyat_tarihi DESC
        """, 
        conn
    )
    conn.close()

    if df.empty:
        return df

    # KRİTİK EKLEME: Hesaplamalar
    df['Toplam Fiyat (KDV Dahil)'] = (df['Adet'] * df['Birim_Fiyat']).round(2)
    df['Toplam Fiyat (KDV Hariç)'] = (df['Toplam Fiyat (KDV Dahil)'] / (1 + df['KDV_Orani'])).round(2)
    df['KDV Tutarı'] = (df['Toplam Fiyat (KDV Dahil)'] - df['Toplam Fiyat (KDV Hariç)']).round(2)
    
    # Tarih formatı düzenlemesi 
    df['Tarih (Gösterim)'] = pd.to_datetime(df['Tarih']).dt.strftime('%d.%m.%Y')
    
    # Fazla sütunları temizle
    df = df.drop(columns=['Birim_Fiyat', 'KDV_Orani'])
    
    return df
    
# --- API Uyumlu Fonksiyonlar ---

def get_all_urunler_dict():
    conn = get_db_connection()
    try:
        df = pd.read_sql_query("SELECT urun_id, urun_adi FROM Urunler WHERE aktif = 1 ORDER BY urun_adi", conn)
        return df.to_dict('records') 
    except Exception as e:
        print(f"HATA OLUŞTU (get_all_urunler_dict): {e}")
        return []
    finally:
        conn.close()

def get_all_subeler_dict():
    conn = get_db_connection()
    try:
        df = pd.read_sql_query("SELECT sube_id, sube_adi, vergi_no FROM Subeler ORDER BY sube_adi", conn)
        return df.to_dict('records') 
    except Exception as e:
        print(f"HATA OLUŞTU (get_all_subeler_dict): {e}")
        return []
    finally:
        conn.close()

def get_genel_fiyat_tarihcesi_dict():
    conn = get_db_connection()
    df = pd.read_sql_query(
        """
        SELECT 
            T2.urun_adi AS Ürün,
            T1.gecerlilik_tarihi AS "Geçerlilik Tarihi",
            T1.fiyat_kdv_dahil AS "KDV Dahil Fiyat (TL)",
            T1.kdv_orani AS "KDV Oranı (%)"
        FROM Urun_Fiyat_Tarihce AS T1
        INNER JOIN Urunler AS T2 ON T1.urun_id = T2.urun_id
        ORDER BY T1.gecerlilik_tarihi DESC, T2.urun_adi
        """, conn)
    conn.close()
    
    if not df.empty:
        df['KDV Oranı (%)'] = (df['KDV Oranı (%)'] * 100).round(0).astype(int)
        df['Geçerlilik Tarihi'] = pd.to_datetime(df['Geçerlilik Tarihi']).dt.strftime('%d.%m.%Y')
        
    return df.to_dict('records')

def get_all_ozel_fiyatlar_dict():
    conn = get_db_connection()
    try:
        df = pd.read_sql_query(
            """
            SELECT 
                T1.fiyat_id,
                T2.sube_adi AS Sube,
                T3.urun_adi AS Urun,
                T1.ozel_fiyat_kdv_dahil AS "KDV Dahil Fiyat (TL)",
                T1.ozel_kdv_orani AS "KDV Oranı (%)"
            FROM Sube_Urun_Fiyat AS T1
            INNER JOIN Subeler AS T2 ON T1.sube_id = T2.sube_id
            INNER JOIN Urunler AS T3 ON T1.urun_id = T3.urun_id
            ORDER BY T2.sube_adi, T3.urun_adi
            """, conn)
        
        if not df.empty:
            df['KDV Oranı (%)'] = (df['KDV Oranı (%)'] * 100).fillna('-').astype(str)
            df['KDV Oranı (%)'] = df['KDV Oranı (%)'].str.replace('.0', '', regex=False)
            
        return df.to_dict('records')
    except Exception as e:
        print(f"HATA OLUŞTU (get_all_ozel_fiyatlar_dict): {e}")
        return []
    finally:
        conn.close()

def get_sevkiyat_gecmisi_dict():
    """Tüm sevkiyat kayıtlarını List[Dict] olarak döndürür (API için)."""
    df = get_sevkiyat_gecmisi_df() 
    return df.to_dict('records')


if __name__ == '__main__':
    setup_database()