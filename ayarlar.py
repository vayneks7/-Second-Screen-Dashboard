"""Kurulum penceresi: monitör, konum, boyut, ad ve şehir seçimi."""
import json, os, subprocess, sys, urllib.parse, urllib.request
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QApplication, QButtonGroup, QCheckBox, QGridLayout, QHBoxLayout,
                               QLabel, QLineEdit, QMessageBox, QPushButton, QSlider, QVBoxLayout, QWidget)

KLASOR = os.path.dirname(os.path.abspath(__file__))
DOSYA = os.path.join(KLASOR, "ayarlar.json")
STIL = """
QWidget { background:#11131b; color:#fff; font-family:'Segoe UI'; font-size:15px; }
QPushButton { background:#2b3041; border:2px solid #2b3041; border-radius:12px; padding:10px 16px; }
QPushButton:checked { background:#3b6cf6; border-color:#8fb0ff; }
QPushButton#kaydet { background:#3b6cf6; font-weight:600; padding:14px; }
QLineEdit { background:#2b3041; border:none; border-radius:10px; padding:10px; }
QLabel#baslik { font-size:24px; font-weight:600; }
"""


def durdur():
    komut = ("Get-CimInstance Win32_Process -Filter \"Name='pythonw.exe' or Name='python.exe'\" | "
             "Where-Object { $_.CommandLine -like '*panel.py*' -and $_.CommandLine -like ('*'+$env:PK+'*') } | "
             "ForEach-Object { Stop-Process -Id $_.ProcessId -Force }")
    subprocess.run(["powershell", "-NoProfile", "-Command", komut],
                   env={**os.environ, "PK": KLASOR}, creationflags=0x08000000)


def baslangic(ac, pythonw, panel):
    komut = ("$y=Join-Path ([Environment]::GetFolderPath('Startup')) 'YardimciMonitor.lnk'; "
             "if($env:AC -eq '1'){$k=(New-Object -ComObject WScript.Shell).CreateShortcut($y); "
             "$k.TargetPath=$env:PYW; $k.Arguments=[char]34+$env:PANEL+[char]34; $k.Save()} "
             "elseif(Test-Path $y){Remove-Item $y}")
    subprocess.run(["powershell", "-NoProfile", "-Command", komut], check=True, creationflags=0x08000000,
                   env={**os.environ, "AC": "1" if ac else "0", "PYW": pythonw, "PANEL": panel})


class Pencere(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Yardımcı Monitör Kurulumu")
        try:
            with open(DOSYA, encoding="utf-8") as f:
                self.ayar = json.load(f)
        except (OSError, ValueError):
            self.ayar = {}
        a = self.ayar
        kok = QVBoxLayout(self)
        kok.setContentsMargins(28, 24, 28, 24)
        kok.setSpacing(12)
        baslik = QLabel("Yardımcı Monitör Kurulumu", objectName="baslik")
        kok.addWidget(baslik)

        kok.addWidget(QLabel("1 · Hangi monitör?"))
        satir = QHBoxLayout()
        self.ekranlar = QButtonGroup(self)
        for i, e in enumerate(QApplication.screens()):
            g = e.geometry()
            oran = 150 / max(g.width(), g.height())
            b = QPushButton(f"{i + 1}\n{g.width()}×{g.height()}", checkable=True)
            b.setFixedSize(int(g.width() * oran), int(g.height() * oran))
            b.setProperty("deger", e.name())
            b.setChecked(i == 0 or e.name() == a.get("ekran"))
            self.ekranlar.addButton(b)
            satir.addWidget(b)
        satir.addStretch()
        kok.addLayout(satir)

        kok.addWidget(QLabel("2 · Nerede dursun?"))
        izgara = QGridLayout()
        self.konumlar = QButtonGroup(self)
        for i, (ad, kod) in enumerate((("Üst", "ust"), ("Alt", "alt"), ("Sol üst", "solust"),
                                       ("Sağ üst", "sagust"), ("Sol alt", "solalt"), ("Sağ alt", "sagalt"))):
            b = QPushButton(ad, checkable=True)
            b.setProperty("deger", kod)
            b.setChecked(kod == a.get("konum", "ust"))
            self.konumlar.addButton(b)
            izgara.addWidget(b, i // 2, i % 2)
        kok.addLayout(izgara)

        self.boyut_yazi = QLabel()
        self.boyut = QSlider(Qt.Horizontal, minimum=50, maximum=100)
        self.boyut.valueChanged.connect(lambda v: self.boyut_yazi.setText(f"Boyut %{v}"))
        self.boyut.setValue(a.get("boyut", 100))
        self.boyut_yazi.setText(f"Boyut %{self.boyut.value()}")
        kok.addWidget(self.boyut_yazi)
        kok.addWidget(self.boyut)

        self.ad = QLineEdit(a.get("ad", ""), placeholderText="Adın (boş bırakabilirsin)", maxLength=16)
        self.sehir = QLineEdit(a.get("sehir", ""), placeholderText="Şehir (hava durumu için)")
        kok.addWidget(self.ad)
        kok.addWidget(self.sehir)
        self.acilis = QCheckBox("Windows ile başlat")
        self.acilis.setChecked(a.get("acilis", True))
        self.bildirim = QCheckBox("WhatsApp / Instagram bildirimlerini göster")
        self.bildirim.setChecked(a.get("bildirim", True))
        kok.addWidget(self.acilis)
        kok.addWidget(self.bildirim)
        kaydet = QPushButton("Kaydet ve başlat", objectName="kaydet")
        kaydet.clicked.connect(self.kaydet)
        kok.addWidget(kaydet)

    def kaydet(self):
        sehir = self.sehir.text().strip()
        enlem = boylam = None
        if sehir:
            try:
                url = ("https://geocoding-api.open-meteo.com/v1/search?count=1&language=tr&name="
                       + urllib.parse.quote(sehir))
                with urllib.request.urlopen(url, timeout=15) as r:
                    yer = json.load(r)["results"][0]
                sehir, enlem, boylam = yer["name"], yer["latitude"], yer["longitude"]
            except Exception:
                QMessageBox.warning(self, "Şehir", "Şehir bulunamadı ya da internet yok.")
                return
        veri = {"ekran": self.ekranlar.checkedButton().property("deger"),
                "konum": self.konumlar.checkedButton().property("deger"),
                "boyut": self.boyut.value(), "ad": self.ad.text().strip(), "sehir": sehir,
                "enlem": enlem, "boylam": boylam, "acilis": self.acilis.isChecked(),
                "bildirim": self.bildirim.isChecked()}
        try:
            with open(DOSYA, "w", encoding="utf-8") as f:
                json.dump(veri, f, ensure_ascii=False, indent=2)
            pythonw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
            panel = os.path.join(KLASOR, "panel.py")
            durdur()
            baslangic(veri["acilis"], pythonw, panel)
            subprocess.Popen([pythonw, panel], cwd=KLASOR)
        except Exception as hata:
            QMessageBox.critical(self, "Hata", str(hata))
            return
        self.close()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyleSheet(STIL)
    p = Pencere()
    p.show()
    sys.exit(app.exec())
