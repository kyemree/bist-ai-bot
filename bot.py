import yfinance as yf
import requests
import time
import schedule
from datetime import datetime

TOKEN = os.getenv("TOKEN")
CHAT_ID = os.getenv("CHAT_ID", "2141290091")

hisseler = [
    "AEFES.IS","AGROT.IS","AKBNK.IS","AKFYE.IS","AKSA.IS",
    "AKSEN.IS","ALARK.IS","ALFAS.IS","ARCLK.IS","ASELS.IS",
    "ASTOR.IS","BERA.IS","BIMAS.IS","BRSAN.IS","CANTE.IS",
    "CCOLA.IS","CIMSA.IS","CWENE.IS","DOAS.IS","DOHOL.IS",
    "ECILC.IS","ECZYT.IS","EGEEN.IS","EKGYO.IS","ENERY.IS",
    "ENJSA.IS","ENKAI.IS","EREGL.IS","FROTO.IS","GARAN.IS",
    "GESAN.IS","GUBRF.IS","GWIND.IS","HALKB.IS","HEKTS.IS",
    "ISCTR.IS","ISMEN.IS","KARSN.IS","KAYSE.IS","KCAER.IS",
    "KCHOL.IS","KLSER.IS","KONTR.IS","KRDMD.IS","MAVI.IS",
    "MGROS.IS","MIATK.IS","ODAS.IS","OTKAR.IS","OYAKC.IS",
    "PETKM.IS","PGSUS.IS","QUAGR.IS","SAHOL.IS","SASA.IS",
    "SDTTR.IS","SISE.IS","SMRTG.IS","SOKM.IS","TABGD.IS",
    "TCELL.IS","THYAO.IS","TKFEN.IS","TOASO.IS","TSKB.IS",
    "TTKOM.IS","TTRAK.IS","TUKAS.IS","TUPRS.IS","ULKER.IS",
    "VAKBN.IS","VESBE.IS","VESTL.IS","YEOTK.IS","YKBNK.IS","ZOREN.IS"
]

def rsi_hesapla(veri, period=14):
    delta = veri["Close"].diff()
    kazanc = delta.where(delta > 0, 0)
    kayip = -delta.where(delta < 0, 0)

    ort_kazanc = kazanc.rolling(window=period).mean()
    ort_kayip = kayip.rolling(window=period).mean()

    rs = ort_kazanc / ort_kayip
    rsi = 100 - (100 / (1 + rs))

    return rsi

def telegram_gonder(mesaj):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"

    payload = {
        "chat_id": CHAT_ID,
        "text": mesaj
    }

    response = requests.post(url, data=payload)

    if response.status_code == 200:
        print("📲 Telegram mesajı gönderildi.")
    else:
        print("❌ Telegram mesajı gönderilemedi.")
        print(response.text)

def analiz_yap(rapor_tipi="30 Dakikalık"):
    print(f"\n🚀 {rapor_tipi} BIST100 analizi başladı...\n")

    sonuclar = []

    for hisse in hisseler:
        try:
            veri = yf.Ticker(hisse).history(period="6mo")

            if veri.empty:
                continue

            veri["MA20"] = veri["Close"].rolling(window=20).mean()
            veri["MA50"] = veri["Close"].rolling(window=50).mean()
            veri["RSI"] = rsi_hesapla(veri)
            veri["Ortalama_Hacim"] = veri["Volume"].rolling(window=20).mean()

            son_fiyat = veri["Close"].iloc[-1]
            onceki_fiyat = veri["Close"].iloc[-2]

            ma20 = veri["MA20"].iloc[-1]
            ma50 = veri["MA50"].iloc[-1]
            rsi = veri["RSI"].iloc[-1]

            hacim = veri["Volume"].iloc[-1]
            ort_hacim = veri["Ortalama_Hacim"].iloc[-1]

            if ort_hacim == 0:
                continue

            degisim = ((son_fiyat - onceki_fiyat) / onceki_fiyat) * 100
            hacim_orani = hacim / ort_hacim

            puan = 50

            if son_fiyat > ma20:
                puan += 10

            if son_fiyat > ma50:
                puan += 10

            if ma20 > ma50:
                puan += 10

            if 50 <= rsi <= 65:
                puan += 15
            elif 65 < rsi <= 75:
                puan += 5
            elif rsi > 75:
                puan -= 15
            elif rsi < 35:
                puan -= 10

            if hacim_orani > 1.5:
                puan += 15
            elif hacim_orani > 1.2:
                puan += 8

            if degisim > 2:
                puan += 10
            elif degisim > 0:
                puan += 5
            elif degisim < -3:
                puan -= 10

            puan = max(0, min(100, puan))

            if puan >= 80:
                sinyal = "🔥 GÜÇLÜ AL"
            elif puan >= 65:
                sinyal = "✅ AL TAKİP"
            elif puan >= 50:
                sinyal = "👀 İZLE"
            else:
                sinyal = "⚠️ ZAYIF"

            sonuclar.append({
                "Hisse": hisse,
                "Fiyat": son_fiyat,
                "Degisim": degisim,
                "RSI": rsi,
                "Hacim": hacim_orani,
                "Puan": puan,
                "Sinyal": sinyal
            })

            print(f"{hisse} analiz edildi.")
            time.sleep(0.5)

        except Exception as e:
            print(f"{hisse} hata verdi: {e}")

    if not sonuclar:
        telegram_gonder("⚠️ Analiz sonucu üretilemedi.")
        return

    sonuclar = sorted(sonuclar, key=lambda x: x["Puan"], reverse=True)
    en_iyi_5 = sonuclar[:5]

    saat = datetime.now().strftime("%H:%M")

    mesaj = f"🔥 {rapor_tipi.upper()} BIST100 ANALİZİ\n"
    mesaj += f"⏰ Saat: {saat}\n\n"
    mesaj += "🚀 Yarın tavan potansiyeli yüksek 5 hisse adayı:\n\n"

    for i, sonuc in enumerate(en_iyi_5, start=1):
        mesaj += f"""
{i}. {sonuc["Hisse"]}
💰 Fiyat: {sonuc["Fiyat"]:.2f} TL
📈 Günlük Değişim: %{sonuc["Degisim"]:.2f}
📊 RSI: {sonuc["RSI"]:.2f}
📦 Hacim Gücü: {sonuc["Hacim"]:.2f}x
🎯 Puan: {sonuc["Puan"]}/100
{sonuc["Sinyal"]}

-----------------------------
"""

    mesaj += "\n⚠️ Bu sistem yatırım tavsiyesi değildir. Teknik analiz bazlı aday sıralamasıdır."

    print(mesaj)
    telegram_gonder(mesaj)

def piyasa_saati_mi():
    simdi = datetime.now()
    gun = simdi.weekday()
    saat = simdi.hour
    dakika = simdi.minute

    if gun >= 5:
        return False

    # 10:00 ile 18:00 arası çalışsın
    if saat < 10:
        return False

    if saat > 18:
        return False

    if saat == 18 and dakika > 0:
        return False

    return True

def yarim_saatlik_gorev():
    if piyasa_saati_mi():
        analiz_yap("30 Dakikalık")
    else:
        print("⏳ Piyasa saati dışında, analiz yapılmadı.")

def gun_sonu_gorev():
    simdi = datetime.now()
    gun = simdi.weekday()

    if gun < 5:
        analiz_yap("Gün Sonu")
    else:
        print("⏳ Hafta sonu, gün sonu raporu gönderilmedi.")

def zamanlayici_kur():
    gunler = [
        schedule.every().monday,
        schedule.every().tuesday,
        schedule.every().wednesday,
        schedule.every().thursday,
        schedule.every().friday
    ]

    saatler = [
        "10:00", "10:30",
        "11:00", "11:30",
        "12:00", "12:30",
        "13:00", "13:30",
        "14:00", "14:30",
        "15:00", "15:30",
        "16:00", "16:30",
        "17:00", "17:30",
        "18:00"
    ]

    for gun in gunler:
        for saat in saatler:
            gun.at(saat).do(yarim_saatlik_gorev)

        gun.at("18:10").do(gun_sonu_gorev)

zamanlayici_kur()

print("🤖 BIST AI Bot aktif.")
print("📅 Pazartesi-Cuma 10:00-18:00 arası her 30 dakikada bir çalışacak.")
print("📊 18:10'da gün sonu raporu gönderecek.")
print("⚠️ Program açık kaldığı sürece çalışır.")

# Hemen test etmek istersen aşağıdaki satırın başındaki # işaretini kaldır.
# analiz_yap("Test")

while True:
    schedule.run_pending()
    time.sleep(30)