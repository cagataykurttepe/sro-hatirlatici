import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import requests

# --- AYARLAR (GitHub Secrets'tan okunur) ---
BOT_TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]
NOTIFY_BEFORE_MINUTES = 10
TIME_OFFSET_HOURS = 1
TIMEZONE = ZoneInfo("Europe/Istanbul")

# Sunucu açılış tarihi (4 haftalık Battle Pass sezon hesabı için)
SERVER_OPEN_DATE = datetime(2026, 12, 18, tzinfo=TIMEZONE).date()
BP_SEASON_WEEKS = 4

# Seçili 26 etkinlik (Fotoğraftaki ham saatler; kod otomatik +1 saat ekler)
RAW_EVENTS = [
    # 00:00 - 05:00 (TSİ 01:00 - 06:00)
    ("00:00", "Styria Event"),
    ("01:00", "Survival Arena Solo"),
    ("02:00", "Tower Defend"),
    ("03:20", "Prime Auto Caravan"),
    ("04:00", "Survival Arena Solo"),
    ("05:00", "Styria Event"),

    # 05:20 - 09:30 (TSİ 06:20 - 10:30)
    ("05:20", "Auto Caravan"),
    ("06:00", "Tower Defend"),
    ("07:00", "Survival Arena Team"),
    ("07:30", "Battle Royale"),
    ("08:20", "Prime Auto Caravan"),

    # 10:00 - 14:20 (TSİ 11:00 - 15:20)
    ("11:00", "Capture The Flag"),
    ("11:20", "Auto Caravan"),
    ("13:00", "Capture The Flag"),
    ("14:00", "Capture The Flag"),
    ("14:20", "Auto Caravan"),

    # 14:45 - 19:30 (TSİ 15:45 - 20:30)
    ("15:00", "Survival Arena Solo"),
    ("17:00", "Capture The Flag"),
    ("17:20", "Auto Caravan"),
    ("18:00", "Tower Defend"),
    ("19:00", "Survival Arena Solo"),
    ("19:30", "Battle Royale"),

    # 20:00 - 23:45 (TSİ 21:00 - 00:45)
    ("20:00", "Styria Event"),
    ("20:20", "Prime Auto Caravan"),
    ("22:00", "Survival Arena Team"),
    ("23:20", "Auto Caravan"),
]

# Sıfırlanma / Reset Saatleri (Doğrudan Türkiye Saati - TSİ)
# weekday(): Pazartesi=0, Salı=1, Çarşamba=2, Perşembe=3, Cuma=4, Cumartesi=5, Pazar=6
DAILY_RESETS = [
    ("18:00", "Günlük Görevler (Battle Pass Reset)"),
]

WEEKLY_RESETS = [
    ([0, 3], "18:00", "Honor Sıralaması ve Buff Reset"),
    ([3],    "18:00", "Haftalık Görevler (Battle Pass Reset)"),
    ([3],    "18:00", "Battle Pass Yeni Seviye Açılışı"),
]

SEASON_RESET_TIME = "18:00"


def send_telegram_message(text: str):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHAT_ID,
        "text": text,
        "parse_mode": "HTML"
    }
    resp = requests.post(url, json=payload, timeout=15)
    resp.raise_for_status()
    print(f"[GÖNDERİLDİ] {text}")


def is_in_window(target_dt: datetime, now: datetime) -> bool:
    """Hedef zamana 0 ile 5 dakika arası kalmışsa True döner."""
    diff_min = (target_dt - now).total_seconds() / 60
    return 0 <= diff_min < NOTIFY_BEFORE_MINUTES


def main():
    now = datetime.now(TIMEZONE)
    print(f"Kontrol zamanı (TSİ): {now.strftime('%Y-%m-%d %H:%M:%S')}")

    # 1) Etkinlik Kontrolleri
    for raw_time, event_name in RAW_EVENTS:
        h, m = map(int, raw_time.split(":"))
        event_dt = now.replace(hour=h, minute=m, second=0, microsecond=0) + timedelta(hours=TIME_OFFSET_HOURS)

        # Gece yarısı geçişi (örn. 23:20 + 1 saat = ertesi gün 00:20)
        if (event_dt - now).total_seconds() < -3600:
            event_dt += timedelta(days=1)

        if is_in_window(event_dt, now):
            rem = max(1, int(round((event_dt - now).total_seconds() / 60)))
            send_telegram_message(
                f"⏰ <b>Etkinlik Hatırlatıcı</b>\n"
                f"🎮 <b>{event_name}</b>\n"
                f"🕒 Başlangıç (TSİ): <b>{event_dt.strftime('%H:%M')}</b> (~{rem} dk kaldı)"
            )

    # 2) Günlük Reset Kontrolleri
    for reset_hm, reset_name in DAILY_RESETS:
        h, m = map(int, reset_hm.split(":"))
        reset_dt = now.replace(hour=h, minute=m, second=0, microsecond=0)
        if is_in_window(reset_dt, now):
            send_telegram_message(
                f"🔄 <b>Günlük Reset Hatırlatıcı</b>\n"
                f"📌 <b>{reset_name}</b>\n"
                f"🕒 Sıfırlanma (TSİ): <b>{reset_hm}</b>"
            )

    # 3) Haftalık Reset Kontrolleri
    for days, reset_hm, reset_name in WEEKLY_RESETS:
        h, m = map(int, reset_hm.split(":"))
        reset_dt = now.replace(hour=h, minute=m, second=0, microsecond=0)
        if reset_dt.weekday() in days and is_in_window(reset_dt, now):
            send_telegram_message(
                f"🔥 <b>Haftalık Reset Hatırlatıcı</b>\n"
                f"📌 <b>{reset_name}</b>\n"
                f"🕒 Sıfırlanma (TSİ): <b>{reset_hm}</b>"
            )

    # 4) 4 Haftalık Battle Pass Sezon Reseti
    h, m = map(int, SEASON_RESET_TIME.split(":"))
    season_dt = now.replace(hour=h, minute=m, second=0, microsecond=0)
    days_since_open = (season_dt.date() - SERVER_OPEN_DATE).days
    if days_since_open > 0 and days_since_open % (BP_SEASON_WEEKS * 7) == 0:
        if is_in_window(season_dt, now):
            send_telegram_message(
                f"🏆 <b>Sezon Sıfırlanması Hatırlatıcı</b>\n"
                f"📌 <b>Battle Pass Sezonu Yenileniyor (4 Haftalık Döngü)</b>\n"
                f"🕒 Sıfırlanma (TSİ): <b>{SEASON_RESET_TIME}</b>"
            )


if __name__ == "__main__":
    main()
