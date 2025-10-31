# Bu dosya, muhasebe_core.py'yi kullanarak başlangıç ürünlerini ve fiyatlarını yükler.

# 1. GEREKLİ FONKSİYONLARI İMPORT ETME
import datetime
# get_all_urunler yerine get_urun_id_by_name ve ek olarak add_sube'yi import ettik.
from muhasebe_core import setup_database, add_urun, add_fiyat_tarihce, get_urun_id_by_name, add_sube

# ----------------------------------------------------------------------
# 1. Veritabanı Kurulumu 
# ----------------------------------------------------------------------
setup_database()
print("\nVeritabanı kurulumu kontrol edildi.")

# ----------------------------------------------------------------------
# 2. Ürün Tanımlamaları ve Fiyat Yükleme
# ----------------------------------------------------------------------
firin_urunler = [
    {'ad': 'Beyaz Ekmek', 'kdv': 0.01, 'fiyat': 14.00},
    {'ad': 'Kepekli Ekmek', 'kdv': 0.01, 'fiyat': 14.00},
    {'ad': 'Simit', 'kdv': 0.01, 'fiyat': 18.00},
    {'ad': 'Açma', 'kdv': 0.01, 'fiyat': 22.50},
    {'ad': 'Poğaça', 'kdv': 0.01, 'fiyat': 22.00},
    {'ad': 'Tam Buğday', 'kdv': 0.01, 'fiyat': 45.00},
    {'ad': 'Tahıllı', 'kdv': 0.01, 'fiyat': 45.00},
    {'ad': 'Çavdar Ekmeği', 'kdv': 0.10, 'fiyat': 35.00}, 
]

print("\n--- ÜRÜN EKLEME VE FİYAT TANIMLAMA BAŞLADI ---")

for urun in firin_urunler:
    urun_adi = urun['ad']
    kdv_orani = urun['kdv']
    fiyat_kdv_dahil = urun['fiyat']
    
    
    if add_urun(urun_adi):
        print(f"-> Ürün eklendi: {urun_adi}")
    urun_id = get_urun_id_by_name(urun_adi) 
    
    if urun_id is None:
        print(f"!!! HATA: Yeni eklenen ürünün ID'si bulunamadı: {urun_adi}. Atlanıyor.")
        continue 
    tarih_str = datetime.date.today().isoformat()
    if add_fiyat_tarihce(urun_id, fiyat_kdv_dahil, kdv_orani, tarih_str):
        print(f"   -> Fiyat ({tarih_str}) eklendi: {fiyat_kdv_dahil:.2f} TL (KDV: {kdv_orani*100:.0f}%)")
    else:
        print(f"   -> UYARI: Fiyat {tarih_str} için zaten mevcut veya kaydetme başarısız.")
        
print("\n--- ÜRÜN İŞLEMİ TAMAMLANDI. ---")

# ----------------------------------------------------------------------
# 3. Şube Tanımlamaları ve Yükleme 
# ----------------------------------------------------------------------

firin_subeler = [
    {'ad': 'Merkez Şube', 'adres': 'Merkez Mah. No:1', 'v_no': '1234567890', 'v_daire': 'Kızılay VD'},
    {'ad': 'Cadde Şube', 'adres': 'Büyük Cadde No: 5', 'v_no': '0987654321', 'v_daire': 'Çankaya VD'},
]

print("\n--- ŞUBE EKLEME BAŞLADI ---")
for sube in firin_subeler:
    if add_sube(sube['ad'], sube['adres'], sube['v_no'], sube['v_daire']):
        print(f"-> Şube eklendi: {sube['ad']}")
    else:
        print(f"   -> UYARI: Şube {sube['ad']} zaten mevcut.")
        
print("\n--- data_yukle.py İŞLEMİ BAŞARIYLA TAMAMLANDI. VERİTABANI ARTIK KULLANILMAYA HAZIR. ---")