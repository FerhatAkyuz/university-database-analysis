"""Sabit katalog verisi: fakülteler, bölümler, ders adları, isim havuzları.

Kişi adları gerçek kişilere ait değildir; yaygın Türkçe ad ve soyadlarından rastgele eşleştirilir.
Bölüm parametreleri (kontenjan, giriş puanı, zorluk) Türkiye'deki devlet üniversitelerinin
genel örüntüsünü taklit eden kurgusal değerlerdir.
"""
from __future__ import annotations

# (kod, ad, akademik mi)
FACULTIES = [
    ("MUH", "Mühendislik Fakültesi", 1),
    ("FEN", "Fen-Edebiyat Fakültesi", 1),
    ("IIB", "İktisadi ve İdari Bilimler Fakültesi", 1),
    ("EGT", "Eğitim Fakültesi", 1),
    ("MIM", "Mimarlık ve Tasarım Fakültesi", 1),
    ("REK", "Rektörlüğe Bağlı Ortak Ders Birimleri", 0),
]

# kod: (fakülte, ad, yıllık kontenjan, kuruluş, ortalama giriş puanı, puan std, ders zorluğu)
# ders zorluğu: zorunlu derslerin ortalama puanını kaç puan düşürdüğü (simülasyon parametresi)
DEPARTMENTS = {
    "BIL": ("MUH", "Bilgisayar Mühendisliği", 100, 1985, 505, 14, 7.0),
    "EEM": ("MUH", "Elektrik-Elektronik Mühendisliği", 90, 1979, 482, 16, 8.0),
    "MAK": ("MUH", "Makine Mühendisliği", 100, 1975, 458, 18, 7.5),
    "INS": ("MUH", "İnşaat Mühendisliği", 90, 1975, 430, 20, 6.5),
    "END": ("MUH", "Endüstri Mühendisliği", 80, 1992, 470, 16, 5.0),
    "MAT": ("FEN", "Matematik", 70, 1970, 395, 25, 9.0),
    "FIZ": ("FEN", "Fizik", 50, 1970, 365, 25, 9.5),
    "KIM": ("FEN", "Kimya", 60, 1972, 360, 24, 7.5),
    "MBG": ("FEN", "Moleküler Biyoloji ve Genetik", 60, 2001, 445, 18, 6.0),
    "PSI": ("FEN", "Psikoloji", 70, 1998, 470, 15, 2.5),
    "TAR": ("FEN", "Tarih", 70, 1973, 340, 22, 1.5),
    "IKT": ("IIB", "İktisat", 110, 1980, 410, 22, 5.0),
    "ISL": ("IIB", "İşletme", 120, 1980, 415, 21, 2.5),
    "ULI": ("IIB", "Uluslararası İlişkiler", 80, 1994, 420, 19, 2.0),
    "KAM": ("IIB", "Siyaset Bilimi ve Kamu Yönetimi", 90, 1985, 380, 22, 2.0),
    "MTO": ("EGT", "Matematik Öğretmenliği", 60, 1996, 430, 16, 4.5),
    "IOE": ("EGT", "İngilizce Öğretmenliği", 60, 1996, 440, 15, 1.0),
    "RPD": ("EGT", "Rehberlik ve Psikolojik Danışmanlık", 70, 1999, 425, 16, 0.5),
    "MIM": ("MIM", "Mimarlık", 80, 1983, 455, 17, 4.0),
    "ICM": ("MIM", "İç Mimarlık", 50, 2005, 400, 19, 3.0),
    # ortak ders birimleri (öğrencisi yok)
    "TDL": ("REK", "Türk Dili Bölümü", 0, 1982, 0, 0, -6.0),
    "AIT": ("REK", "Atatürk İlkeleri ve İnkılap Tarihi Bölümü", 0, 1982, 0, 0, -8.0),
    "YDL": ("REK", "Yabancı Diller Bölümü", 0, 1988, 0, 0, -1.0),
}

# Ortak dersler: kod → (ad, birim, dönem, AKTS)
COMMON_COURSES = {
    "TDL101": ("Türk Dili I", "TDL", 1, 3), "TDL102": ("Türk Dili II", "TDL", 2, 3),
    "AIT101": ("Atatürk İlkeleri ve İnkılap Tarihi I", "AIT", 1, 3),
    "AIT102": ("Atatürk İlkeleri ve İnkılap Tarihi II", "AIT", 2, 3),
    "YDL101": ("Akademik İngilizce I", "YDL", 1, 6), "YDL102": ("Akademik İngilizce II", "YDL", 2, 6),
}

# Bölüm zorunlu dersleri: sıra önemli. i ≥ 2 olan ders, i − 2'deki dersi ön koşul olarak ister
# (iki paralel zincir: 0→2→4→6→8→10 ve 1→3→5→7→9→11).
CORE_COURSES = {
    "BIL": ["Programlamaya Giriş", "Matematik I", "Nesneye Yönelik Programlama", "Matematik II", "Veri Yapıları",
            "Ayrık Matematik", "Algoritma Analizi", "Olasılık ve İstatistik", "İşletim Sistemleri", "Veritabanı Sistemleri",
            "Bilgisayar Ağları", "Yazılım Mühendisliği"],
    "EEM": ["Matematik I", "Fizik I", "Matematik II", "Fizik II", "Diferansiyel Denklemler", "Devre Analizi I",
            "Sinyaller ve Sistemler", "Devre Analizi II", "Kontrol Sistemleri", "Elektronik I", "Haberleşme Sistemleri",
            "Elektronik II"],
    "MAK": ["Matematik I", "Fizik I", "Matematik II", "Statik", "Diferansiyel Denklemler", "Dinamik",
            "Akışkanlar Mekaniği", "Mukavemet", "Isı Transferi", "Makine Elemanları I", "Termodinamik II",
            "Makine Elemanları II"],
    "INS": ["Matematik I", "Fizik I", "Matematik II", "Statik", "Diferansiyel Denklemler", "Mukavemet",
            "Zemin Mekaniği I", "Yapı Statiği I", "Zemin Mekaniği II", "Yapı Statiği II", "Temel İnşaatı",
            "Betonarme"],
    "END": ["Matematik I", "Endüstri Mühendisliğine Giriş", "Matematik II", "Olasılık", "Doğrusal Cebir",
            "İstatistik", "Yöneylem Araştırması I", "Deney Tasarımı", "Yöneylem Araştırması II", "Kalite Kontrol",
            "Üretim Planlama", "Tedarik Zinciri Yönetimi"],
    "MAT": ["Analiz I", "Soyut Matematik", "Analiz II", "Lineer Cebir I", "İleri Analiz I", "Lineer Cebir II",
            "İleri Analiz II", "Cebir I", "Kompleks Analiz", "Cebir II", "Fonksiyonel Analiz", "Topoloji"],
    "FIZ": ["Genel Fizik I", "Matematik I", "Genel Fizik II", "Matematik II", "Klasik Mekanik", "Matematiksel Fizik",
            "Elektromanyetik Teori I", "Modern Fizik", "Kuantum Fiziği I", "İstatistik Fizik", "Kuantum Fiziği II",
            "Katıhal Fiziği"],
    "KIM": ["Genel Kimya I", "Matematik I", "Genel Kimya II", "Fizik I", "Analitik Kimya I", "Organik Kimya I",
            "Analitik Kimya II", "Organik Kimya II", "Fizikokimya I", "Anorganik Kimya", "Fizikokimya II",
            "Biyokimya"],
    "MBG": ["Genel Biyoloji I", "Genel Kimya", "Genel Biyoloji II", "Organik Kimya", "Hücre Biyolojisi", "Biyokimya I",
            "Moleküler Biyoloji", "Biyokimya II", "Genetik", "Mikrobiyoloji", "Gen Mühendisliği", "Biyoinformatik"],
    "PSI": ["Psikolojiye Giriş I", "Sosyolojiye Giriş", "Psikolojiye Giriş II", "Psikolojide İstatistik I",
            "Gelişim Psikolojisi", "Psikolojide İstatistik II", "Sosyal Psikoloji", "Araştırma Yöntemleri",
            "Bilişsel Psikoloji", "Psikopatoloji", "Klinik Psikoloji", "Psikolojik Testler"],
    "TAR": ["Tarih Metodolojisi", "Osmanlı Türkçesi I", "İlkçağ Tarihi", "Osmanlı Türkçesi II", "Ortaçağ Tarihi",
            "Osmanlı Diplomatikası", "Osmanlı Kurumları Tarihi", "Yeniçağ Avrupa Tarihi", "Osmanlı Tarihi (1300–1600)",
            "Yakınçağ Tarihi", "Osmanlı Tarihi (1600–1922)", "Türkiye Cumhuriyeti Tarihi"],
    "IKT": ["İktisada Giriş I", "Matematik I", "İktisada Giriş II", "Matematik II", "Mikroiktisat I", "İstatistik I",
            "Makroiktisat I", "İstatistik II", "Mikroiktisat II", "Ekonometri I", "Makroiktisat II", "Ekonometri II"],
    "ISL": ["İşletmeye Giriş", "Genel Muhasebe I", "Yönetim ve Organizasyon", "Genel Muhasebe II", "Pazarlama İlkeleri",
            "Maliyet Muhasebesi", "Pazarlama Yönetimi", "Finansal Yönetim I", "Stratejik Yönetim", "Finansal Yönetim II",
            "Uluslararası İşletmecilik", "Yatırım Analizi"],
    "ULI": ["Siyaset Bilimine Giriş", "Hukukun Temel Kavramları", "Uluslararası İlişkilere Giriş", "Anayasa Hukuku",
            "Siyasi Tarih I", "Devletler Hukuku I", "Siyasi Tarih II", "Devletler Hukuku II",
            "Uluslararası İlişkiler Kuramları", "Türk Dış Politikası I", "Uluslararası Örgütler", "Türk Dış Politikası II"],
    "KAM": ["Siyaset Bilimine Giriş", "Kamu Yönetimine Giriş", "Siyasal Düşünceler Tarihi I", "Anayasa Hukuku",
            "Siyasal Düşünceler Tarihi II", "Yönetim Hukuku", "Karşılaştırmalı Siyaset", "Türk İdare Tarihi",
            "Kamu Politikası", "Yerel Yönetimler", "Türk Siyasal Hayatı", "Kamu Maliyesi"],
    "MTO": ["Analiz I", "Eğitim Bilimine Giriş", "Analiz II", "Eğitim Psikolojisi", "Lineer Cebir",
            "Öğretim İlke ve Yöntemleri", "Analitik Geometri", "Ölçme ve Değerlendirme", "Matematik Öğretimi I",
            "Sınıf Yönetimi", "Matematik Öğretimi II", "Öğretmenlik Uygulaması"],
    "IOE": ["Okuma Becerileri I", "Eğitim Bilimine Giriş", "Okuma Becerileri II", "Eğitim Psikolojisi",
            "Dilbilim I", "Öğretim İlke ve Yöntemleri", "Dilbilim II", "Ölçme ve Değerlendirme",
            "İngilizce Öğretim Yaklaşımları", "Sınıf Yönetimi", "Çocuklara Yabancı Dil Öğretimi", "Öğretmenlik Uygulaması"],
    "RPD": ["Psikolojiye Giriş", "Eğitim Bilimine Giriş", "Gelişim Psikolojisi", "Eğitim Psikolojisi",
            "Kişilik Kuramları", "Ölçme ve Değerlendirme", "Psikolojik Danışma Kuramları", "İstatistik",
            "Bireyle Psikolojik Danışma", "Psikolojik Testler", "Grupla Psikolojik Danışma", "Mesleki Rehberlik"],
    "MIM": ["Temel Tasarım", "Teknik Çizim", "Mimari Tasarım I", "Yapı Bilgisi I", "Mimari Tasarım II",
            "Yapı Bilgisi II", "Mimari Tasarım III", "Yapı Statiği", "Mimari Tasarım IV", "Betonarme Yapılar",
            "Kentsel Tasarım", "Restorasyon"],
    "ICM": ["Temel Tasarım", "Teknik Çizim", "İç Mimari Proje I", "Malzeme Bilgisi", "İç Mimari Proje II",
            "Mobilya Tasarımı I", "İç Mimari Proje III", "Mobilya Tasarımı II", "Aydınlatma Tasarımı",
            "Yapı Fiziği", "Sergileme Tasarımı", "Mesleki Uygulama"],
}

# Müfredat yerleşimi (dönem → [ders türü, …]); her dönem 30 AKTS, toplam 240
# o: ortak, z: zorunlu (CORE sırasıyla), s: seçmeli, b: bitirme
LAYOUT = {
    1: ["o:TDL101", "o:AIT101", "o:YDL101", "z", "z", "z"],
    2: ["o:TDL102", "o:AIT102", "o:YDL102", "z", "z", "z"],
    3: ["z", "z", "s", "s", "s"],
    4: ["z", "z", "s", "s", "s"],
    5: ["z", "z", "s", "s", "s"],
    6: ["s", "s", "s", "s", "s"],
    7: ["b", "s", "s", "s", "s"],
    8: ["b", "s", "s", "s", "s"],
}

SECTION_TIMES = ["08:30", "10:30", "13:30", "15:30"]
SECTION_TIME_WEIGHTS = [0.24, 0.30, 0.26, 0.20]
WEEKDAYS = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma"]
TITLES = [("Prof. Dr.", 0.22), ("Doç. Dr.", 0.2), ("Dr. Öğr. Üyesi", 0.33), ("Öğr. Gör.", 0.25)]

BUILDINGS = {"A Blok": ("derslik", 24, (40, 70)), "B Blok": ("derslik", 18, (30, 60)),
             "Merkez Amfi": ("amfi", 8, (90, 160)), "Laboratuvar Binası": ("laboratuvar", 10, (24, 40)),
             "Tasarım Atölyeleri": ("stüdyo", 6, (25, 40))}

GRADE_SCALE = [  # harf, katsayı, alt sınır, geçer mi, açıklama
    ("AA", 4.0, 90, 1, "Pekiyi"), ("BA", 3.5, 85, 1, "İyi-Pekiyi"), ("BB", 3.0, 80, 1, "İyi"),
    ("CB", 2.5, 75, 1, "Orta-İyi"), ("CC", 2.0, 70, 1, "Orta"), ("DC", 1.5, 65, 1, "Şartlı geçer"),
    ("DD", 1.0, 60, 1, "Şartlı geçer"), ("FD", 0.5, 50, 0, "Başarısız"), ("FF", 0.0, 0, 0, "Başarısız"),
    ("DZ", 0.0, 0, 0, "Devamsız (devam koşulu sağlanmadı)"),
]

SCHOLARSHIPS = [
    (1, "Üstün Başarı Bursu", "başarı", 4500.0),
    (2, "Sosyal Destek Bursu", "ihtiyaç", 3500.0),
]

FEMALE = ["Zeynep", "Elif", "Ayşe", "Fatma", "Merve", "Esra", "Büşra", "Selin", "Defne", "Ece", "Nehir", "Dilara", "Buse",
          "İrem", "Gizem", "Melis", "Ceren", "Sude", "Ebru", "Hande", "Yağmur", "Damla", "Aslı", "Beyza", "Nur", "Şeyma",
          "Cansu", "Tuğba", "Özge", "Gamze", "Pınar", "Duygu", "Rabia", "Sena", "Hilal", "Ilgın", "Deniz", "Eylül"]
MALE = ["Mehmet", "Mustafa", "Ahmet", "Ali", "Hüseyin", "Emre", "Burak", "Can", "Mert", "Kerem", "Yusuf", "Ömer",
        "Efe", "Arda", "Berk", "Kaan", "Onur", "Serkan", "Oğuz", "Furkan", "Enes", "Eren", "Hakan", "Murat", "Cem",
        "Tolga", "Barış", "Uğur", "Volkan", "Batuhan", "Alper", "Doğukan", "Emir", "Selim", "Tuna", "Deniz", "Kemal"]
SURNAMES = ["Yılmaz", "Kaya", "Demir", "Şahin", "Çelik", "Yıldız", "Yıldırım", "Öztürk", "Aydın", "Özdemir", "Arslan",
            "Doğan", "Kılıç", "Aslan", "Çetin", "Kara", "Koç", "Kurt", "Özkan", "Şimşek", "Polat", "Özer", "Güneş",
            "Erdoğan", "Aksoy", "Bulut", "Keskin", "Ünal", "Tekin", "Avcı", "Taş", "Güler", "Akın", "Karaca", "Sarı",
            "Uçar", "Turan", "Altun", "Bozkurt", "Coşkun", "Kaplan", "Işık", "Erdem", "Türk", "Tunç", "Eren", "Gök",
            "Akbulut", "Çakır", "Uysal", "Kocabaş", "Sezer", "Ateş", "Bayram", "Duman", "Karakaya", "Ekinci", "Toprak"]
CITIES = {"İstanbul": 0.19, "Ankara": 0.09, "İzmir": 0.06, "Bursa": 0.04, "Antalya": 0.035, "Konya": 0.035,
          "Adana": 0.03, "Gaziantep": 0.025, "Kocaeli": 0.025, "Kayseri": 0.02, "Samsun": 0.02, "Eskişehir": 0.02,
          "Trabzon": 0.02, "Diyarbakır": 0.02, "Mersin": 0.02, "Denizli": 0.015, "Malatya": 0.015, "Erzurum": 0.015,
          "Sakarya": 0.015, "Tekirdağ": 0.015, "Balıkesir": 0.015, "Manisa": 0.015, "Hatay": 0.015, "Van": 0.012,
          "Aydın": 0.012, "Muğla": 0.01, "Sivas": 0.01, "Ordu": 0.01, "Diğer": 0.238}
