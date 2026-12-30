# Yardımcı Monitör

İkinci monitör için Windows paneli: saat, takvim, CPU/GPU/RAM, müzik, hava, ping, hız testi, sayaç ve bildirim sayısı.

## Kurulum
1. ZIP'i kalıcı bir klasöre çıkarın.
2. `KUR.bat` dosyasını çalıştırın (Python yoksa winget ile kurar).
3. Açılan pencerede monitörü ve konumu seçip **Kaydet ve başlat**'a basın.

Ayar değiştirmek için `KUR.bat`, kapatmak için `KAPAT.bat`. Kaldırmadan önce "Windows ile başlat" işaretini kaldırıp kaydedin.

## Notlar
- Windows 10/11. GPU bilgisi yalnızca NVIDIA kartlarda görünür.
- CPU sıcaklığı için LibreHardwareMonitor web sunucusu gerekir (isteğe bağlı; anti-cheat ile çakışabilir).
- Bildirim sayısı Chrome/Brave sekme adlarından okunur, deneyseldir.
- İnternet: ping (1.1.1.1), hava durumu (Open-Meteo), ilk açılışta yazı tipi (Google Fonts), tıklayınca hız testi (yaklaşık 5 MB).

## Lisans
MIT
 

# Secondary Monitor Dashboard

A Windows dashboard for your second monitor, featuring a clock, calendar, CPU/GPU/RAM usage, music controls, weather, ping, internet speed test, timer, and notification count.

## Installation

1. Extract the ZIP file to a permanent folder.
2. Run `KUR.bat` (it will install Python using winget if Python is not already installed).
3. In the window that opens, select your monitor and preferred position, then click **Save and Start**.

To change settings, run `KUR.bat` again. To close the dashboard, run `KAPAT.bat`.

Before uninstalling, uncheck **Start with Windows** and save your settings.

## Notes

- Compatible with Windows 10 and Windows 11.
- GPU information is available only for NVIDIA graphics cards.
- CPU temperature monitoring requires the LibreHardwareMonitor web server (optional; may conflict with anti-cheat software).
- Notification count is experimental and is detected by reading Chrome/Brave tab titles.
- Internet access is used for:
  - Ping monitoring (1.1.1.1).
  - Weather information (Open-Meteo).
  - Font loading on first launch (Google Fonts).
  - Internet speed testing when clicked (approximately 5 MB of data).

## License

MIT License