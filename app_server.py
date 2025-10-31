from flask import Flask, render_template, jsonify, request
from flask_cors import CORS 
import json
import muhasebe_core
import datetime
import pandas as pd

# Flask Uygulama Tanımlaması
app = Flask(__name__)
CORS(app) # KRİTİK EKLEME: Tüm kaynaklardan gelen isteklere izin ver
app.config['DEBUG'] = True # Geliştirme aşamasında hataları görmemizi sağlar

print("Flask web sunucusu başlatılıyor...")
muhasebe_core.setup_database()
print("Veritabanı kurulumu kontrol edildi.")

# ======================================================================
# API UÇ NOKTALARI (API Endpoints)
# ======================================================================

# 1. Ana Sayfa Rotası (HTML arayüzünü yükler)
@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/delete_sube/<int:sube_id>', methods=['DELETE'])
@app.route('/api/delete_sube/<int:sube_id>/', methods=['DELETE'])
def delete_sube(sube_id):
    try:
        conn = muhasebe_core.get_db_connection() 
        cursor = conn.cursor()

        # İlişkili verileri silme (Tutarlılık için)
        cursor.execute("DELETE FROM Sube_Urun_Fiyat WHERE sube_id = ?", (sube_id,))
        cursor.execute("DELETE FROM Gunluk_Sevkiyat WHERE sube_id = ?", (sube_id,))
        # Ana kaydı silme
        cursor.execute("DELETE FROM Subeler WHERE sube_id = ?", (sube_id,))
        
        conn.commit()
        conn.close()
        return jsonify({"success": True, "message": f"Şube (ID: {sube_id}) ve ilişkili verileri silindi."}), 200
    except Exception as e:
        print(f"HATA: Şube silinirken hata oluştu: {str(e)}")
        return jsonify({"success": False, "message": f"Şube silinirken hata oluştu: {str(e)}"}), 500

@app.route('/api/delete_urun/<int:urun_id>', methods=['DELETE'])
@app.route('/api/delete_urun/<int:urun_id>/', methods=['DELETE'])
def delete_urun(urun_id):
    try:
        conn = muhasebe_core.get_db_connection()
        cursor = conn.cursor()

        # İlişkili verileri silme
        cursor.execute("DELETE FROM Sube_Urun_Fiyat WHERE urun_id = ?", (urun_id,))
        cursor.execute("DELETE FROM Gunluk_Sevkiyat WHERE urun_id = ?", (urun_id,))
        cursor.execute("DELETE FROM Urun_Fiyat_Tarihce WHERE urun_id = ?", (urun_id,))
        # Ana kaydı silme
        cursor.execute("DELETE FROM Urunler WHERE urun_id = ?", (urun_id,))
        
        conn.commit()
        conn.close()
        return jsonify({"success": True, "message": f"Ürün (ID: {urun_id}) ve ilişkili verileri silindi."}), 200
    except Exception as e:
        print(f"HATA: Ürün silinirken hata oluştu: {str(e)}")
        return jsonify({"success": False, "message": f"Ürün silinirken hata oluştu: {str(e)}"}), 500

@app.route('/api/delete_sevkiyat_item/<int:sevkiyat_id>', methods=['DELETE'])
@app.route('/api/delete_sevkiyat_item/<int:sevkiyat_id>/', methods=['DELETE'])
def delete_sevkiyat_item(sevkiyat_id):
    try:
        conn = muhasebe_core.get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM Gunluk_Sevkiyat WHERE sevkiyat_id = ?", (sevkiyat_id,))
        
        conn.commit()
        conn.close()
        return jsonify({"success": True, "message": f"Sevkiyat kaydı (ID: {sevkiyat_id}) başarıyla silindi."}), 200
    except Exception as e:
        print(f"HATA: Sevkiyat kaydı silinirken hata oluştu: {str(e)}")
        return jsonify({"success": False, "message": f"Sevkiyat kaydı silinirken hata oluştu: {str(e)}"}), 500
# Tüm Şubeleri Çekme
@app.route('/api/subeler', methods=['GET'])
def get_subeler_api():
    try:
        subeler = muhasebe_core.get_all_subeler_dict()
        return jsonify({"success": True, "data": subeler})
    except Exception as e:
        return jsonify({"success": False, "message": f"Şube çekme hatası: {e}"}), 500

# Yeni Şube Ekleme
@app.route('/api/add_sube', methods=['POST'])
def add_sube_api():
    try:
        data = request.get_json()
        sube_adi = data.get('sube_adi')
        
        if not sube_adi:
            return jsonify({"success": False, "message": "Şube Adı gereklidir."}), 400

        result = muhasebe_core.add_sube(
            sube_adi=sube_adi,
            adres=data.get('adres'),
            vergi_no=data.get('vergi_no'),
            vergi_dairesi=data.get('vergi_dairesi')
        )
        
        if result is True:
            return jsonify({"success": True, "message": f"Şube '{sube_adi}' başarıyla eklendi."})
        else:
            return jsonify({"success": False, "message": f"Şube '{sube_adi}' zaten mevcut veya bir hata oluştu."}), 409
            
    except Exception as e:
        return jsonify({"success": False, "message": f"Sunucu hatası: {e}"}), 500

# --- ÜRÜN API'LARI ---

# Tüm Ürünleri Çekme
@app.route('/api/urunler', methods=['GET'])
def get_urunler_api():
    try:
        urunler = muhasebe_core.get_all_urunler_dict()
        return jsonify({"success": True, "data": urunler})
    except Exception as e:
        return jsonify({"success": False, "message": f"Ürün çekme hatası: {e}"}), 500

# Yeni Ürün Ekleme
@app.route('/api/add_urun', methods=['POST'])
def add_urun_api():
    try:
        data = request.get_json()
        urun_adi = data.get('urun_adi')
        if not urun_adi:
            return jsonify({"success": False, "message": "Ürün Adı gereklidir."}), 400

        result = muhasebe_core.add_urun(urun_adi)
        
        if result is True:
            return jsonify({"success": True, "message": f"Ürün '{urun_adi}' başarıyla eklendi."})
        else:
            return jsonify({"success": False, "message": f"Ürün '{urun_adi}' zaten mevcut veya bir hata oluştu."}), 409
            
    except Exception as e:
        return jsonify({"success": False, "message": f"Sunucu hatası: {e}"}), 500


# --- FİYAT API'LARI ---

# Genel Fiyat Tarihçesini Çekme
@app.route('/api/fiyat_gecmisi', methods=['GET'])
def get_fiyat_gecmisi_api():
    try:
        fiyat_gecmisi = muhasebe_core.get_genel_fiyat_tarihcesi_dict() 
        return jsonify({"success": True, "data": fiyat_gecmisi})
    except Exception as e:
        return jsonify({"success": False, "message": f"Fiyat geçmişi çekme hatası: {e}"}), 500


# Fiyat Tarihçesi Ekleme/Güncelleme

@app.route('/api/add_fiyat', methods=['POST'])
def add_fiyat_api():
    try:
        data = request.get_json()
        
        # HATA AYIKLAMA: Gelen veriyi yazdırıyoruz
        print(f"GELEN FİYAT VERİSİ: {data}")

        urun_id = data.get('urun_id')
        fiyat_kdv_dahil = data.get('fiyat_kdv_dahil')
        kdv_orani_yuzde = data.get('kdv_orani') 
        tarih_str = data.get('gecerlilik_tarihi')

        if urun_id is None:
            return jsonify({"success": False, "message": "HATA: Ürün ID eksik."}), 400
        if fiyat_kdv_dahil is None:
            return jsonify({"success": False, "message": "HATA: Fiyat (KDV Dahil) eksik."}), 400
        if kdv_orani_yuzde is None:
            return jsonify({"success": False, "message": "HATA: KDV Oranı (%) eksik."}), 400
        if tarih_str is None:
            return jsonify({"success": False, "message": "HATA: Geçerlilik Tarihi eksik."}), 400
        kdv_orani = float(kdv_orani_yuzde) / 100.0
        result = muhasebe_core.add_fiyat_tarihce(
            urun_id=urun_id,
            fiyat_kdv_dahil=fiyat_kdv_dahil,
            kdv_orani=kdv_orani,
            tarih_str=tarih_str
        )
        
        if result is True:
            return jsonify({"success": True, "message": "Fiyat kaydı başarıyla eklendi/güncellendi."})
        else:
            return jsonify({"success": False, "message": "Fiyat kaydı başarısız oldu."}), 400


    except Exception as e:
        print(f"KRİTİK HATA: add_fiyat_api rotasında beklenmedik hata: {e}")
        return jsonify({"success": False, "message": f"Sunucu hatası (API): {e}"}), 500

# Şubeye Özel Fiyat Ekleme/Güncelleme
@app.route('/api/add_ozel_fiyat', methods=['POST'])
def add_ozel_fiyat_api():
    try:
        data = request.get_json()
        
        sube_id = data.get('sube_id')
        urun_id = data.get('urun_id')
        ozel_fiyat_kdv_dahil = data.get('ozel_fiyat_kdv_dahil')
        ozel_kdv_orani = data.get('ozel_kdv_orani') # Opsiyonel (None olabilir)

        if not all([sube_id, urun_id, ozel_fiyat_kdv_dahil]):
              return jsonify({"success": False, "message": "Şube, Ürün ve Fiyat bilgileri gereklidir."}), 400

        # KDV oranını kontrol et (yüzde gelirse ondalığa çevir)
        if ozel_kdv_orani is not None:
             # % işareti varsa temizle, sayıya çevir ve 100'e böl
             if isinstance(ozel_kdv_orani, str) and '%' in ozel_kdv_orani:
                 ozel_kdv_orani = float(ozel_kdv_orani.replace('%', '')) / 100
             elif isinstance(ozel_kdv_orani, (int, float)) and ozel_kdv_orani > 1:
                 # Kullanıcı 18 yazdıysa 0.18'e çevir
                 ozel_kdv_orani = ozel_kdv_orani / 100

        result = muhasebe_core.add_ozel_fiyat(
            sube_id=sube_id,
            urun_id=urun_id,
            ozel_fiyat_kdv_dahil=ozel_fiyat_kdv_dahil,
            ozel_kdv_orani=ozel_kdv_orani # None olarak da gidebilir
        )
        
        if result is True:
            return jsonify({"success": True, "message": "Şubeye özel fiyat başarıyla eklendi/güncellendi."})
        else:
            return jsonify({"success": False, "message": "Özel fiyat kaydı başarısız oldu."}), 400

    except Exception as e:
        return jsonify({"success": False, "message": f"Sunucu hatası: {e}"}), 500

# Tüm Özel Fiyatları Çekme
@app.route('/api/ozel_fiyatlar', methods=['GET'])
def get_ozel_fiyatlar_api():
    try:
        fiyatlar = muhasebe_core.get_all_ozel_fiyatlar_dict()
        return jsonify({"success": True, "data": fiyatlar})
    except Exception as e:
        return jsonify({"success": False, "message": f"Özel fiyat çekme hatası: {e}"}), 500
# --- FİYAT BİLGİSİ ÇEKME API'SI ---
@app.route('/api/get_fiyat', methods=['GET'])
def get_fiyat_api():
    try:
        # Query parametrelerini çekiyoruz
        sube_id = request.args.get('sube_id', type=int)
        urun_id = request.args.get('urun_id', type=int)
        tarih = request.args.get('tarih')
        
        if not all([sube_id, urun_id, tarih]):
            return jsonify({"success": False, "message": "Eksik parametre: sube_id, urun_id, tarih"}), 400

        # Core fonksiyonunu çağırarak fiyat, KDV ve fiyat tipini alıyoruz
        fiyat, kdv, tipi = muhasebe_core.get_fiyat_ve_kdv(sube_id, urun_id, tarih)
        
        return jsonify({
            "success": True, 
            "fiyat": fiyat, 
            "kdv": kdv, 
            "tipi": tipi, 
            "message": "Fiyat başarıyla çekildi."
        })
        
    except Exception as e:
        print(f"HATA: /api/get_fiyat rotasında beklenmedik hata: {e}") 
        return jsonify({"success": False, "message": f"Fiyat çekme sunucu hatası: {e}"}), 500

@app.route('/api/add_sevkiyat', methods=['POST'])
def add_sevkiyat_api():
    try:
        data = request.get_json()
        
        if data is None:
            return jsonify({"success": False, "message": "Geçersiz JSON verisi."}), 400
        
        sevkiyat_tarihi = data.get('sevkiyat_tarihi')
        sevkiyatlar = data.get('sevkiyatlar') 
        
        if not sevkiyatlar:
            return jsonify({"success": False, "message": "Sevkiyat listesi boş olamaz."}), 400 

        kayit_sayisi = 0
        hata_listesi = []
        
        for sevkiyat in sevkiyatlar:
            sube_id = sevkiyat.get('sube_id')
            urun_id = sevkiyat.get('urun_id')
            sevk_adet = sevkiyat.get('sevk_adet')

            if sevk_adet is None or sevk_adet <= 0 or not sube_id or not urun_id:
                continue
            
            # Fiyatı çekme
            birim_fiyat, kdv_orani, _ = muhasebe_core.get_fiyat_ve_kdv(sube_id, urun_id, sevkiyat_tarihi)
            
            if birim_fiyat <= 0.0 or kdv_orani <= 0.0:
                hata_listesi.append(f"Ürün ID: {urun_id} için {sevkiyat_tarihi} tarihinde geçerli bir fiyat bulunamadı.")
                continue

            # Core fonksiyona kaydetme
            result = muhasebe_core.add_sevkiyat(
                sevkiyat_tarihi=sevkiyat_tarihi, sube_id=sube_id, urun_id=urun_id, 
                sevk_adet=sevk_adet, birim_fiyat=birim_fiyat, kdv_orani=kdv_orani
            )
            
            if result is True:
                kayit_sayisi += 1
            else:
                hata_listesi.append(f"Veritabanı kaydı başarısız (Ürün ID: {urun_id}).")
        
        # DÖNÜŞ NOKTASI 1: HATA VARSA
        if hata_listesi:
            return jsonify({"success": False, "message": f"Toplam {kayit_sayisi} kayıt eklendi. Ancak bazı sevkiyatlar kaydedilemedi.", "errors": hata_listesi}), 400
        
        # DÖNÜŞ NOKTASI 2: BAŞARI VARSA (kayit_sayisi > 0)
        elif kayit_sayisi > 0:
            return jsonify({"success": True, "message": f"Toplam {kayit_sayisi} adet sevkiyat kaydı başarıyla eklendi."})

        # DÖNÜŞ NOKTASI 3: KORUMA (kayıt yok, hata da yoksa)
        else:
             # Bu durum, kullanıcı matrise sadece 0 veya boş değerler girdiğinde olur.
             return jsonify({"success": False, "message": "Geçerli sevkiyat adedi girilmedi."}), 400

    except Exception as e:
        print(f"HATA: /api/add_sevkiyat rotasında beklenmedik sunucu hatası: {e}")
        return jsonify({"success": False, "message": f"Sunucu hatası: {e}"}), 500

# Sevkiyat Geçmişini Çekme
@app.route('/api/sevkiyat_gecmisi', methods=['GET'])
def get_sevkiyat_gecmisi_api():
    try:
        sevkiyat_gecmisi = muhasebe_core.get_sevkiyat_gecmisi_dict()
        return jsonify({"success": True, "data": sevkiyat_gecmisi})
    except Exception as e:
        return jsonify({"success": False, "message": f"Sevkiyat geçmişi çekme hatası: {e}"}), 500

if __name__ == '__main__':
    print("UYARI: Uygulama yerel ağ erişimine açıktır.")
    app.run(host='0.0.0.0', port=5000)

