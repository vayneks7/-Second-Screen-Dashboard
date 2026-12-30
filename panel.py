"""Yardımcı Monitör paneli. Ayarlar: ayarlar.py"""
import asyncio, calendar, json, math, os, re, signal, subprocess, sys, threading, time, urllib.request
import psutil
from PySide6.QtCore import Qt, QTimer, QRectF, QPointF
from PySide6.QtGui import QBrush, QColor, QFont, QFontDatabase, QImage, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QApplication, QWidget

AYAR = {"ekran": "", "konum": "ust", "boyut": 100, "ad": "", "sehir": "",
        "enlem": None, "boylam": None, "bildirim": True}
try:
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ayarlar.json"),
              encoding="utf-8") as dosya:
        AYAR.update(json.load(dosya))
except (OSError, ValueError):
    pass
ENLEM, BOYLAM = AYAR["enlem"], AYAR["boylam"]
GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz",
         "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
veri = {"cpu": 0, "gpu": None, "ram": 0, "disk": 0, "cpu_t": None, "gpu_t": None,
        "down": 0.0, "up": 0.0, "sarki": "", "ping": None, "kayip": 0, "hava": None,
        "parca": "", "sanatci": "", "kapak": b"", "caliyor": False,
        "konum": 0.0, "sure": 0.0, "an": 0.0, "hiz": "Hız testi ›",
        "ram_dolu": 0.0, "ram_bos": 0.0, "wa": None, "ig": None}


def hava_durumu():
    """1,5 saatte bir Open-Meteo'dan çeker."""
    if ENLEM is None:
        return
    url = (f"https://api.open-meteo.com/v1/forecast?latitude={ENLEM}&longitude={BOYLAM}"
           "&current=temperature_2m,weather_code&hourly=precipitation_probability"
           "&forecast_hours=1&timezone=auto")
    while True:
        try:
            with urllib.request.urlopen(url, timeout=15) as r:
                j = json.load(r)
            k = j["current"]["weather_code"]
            ad = ("Açık" if k == 0 else "Parçalı bulutlu" if k <= 2 else "Bulutlu" if k == 3
                  else "Sisli" if k <= 48 else "Çisenti" if k <= 57 else "Yağmurlu" if k <= 67
                  else "Karlı" if k <= 77 else "Sağanak" if k <= 82 else "Kar sağanağı"
                  if k <= 86 else "Fırtınalı")
            veri["hava"] = (round(j["current"]["temperature_2m"]), ad,
                            j["hourly"]["precipitation_probability"][0], time.strftime("%H:%M"))
            time.sleep(5400)
        except Exception:
            time.sleep(60)


def cpu_sicakligi():
    """LibreHardwareMonitor açıksa (Options > Remote Web Server) okur."""
    def ara(n):
        if n.get("Text") in ("Core (Tctl/Tdie)", "CPU Package") and "°C" in n.get("Value", ""):
            return float(n["Value"].split()[0].replace(",", "."))
        for c in n.get("Children", []):
            v = ara(c)
            if v is not None:
                return v
    try:
        with urllib.request.urlopen("http://127.0.0.1:8085/data.json", timeout=0.5) as r:
            return ara(json.load(r))
    except Exception:
        return None


def olcum():
    try:
        import pynvml
        pynvml.nvmlInit()
        kart = pynvml.nvmlDeviceGetHandleByIndex(0)
    except Exception:
        kart = None
    eski, t0 = psutil.net_io_counters(), time.time()
    while True:
        time.sleep(2)
        yeni, t1 = psutil.net_io_counters(), time.time()
        veri["down"] = (yeni.bytes_recv - eski.bytes_recv) * 8 / 1e6 / (t1 - t0)
        veri["up"] = (yeni.bytes_sent - eski.bytes_sent) * 8 / 1e6 / (t1 - t0)
        eski, t0 = yeni, t1
        veri["cpu"] = psutil.cpu_percent()
        bellek = psutil.virtual_memory()
        veri["ram"] = bellek.percent
        veri["ram_dolu"] = (bellek.total - bellek.available) / 2**30
        veri["ram_bos"] = bellek.available / 2**30
        veri["disk"] = psutil.disk_usage("C:\\" if sys.platform == "win32" else "/").percent
        veri["cpu_t"] = cpu_sicakligi()
        if kart:
            try:
                veri["gpu"] = pynvml.nvmlDeviceGetUtilizationRates(kart).gpu
                veri["gpu_t"] = pynvml.nvmlDeviceGetTemperature(kart, 0)
            except Exception:
                veri["gpu"] = veri["gpu_t"] = None


def ping():
    """2 saniyede bir tek ping; kayıp son 30 denemeden hesaplanır (Windows)."""
    son = []
    while True:
        try:
            cikti = subprocess.run(["ping", "-n", "1", "-w", "1000", "1.1.1.1"],
                                   capture_output=True, text=True, errors="ignore",
                                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
            m = re.search(r"[=<](\d+)\s*ms.*TTL=", cikti, re.IGNORECASE)
        except OSError:
            m = None
        veri["ping"] = int(m.group(1)) if m else None
        son = (son + [m is None])[-30:]
        veri["kayip"] = 100 * sum(son) / len(son)
        time.sleep(2)


def muzik():
    try:
        from winrt.windows.media.control import (
            GlobalSystemMediaTransportControlsSessionManager as Yonetici)
    except ImportError:
        return

    async def kapak_oku(ref):
        from winrt.windows.storage.streams import Buffer, InputStreamOptions
        akis = await ref.open_read_async()
        tampon = Buffer(akis.size)
        await akis.read_async(tampon, akis.size, InputStreamOptions.READ_AHEAD)
        return bytes(memoryview(tampon))

    async def dongu():
        y = await Yonetici.request_async()
        while True:
            try:
                o = y.get_current_session()
                if not o:
                    veri.update(parca="", sanatci="", kapak=b"", caliyor=False)
                else:
                    m = await o.try_get_media_properties_async()
                    if m.title != veri["parca"]:
                        veri.update(parca=m.title, sanatci=m.artist, kapak=b"")
                    if not veri["kapak"] and m.thumbnail:
                        try:
                            veri["kapak"] = await kapak_oku(m.thumbnail)
                        except Exception:
                            pass
                    z = o.get_timeline_properties()
                    caliyor = int(o.get_playback_info().playback_status) == 4
                    konum = z.position.total_seconds()
                    if caliyor:
                        gecen = time.time() - z.last_updated_time.timestamp()
                        if 0 < gecen < 3600:
                            konum += gecen
                    veri.update(caliyor=caliyor, konum=konum, an=time.time(),
                                sure=z.end_time.total_seconds())
            except Exception:
                veri.update(parca="", caliyor=False)
            await asyncio.sleep(1)
    asyncio.run(dongu())


def hiz_testi():
    """Yalnızca tıklayınca çalışır; yaklaşık 5 MB indirir."""
    veri["hiz"] = "Ölçülüyor..."
    try:
        istek = urllib.request.Request("https://speed.cloudflare.com/__down?bytes=5000000",
                                       headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(istek, timeout=20) as r:
            t0, toplam = time.time(), 0
            while parca := r.read(65536):
                toplam += len(parca)
        veri["hiz"] = f"{toplam * 8 / 1e6 / (time.time() - t0):.1f} Mbit"
    except Exception:
        veri["hiz"] = "Ölçülemedi"


def alan_ayir(panel):
    """Üstteki şeridi Windows'a ayırtır; büyütülen pencereler panelin altından başlar."""
    if sys.platform != "win32":
        return
    import ctypes
    from ctypes import wintypes as w

    class APPBARDATA(ctypes.Structure):
        _fields_ = [("cbSize", w.DWORD), ("hWnd", w.HWND), ("uCallbackMessage", w.UINT),
                    ("uEdge", w.UINT), ("rc", w.RECT), ("lParam", w.LPARAM)]

    u, shell = ctypes.windll.user32, ctypes.windll.shell32
    hwnd = w.HWND(int(panel.winId()))
    r = w.RECT()
    u.GetWindowRect(hwnd, ctypes.byref(r))   # gerçek piksel
    yukseklik = r.bottom - r.top
    a = APPBARDATA(cbSize=ctypes.sizeof(APPBARDATA), hWnd=hwnd, uEdge=3 if AYAR["konum"] == "alt" else 1, rc=r)
    shell.SHAppBarMessage(0, ctypes.byref(a))     # kaydol
    shell.SHAppBarMessage(2, ctypes.byref(a))     # konum sor
    if AYAR["konum"] == "alt":
        a.rc.top = a.rc.bottom - yukseklik
    else:
        a.rc.bottom = a.rc.top + yukseklik
    shell.SHAppBarMessage(3, ctypes.byref(a))     # yeri ayır
    u.MoveWindow(hwnd, a.rc.left, a.rc.top, a.rc.right - a.rc.left, yukseklik, True)
    QApplication.instance().aboutToQuit.connect(
        lambda: shell.SHAppBarMessage(1, ctypes.byref(a)))


def pencereyi_it(panel_hwnd):
    """Panelin altına sürüklenen etkin pencereyi aşağı indirir."""
    import ctypes
    from ctypes import wintypes as w
    u = ctypes.windll.user32
    u.GetForegroundWindow.restype = w.HWND
    u.MonitorFromWindow.restype = w.HANDLE
    h = u.GetForegroundWindow()
    if not h or h == panel_hwnd.value or u.GetAsyncKeyState(1) & 0x8000:
        return
    if u.IsZoomed(w.HWND(h)) or u.IsIconic(w.HWND(h)):
        return
    sinif = ctypes.create_unicode_buffer(64)
    u.GetClassNameW(w.HWND(h), sinif, 64)
    if sinif.value in ("Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"):
        return
    if u.MonitorFromWindow(w.HWND(h), 2) != u.MonitorFromWindow(panel_hwnd, 2):
        return
    p, r = w.RECT(), w.RECT()
    u.GetWindowRect(panel_hwnd, ctypes.byref(p))
    u.GetWindowRect(w.HWND(h), ctypes.byref(r))
    tam_ekran = r.top <= p.top and r.bottom - r.top > (p.bottom - p.top) * 3
    if r.top < p.bottom - 1 and not tam_ekran:
        u.SetWindowPos(w.HWND(h), None, r.left, p.bottom, 0, 0, 0x0001 | 0x0004 | 0x0010)


def bildirimler():
    """Chrome/Brave sekme ve pencere adlarındaki "(3) WhatsApp" sayısını okur."""
    try:
        if not AYAR["bildirim"]:
            return
        import uiautomation as auto
    except ImportError:
        print("Bildirim için: pip install uiautomation")
        return

    def adlar(kontrol, derinlik=0):
        if kontrol.ControlTypeName == "DocumentControl" or derinlik > 12:
            return                      # sayfa içeriğine girmez
        if derinlik == 0 or kontrol.ControlTypeName == "TabItemControl":
            yield kontrol.Name
        for alt in kontrol.GetChildren():
            yield from adlar(alt, derinlik + 1)

    with auto.UIAutomationInitializerInThread():
        while True:
            bulunan = {"wa": 0, "ig": 0}
            try:
                for pencere in auto.GetRootControl().GetChildren():
                    if pencere.ClassName != "Chrome_WidgetWin_1":
                        continue
                    for baslik in adlar(pencere):
                        m = re.search(r"\((\d+)\+?\)", baslik)
                        if not m:
                            continue
                        for anahtar, ad in (("wa", "WhatsApp"), ("ig", "Instagram")):
                            if ad in baslik:
                                bulunan[anahtar] = max(bulunan[anahtar], int(m.group(1)))
                veri.update(bulunan)
            except Exception:
                pass
            time.sleep(5)


def canli_renkler(resim):
    """Albüm kapağından birbirinden farklı en canlı üç rengi seçer."""
    if resim.width() < 2:
        return [QColor("#ff5f8f"), QColor("#7b61ff"), QColor("#22d3ee")]
    k = resim.scaled(24, 24)
    adaylar = sorted((k.pixelColor(x, y) for x in range(24) for y in range(24)),
                     key=lambda c: c.hsvSaturation() * c.value(), reverse=True)
    secilen = []
    for c in adaylar:
        if c.hsvSaturation() < 60 or c.value() < 60:
            break
        t = c.hsvHue()
        if all(min(abs(t - o), 360 - abs(t - o)) > 35 for o in secilen):
            secilen.append(t)
        if len(secilen) == 3:
            break
    if not secilen:
        return [QColor("#ff5f8f"), QColor("#7b61ff"), QColor("#22d3ee")]
    while len(secilen) < 3:
        secilen.append((secilen[-1] + 30) % 360)
    return [QColor.fromHsv(t, 190, 255) for t in secilen]


_tip = None


def saat_yazi_tipi():
    """Fredoka yazı tipini bir kez indirir; olmazsa Windows'taki yuvarlak tipi kullanır."""
    global _tip
    if _tip:
        return _tip
    _tip = "Arial Rounded MT Bold"
    dosya = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Fredoka.ttf")
    try:
        if not os.path.exists(dosya):
            url = ("https://raw.githubusercontent.com/google/fonts/main/ofl/fredoka/"
                   "Fredoka%5Bwdth%2Cwght%5D.ttf")
            with urllib.request.urlopen(url, timeout=15) as r:
                icerik = r.read()
            with open(dosya, "wb") as cikis:
                cikis.write(icerik)
        no = QFontDatabase.addApplicationFont(dosya)
        if no >= 0:
            _tip = QFontDatabase.applicationFontFamilies(no)[0]
    except Exception as hata:
        print("Saat yazı tipi indirilemedi:", hata)
    return _tip


class Panel(QWidget):
    G = 600

    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                            | Qt.WindowDoesNotAcceptFocus)
        ekranlar = QApplication.screens()
        ekran = next((e for e in ekranlar if e.name() == AYAR["ekran"]), ekranlar[0])
        g = ekran.availableGeometry()
        en = int(min(g.width(), g.height() * .5 * 1080 / self.G) * AYAR["boyut"] / 100)
        boy = int(en * self.G / 1080)
        konum = AYAR["konum"]
        x = (g.x() if konum.startswith("sol") else g.x() + g.width() - en
             if konum.startswith("sag") else g.x() + (g.width() - en) // 2)
        y = g.y() + g.height() - boy if konum.endswith("alt") else g.y()
        self.setGeometry(x, y, en, boy)
        self.serit = konum in ("ust", "alt") and en >= g.width() - 2
        self.rakamlar, self.eski, self.degisim = "", "", [0.0] * 4
        self.kapak, self.resim, self.n = b"", QImage(), 0
        self.renkler = canli_renkler(QImage(1, 1, QImage.Format_RGB32))
        self.ayar, self.kalan, self.bitis = 300, 300, None     # sayaç (saniye)
        t = QTimer(self)
        t.timeout.connect(self.tik)
        t.start(50)

    def tik(self):
        self.n += 1
        simdi = time.strftime("%H%M")
        if simdi != self.rakamlar:
            self.eski = self.rakamlar or simdi
            for i in range(4):
                if self.eski[i] != simdi[i]:
                    self.degisim[i] = time.time()
            self.rakamlar = simdi
        if self.bitis:
            self.kalan = max(0, self.bitis - time.time())
            if not self.kalan:
                self.bitis = None            # sessizce biter
        if sys.platform == "win32" and self.n % 6 == 0:
            import ctypes
            from ctypes import wintypes as w
            h = w.HWND(int(self.winId()))
            ctypes.windll.user32.SetWindowPos(h, w.HWND(-1), 0, 0, 0, 0, 0x0013)
            if self.serit and AYAR["konum"] == "ust":
                pencereyi_it(h)
        if time.time() - max(self.degisim) < .7 or veri["caliyor"] or self.n % 10 == 0:
            self.update()

    def closeEvent(self, e):
        e.ignore()

    def mousePressEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        k = e.position() * (1080 / self.width())
        x, y = k.x(), k.y()
        if 249 <= y <= 293 and 444 <= x <= 544:      # süreye tıkla: 05:00
            self.ayar, self.kalan, self.bitis = 300, 300, None
        elif 249 <= y <= 293:
            adim = -300 if 388 <= x <= 436 else 300 if 552 <= x <= 600 else 0
            if adim:
                self.ayar = min(5700, max(300, self.ayar + adim))
                self.kalan = min(5999, max(0, self.kalan + adim)) if self.bitis else self.ayar
                if self.bitis:
                    self.bitis = time.time() + self.kalan
            elif 610 <= x <= 706:
                if self.bitis:
                    self.bitis = None        # durdur
                else:
                    self.kalan = self.kalan or self.ayar
                    self.bitis = time.time() + self.kalan
        elif 374 <= x <= 720 and y >= 532 and veri["hiz"] != "Ölçülüyor...":
            threading.Thread(target=hiz_testi, daemon=True).start()
        self.update()

    def yazi(self, p, x, y, w, h, metin, boy, renk="#ffffff", hiza=Qt.AlignLeft, kalin=QFont.DemiBold):
        f = QFont("Segoe UI")
        f.setPixelSize(boy)
        f.setWeight(kalin)
        p.setFont(f)
        p.setPen(QColor(renk))
        metin = p.fontMetrics().elidedText(metin, Qt.ElideRight, int(w))
        p.drawText(QRectF(x, y, w, h), hiza | Qt.AlignVCenter, metin)

    def kutu(self, p, x, y, w, h, renk="#222633", r=24):
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(renk))
        p.drawRoundedRect(QRectF(x, y, w, h), r, r)
        p.setBrush(Qt.NoBrush)

    def daire(self, p, x, y, r, renk):
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(renk))
        p.drawEllipse(QPointF(x, y), r, r)
        p.setBrush(Qt.NoBrush)

    def dijital(self, p):
        kart = QRectF(14, 14, 706, 200)
        p.save()
        kirp = QPainterPath()
        kirp.addRoundedRect(kart, 24, 24)
        p.setClipPath(kirp)
        gok = QLinearGradient(14, 14, 720, 214)         # günbatımı
        for yer, renk in ((0, "#0b1550"), (.45, "#2c1c74"), (.75, "#7a2476"), (1, "#c2415a")):
            gok.setColorAt(yer, QColor(renk))
        p.fillRect(kart, QBrush(gok))
        self.daire(p, 584, 202, 100, "#ff9a5a")         # güneş
        p.fillRect(QRectF(14, 164, 706, 50), QColor("#1a1446"))

        f = QFont(saat_yazi_tipi())
        f.setPixelSize(156)
        f.setWeight(QFont.DemiBold)
        p.setFont(f)
        olcu = p.fontMetrics()
        yeni = self.rakamlar[:2] + ":" + self.rakamlar[2:]
        eski = self.eski[:2] + ":" + self.eski[2:]
        x = 50
        for i, ch in enumerate(yeni):
            gen = olcu.horizontalAdvance(ch)
            a = 1.0
            if i != 2:
                a = min(1.0, (time.time() - self.degisim[i if i < 2 else i - 1]) / .6)
                a = 1 - (1 - a) ** 3
            for harf, y, saydam in ((eski[i], -180 * a, 1 - a), (ch, 180 * (1 - a), a)):
                if saydam <= 0:
                    continue
                r = QRectF(x - 20, 14 + y, gen + 40, 190)
                p.setOpacity(saydam)
                p.setPen(QColor(0, 0, 0, 90))           # hafif gölge
                p.drawText(r.translated(0, 5), Qt.AlignCenter, harf)
                p.setPen(QColor("#ffffff"))
                p.drawText(r, Qt.AlignCenter, harf)
            p.setOpacity(1)
            x += gen

        sa = time.localtime().tm_hour
        selam = ("Günaydın," if 5 <= sa < 11 else "İyi günler," if 11 <= sa < 17
                 else "İyi akşamlar," if 17 <= sa < 22 else "İyi geceler,")
        if not AYAR["ad"]:
            selam = selam.rstrip(",")
        for metin, y, boy, kalin in ((selam, 34, 28, QFont.Medium), (AYAR["ad"], 72, 34, QFont.DemiBold)):
            f.setPixelSize(boy)
            f.setWeight(kalin)
            p.setFont(f)
            p.setPen(QColor("#ffffff"))
            p.drawText(QRectF(470, y, 222, 42), Qt.AlignRight | Qt.AlignVCenter, metin)
        p.restore()

    def analog(self, p):
        t = time.localtime()
        cx, cy = 900, 457

        def nokta(oran, r):
            a = oran * 2 * math.pi
            return QPointF(cx + r * math.sin(a), cy - r * math.cos(a))
        for i in range(60):
            p.setPen(QPen(QColor("#ffffff" if i % 5 == 0 else "#606678"), 3 if i % 5 == 0 else 2))
            p.drawLine(nokta(i / 60, 112), nokta(i / 60, 119))
        for n in range(1, 13):
            c = nokta(n / 12, 93)
            self.yazi(p, c.x() - 22, c.y() - 16, 44, 32, str(n), 23, "#ffffff", Qt.AlignHCenter)
        for oran, boy, kalinlik, renk in (
                ((t.tm_hour % 12 + t.tm_min / 60) / 12, 56, 10, "#ffffff"),
                ((t.tm_min + t.tm_sec / 60) / 60, 90, 6, "#ffffff"),
                (t.tm_sec / 60, 104, 3, "#ff9f0a")):
            p.setPen(QPen(QColor(renk), kalinlik, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(cx, cy), nokta(oran, boy))
        self.daire(p, cx, cy, 6, "#ff9f0a")

    def takvim(self, p):
        t = time.localtime()
        self.yazi(p, 754, 24, 200, 40, f"{t.tm_mday} {AYLAR[t.tm_mon - 1]}", 29)
        self.yazi(p, 888, 27, 158, 36, GUNLER[t.tm_wday], 23, "#ff6b62", Qt.AlignRight)
        for i, ad in enumerate(["Pt", "Sa", "Ça", "Pe", "Cu", "Ct", "Pz"]):
            self.yazi(p, 750 + i * 43, 72, 43, 24, ad, 15, "#aab0c0", Qt.AlignHCenter)
        haftalar = calendar.monthcalendar(t.tm_year, t.tm_mon)
        aralik = 190 // max(len(haftalar), 5)
        for satir, hafta in enumerate(haftalar):
            for i, gun in enumerate(hafta):
                if not gun:
                    continue
                x, y = 750 + i * 43, 104 + satir * aralik
                if gun == t.tm_mday:
                    self.daire(p, x + 21.5, y + 13, 16, "#ff453a")
                self.yazi(p, x, y, 43, 26, str(gun), 17, "#ffffff", Qt.AlignHCenter)

    def bildirim_sayac(self, p):
        gelen = [(ad, veri[k]) for k, ad in (("wa", "WhatsApp"), ("ig", "Instagram")) if veri[k]]
        if not gelen:
            self.yazi(p, 34, 228, 306, 86, "Bildirim yok", 20, "#8c93a6", Qt.AlignHCenter)
        for sira, (ad, sayi) in enumerate(gelen):
            y = (257 if len(gelen) == 1 else 240) + sira * 34
            if int(time.time() * 2) % 2:
                self.daire(p, 40, y + 15, 6, "#30d158")
            self.yazi(p, 58, y, 160, 28, ad, 22)
            self.yazi(p, 200, y, 140, 28, f"{sayi} yeni", 22, "#30d158", Qt.AlignRight)
        for x, gen, metin, renk in ((388, 48, "−", "#353b4e"), (552, 48, "+", "#353b4e"),
                                    (610, 96, "Durdur" if self.bitis else "Başlat",
                                     "#ff453a" if self.bitis else "#0a84ff")):
            self.kutu(p, x, 249, gen, 44, renk, 22)
            self.yazi(p, x, 249, gen, 42, metin, 22, "#ffffff", Qt.AlignHCenter)
        sn = math.ceil(self.kalan)
        self.yazi(p, 444, 249, 100, 42, f"{sn // 60:02}:{sn % 60:02}", 31, "#ffffff", Qt.AlignHCenter)

    def sistem(self, p):
        cpu = f"%{veri['cpu']:.0f}" + (" kullanımda" if veri["cpu_t"] is None else f" · {veri['cpu_t']:.0f} derece")
        gpu = "--" if veri["gpu"] is None else f"%{veri['gpu']:.0f} · {veri['gpu_t']} derece"
        ram = f"{veri['ram_dolu']:.1f} dolu · {veri['ram_bos']:.1f} boş GB"
        for i, (ad, v, baslik, alt) in enumerate((("CPU", veri["cpu"], "İşlemci", cpu),
                                                  ("GPU", veri["gpu"], "Ekran kartı", gpu),
                                                  ("RAM", veri["ram"], "Bellek", ram))):
            y = 342 + i * 80
            r = QRectF(38, y + 6, 56, 56)
            p.setPen(QPen(QColor("#3b4154"), 7))
            p.drawEllipse(r)
            if v is not None:
                renk = QColor.fromHsv(int(120 * (1 - min(v, 100) / 100)), 200, 245)
                p.setPen(QPen(renk, 7, Qt.SolidLine, Qt.RoundCap))
                p.drawArc(r, 90 * 16, int(-v * 57.6))
            self.yazi(p, 32, y + 21, 68, 26, ad, 17, "#ffffff", Qt.AlignHCenter)
            self.yazi(p, 118, y + 8, 230, 28, baslik, 22)
            self.yazi(p, 118, y + 38, 232, 24, alt, 17, "#aab0c0")

    def medya(self, p):
        if not veri["parca"]:
            return
        if veri["kapak"] != self.kapak:
            self.kapak = veri["kapak"]
            self.resim = QImage.fromData(self.kapak)
            self.renkler = canli_renkler(self.resim if not self.resim.isNull()
                                         else QImage(1, 1, QImage.Format_RGB32))
        self.kutu(p, 374, 328, 346, 128)
        x = 390
        if not self.resim.isNull():
            p.save()
            kirp = QPainterPath()
            kirp.addRoundedRect(QRectF(388, 340, 64, 64), 16, 16)
            p.setClipPath(kirp)
            p.drawImage(QRectF(388, 340, 64, 64), self.resim)
            p.restore()
            x = 466
        # ad ve sanatçı tek satırda, sığmazsa kayar
        metin = veri["parca"] + (f"  •  {veri['sanatci']}" if veri["sanatci"] else "")
        f = QFont("Segoe UI")
        f.setPixelSize(22)
        f.setWeight(QFont.DemiBold)
        p.setFont(f)
        p.setPen(QColor("#ffffff"))
        gen, alan = p.fontMetrics().horizontalAdvance(metin), 704 - x
        kay = (time.time() * 35) % (gen + 60) if gen > alan else 0
        p.save()
        p.setClipRect(QRectF(x, 348, alan, 36))
        p.drawText(QPointF(x - kay, 374), metin)
        if kay:
            p.drawText(QPointF(x - kay + gen + 60, 374), metin)
        p.restore()

        sure = veri["sure"]
        konum = veri["konum"] + (time.time() - veri["an"] if veri["caliyor"] else 0)
        oran = min(max(konum / sure, 0), 1) if sure > 0 else 0
        x0, x1, y = 392, 702, 424
        uc = x0 + (x1 - x0) * oran
        p.setPen(QPen(QColor("#6b7185"), 4, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(uc, y), QPointF(x1, y))
        gecis = QLinearGradient(x0, 0, max(uc, x0 + 80), 0)
        for i, c in enumerate(self.renkler):
            gecis.setColorAt(i / 2, c)
        faz = time.time() if veri["caliyor"] else 0
        if uc - x0 > 8:
            # One UI dalgası: uçlarda sıfıra inen, üst üste iki dolu tepe katmanı
            for saydam, hiz, sik, boy in ((.45, -3.1, 23, 18), (1.0, 4.2, 17, 13)):
                dalga = QPainterPath(QPointF(x0, y))
                for px in range(x0, int(uc), 3):
                    zarf = math.sin(math.pi * (px - x0) / (uc - x0))
                    h = .25 + .75 * abs(math.sin(px / sik + faz * hiz) * math.sin(px / 41 - faz * 1.7))
                    dalga.lineTo(px, y - (boy * zarf * h if veri["caliyor"] else 0))
                dalga.lineTo(uc, y)
                dalga.closeSubpath()
                p.setOpacity(saydam)
                p.fillPath(dalga, QBrush(gecis))
            p.setOpacity(1)
            p.setPen(QPen(QBrush(gecis), 4, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(x0, y), QPointF(uc, y))
        self.daire(p, uc, y, 11, "#ffffff")
        self.daire(p, uc, y, 7, self.renkler[-1].name())
        if sure > 0:
            dk = lambda s: f"{int(s) // 60:02}:{int(s) % 60:02}"
            self.yazi(p, x0, 432, 90, 22, dk(min(konum, sure)), 15, "#c9ccd8")
            self.yazi(p, x1 - 90, 432, 90, 22, dk(sure), 15, "#c9ccd8", Qt.AlignRight)

    def hava_net(self, p):
        h = veri["hava"]
        self.kutu(p, 374, 468, 346, 54)
        if h:
            self.yazi(p, 392, 468, 140, 52, f"{h[0]}° {AYAR['sehir']}", 23)
            self.yazi(p, 530, 468, 172, 52, h[1], 18, "#aab0c0", Qt.AlignRight)
        else:
            self.yazi(p, 392, 468, 300, 52, "Hava bekleniyor" if ENLEM is not None else "Şehir seçilmedi", 18, "#aab0c0")
        self.kutu(p, 374, 532, 346, 54)
        ms = "--" if veri["ping"] is None else veri["ping"]
        self.yazi(p, 392, 532, 190, 52, f"{ms} ms · kayıp %{veri['kayip']:.0f}", 18, "#aab0c0")
        self.yazi(p, 570, 532, 132, 52, veri["hiz"], 21, "#64d2ff", Qt.AlignRight)

    def paintEvent(self, _):
        if not self.rakamlar:
            return
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing | QPainter.SmoothPixmapTransform)
        p.fillRect(self.rect(), QColor("#0f1118"))
        p.scale(self.width() / 1080, self.width() / 1080)
        for k in ((14, 14, 706, 200), (734, 14, 332, 300), (14, 228, 346, 86),
                  (374, 228, 346, 86), (14, 328, 346, 258), (734, 328, 332, 258)):
            self.kutu(p, *k)
        self.dijital(p)
        self.takvim(p)
        self.bildirim_sayac(p)
        self.sistem(p)
        self.medya(p)
        self.hava_net(p)
        self.analog(p)


if __name__ == "__main__":
    if sys.platform == "win32":          # panel iki kez açılmasın
        import ctypes
        kilit = ctypes.windll.kernel32.CreateMutexW(None, False, "YardimciMonitorPaneli")
        if ctypes.windll.kernel32.GetLastError() == 183:
            sys.exit()
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    for is_ in (olcum, ping, muzik, hava_durumu, bildirimler):
        threading.Thread(target=is_, daemon=True).start()
    panel = Panel()
    panel.show()
    if panel.serit:
        alan_ayir(panel)
    sys.exit(app.exec())
