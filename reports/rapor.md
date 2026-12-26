# Üniversite Veritabanı Analizi — Sonuç Raporu

> Bu rapor `python -m unidb run` ile otomatik üretilir. Veriler simülasyondur; gerçek kişi ve kurumlarla ilgisi yoktur.

## 1. Veritabanı

| Tablo | Satır |
|---|---:|
| `faculties` | 6 |
| `departments` | 23 |
| `instructors` | 282 |
| `terms` | 18 |
| `students` | 14.026 |
| `courses` | 726 |
| `curriculum` | 840 |
| `prerequisites` | 221 |
| `classrooms` | 66 |
| `sections` | 10.258 |
| `grade_scale` | 10 |
| `enrollments` | 490.029 |
| `term_records` | 99.630 |
| `scholarships` | 2 |
| `student_scholarships` | 3.120 |

Öğrenci durumu: aktif 6.243 · mezun 4.819 · ayrıldı 2.090 · ilişiği kesildi 874
Ortalama GANO 2,24 · 2016–2018 kohortlarında 6 yılda mezuniyet %51,8

SQL görünümü `v_student_gpa` ile pandas hesabı 14.026 öğrencide karşılaştırıldı; en büyük fark 0,000.

## 2. SQL sorgu kataloğu

### `01_bolum_ozeti.sql`

**Soru:** Her bölümün öğrenci, mezun, ayrılan sayıları ve ortalama giriş puanı nedir?  
**Kavramlar:** INNER JOIN, GROUP BY, koşullu toplama (SUM + CASE), LEFT JOIN ile ortalama GANO  
**Sonuç:** 20 satır, 1.592 ms

| fakulte                       | bolum                            |   ogrenci |   aktif |   mezun |   ayrilan |   ort_giris_puani |   ort_gano |
|:------------------------------|:---------------------------------|----------:|--------:|--------:|----------:|------------------:|-----------:|
| Mühendislik Fakültesi         | Bilgisayar Mühendisliği          |       919 |     399 |     351 |       169 |            503.60 |       2.49 |
| Mühendislik Fakültesi         | Elektrik-Elektronik Mühendisliği |       799 |     362 |     260 |       177 |            480.40 |       2.28 |
| Fen-Edebiyat Fakültesi        | Psikoloji                        |       628 |     276 |     230 |       122 |            469.00 |       2.37 |
| Mühendislik Fakültesi         | Endüstri Mühendisliği            |       720 |     311 |     300 |       109 |            468.60 |       2.44 |
| Mühendislik Fakültesi         | Makine Mühendisliği              |       909 |     405 |     307 |       197 |            456.60 |       2.31 |
| Mimarlık ve Tasarım Fakültesi | Mimarlık                         |       716 |     309 |     275 |       132 |            454.30 |       2.41 |
| Fen-Edebiyat Fakültesi        | Moleküler Biyoloji ve Genetik    |       537 |     244 |     167 |       126 |            443.30 |       2.18 |
| Eğitim Fakültesi              | İngilizce Öğretmenliği           |       552 |     230 |     228 |        94 |            438.60 |       2.41 |

### `02_gano_dogrulama.sql`

**Soru:** View ile hesaplanan GANO, dönem kayıtlarındaki son GANO ile tutarlı mı?  
**Kavramlar:** CTE, pencere fonksiyonu (ROW_NUMBER), iki kaynağın karşılaştırılması  
**Sonuç:** 1 satır, 1.662 ms

|   ogrenci |   tutarli |   en_buyuk_fark |
|----------:|----------:|----------------:|
|  14026.00 |  14026.00 |            0.01 |

### `03_ders_basari_oranlari.sql`

**Soru:** En düşük geçme oranına sahip 15 ders hangileri? (en az 300 kayıt)  
**Kavramlar:** çoklu JOIN, HAVING, ortalamayla oran hesabı  
**Sonuç:** 15 satır, 138 ms

| ders_kodu   | ders          | bolum               |   kayit |   gecme_orani |   ort_puan |   devamsiz_orani |
|:------------|:--------------|:--------------------|--------:|--------------:|-----------:|-----------------:|
| FIZ102      | Matematik I   | Fizik               |     901 |         35.60 |      54.80 |             5.10 |
| INS102      | Fizik I       | İnşaat Mühendisliği |    1459 |         45.90 |      59.20 |             6.70 |
| IKT102      | Matematik I   | İktisat             |    1692 |         46.00 |      59.70 |             6.70 |
| KIM102      | Matematik I   | Kimya               |     920 |         47.80 |      60.90 |             7.20 |
| KIM101      | Genel Kimya I | Kimya               |     883 |         49.50 |      60.90 |             7.80 |
| FIZ101      | Genel Fizik I | Fizik               |     704 |         49.60 |      59.90 |             5.70 |
| MAT101      | Analiz I      | Matematik           |     969 |         50.40 |      60.90 |             7.30 |
| KIM104      | Fizik I       | Kimya               |     690 |         51.40 |      61.40 |             5.70 |

### `04_bolumun_en_zor_dersi.sql`

**Soru:** Her bölümün zorunlu dersleri arasında en düşük ortalamaya sahip ders hangisi?  
**Kavramlar:** pencere fonksiyonu RANK() OVER (PARTITION BY …), alt sorgudan filtreleme  
**Sonuç:** 20 satır, 19 ms

| bolum                  | ders_kodu   | en_zor_ders            |   ort_puan |   kayit |
|:-----------------------|:------------|:-----------------------|-----------:|--------:|
| Fizik                  | FIZ102      | Matematik I            |      54.80 |     901 |
| İnşaat Mühendisliği    | INS102      | Fizik I                |      59.20 |    1459 |
| İktisat                | IKT102      | Matematik I            |      59.70 |    1692 |
| Matematik              | MAT101      | Analiz I               |      60.90 |     969 |
| Kimya                  | KIM102      | Matematik I            |      60.90 |     920 |
| Mimarlık               | MIM105      | Mimari Tasarım II      |      63.30 |     841 |
| Uluslararası İlişkiler | ULI101      | Siyaset Bilimine Giriş |      63.60 |    1048 |
| Psikoloji              | PSI101      | Psikolojiye Giriş I    |      63.60 |     941 |

### `05_hoca_ders_yuku.sql`

**Soru:** 2024-2025 akademik yılında hocaların ders yükü nasıl dağılıyor?  
**Kavramlar:** JOIN + GROUP BY, COUNT(DISTINCT), unvan bazında özet  
**Sonuç:** 4 satır, 24 ms

| unvan          |   hoca |   hoca_basina_sube |   hoca_basina_ogrenci |
|:---------------|-------:|-------------------:|----------------------:|
| Öğr. Gör.      |     61 |               5.60 |                255.00 |
| Doç. Dr.       |     56 |               5.10 |                253.00 |
| Prof. Dr.      |     58 |               5.20 |                250.00 |
| Dr. Öğr. Üyesi |    104 |               5.40 |                249.00 |

### `06_derslik_doluluk.sql`

**Soru:** Derslik türlerine göre ortalama doluluk oranı nedir? Hangi derslikler kapasitesinin üstünde kullanılıyor?  
**Kavramlar:** view üzerinden JOIN, oran hesabı, CASE ile kategorileme  
**Sonuç:** 4 satır, 149 ms

| derslik_turu   |   sube |   ort_doluluk |   kapasite_asimi |   yuzde40_alti |
|:---------------|-------:|--------------:|-----------------:|---------------:|
| stüdyo         |    175 |         89.90 |                0 |              4 |
| laboratuvar    |    370 |         89.50 |                0 |              4 |
| derslik        |   8355 |         78.30 |                0 |              5 |
| amfi           |   1358 |         62.10 |                0 |              0 |

### `07_ders_tekrari.sql`

**Soru:** Öğrenciler dersleri kaçıncı denemede geçiyor? Tekrar sayısı bölümlere göre nasıl değişiyor?  
**Kavramlar:** CTE ile ders-öğrenci düzeyine indirgeme, MAX, iç içe toplama  
**Sonuç:** 20 satır, 612 ms

| bolum                           |   ilk_denemede_gecme |   ort_deneme |   en_cok_deneme |
|:--------------------------------|---------------------:|-------------:|----------------:|
| Fizik                           |                75.50 |         1.28 |               8 |
| Kimya                           |                77.30 |         1.26 |               7 |
| Tarih                           |                78.70 |         1.23 |               7 |
| Matematik                       |                79.70 |         1.22 |               7 |
| İnşaat Mühendisliği             |                80.80 |         1.21 |               8 |
| Moleküler Biyoloji ve Genetik   |                81.40 |         1.20 |               7 |
| İktisat                         |                82.00 |         1.20 |               7 |
| Siyaset Bilimi ve Kamu Yönetimi |                82.60 |         1.19 |               7 |

### `08_onkosul_butunlugu.sql`

**Soru:** Ön koşulunu geçmeden bir derse kaydolmuş öğrenci var mı? (iş kuralı denetimi; 0 olmalı)  
**Kavramlar:** NOT EXISTS ile ilişkili alt sorgu, kural ihlali avı  
**Sonuç:** 1 satır, 533 ms

|   ihlal |
|--------:|
|       0 |

### `09_donemlik_trend.sql`

**Soru:** Dönem dönem geçme oranı ve ortalama puan nasıl değişti? Bir önceki aynı döneme (Güz→Güz) göre fark?  
**Kavramlar:** LAG() pencere fonksiyonu, PARTITION BY season  
**Sonuç:** 18 satır, 121 ms

| akademik_yil   | donem   |   kayit |   ort_puan |   gecen_yila_fark |   gecme_orani |
|:---------------|:--------|--------:|-----------:|------------------:|--------------:|
| 2016-2017      | Güz     |    7915 |      71.62 |            nan    |         75.00 |
| 2016-2017      | Bahar   |    5241 |      76.65 |            nan    |         83.70 |
| 2017-2018      | Güz     |   14741 |      71.14 |             -0.48 |         73.80 |
| 2017-2018      | Bahar   |   12206 |      74.71 |             -1.94 |         82.00 |
| 2018-2019      | Güz     |   21754 |      71.87 |              0.73 |         76.00 |
| 2018-2019      | Bahar   |   21632 |      74.52 |             -0.19 |         82.40 |
| 2019-2020      | Güz     |   31337 |      73.13 |              1.27 |         79.20 |
| 2019-2020      | Bahar   |   30184 |      74.79 |              0.27 |         83.00 |

### `10_kohort_mezuniyet.sql`

**Soru:** Her kohortun ne kadarı 4, 5 ve 6 yılda mezun oldu? Ne kadarı ayrıldı?  
**Kavramlar:** hesaplanmış alanlar, LEFT JOIN, kohort analizi  
**Sonuç:** 9 satır, 6 ms

|   kohort |   ogrenci |   mezun_4_yil |   mezun_5_yil |   mezun_6_yil |   ayrilan |   hala_aktif |
|---------:|----------:|--------------:|--------------:|--------------:|----------:|-------------:|
|  2016.00 |   1583.00 |         20.20 |         38.90 |         50.50 |     38.20 |         0.00 |
|  2017.00 |   1570.00 |         22.80 |         42.20 |         53.40 |     38.60 |         0.00 |
|  2018.00 |   1509.00 |         21.80 |         41.00 |         51.70 |     35.70 |         4.10 |
|  2019.00 |   1567.00 |         22.70 |         41.50 |         55.40 |     17.50 |        27.10 |
|  2020.00 |   1556.00 |         24.50 |         44.20 |         44.20 |     14.40 |        41.40 |
|  2021.00 |   1562.00 |         26.40 |         26.40 |         26.40 |     14.40 |        59.20 |
|  2022.00 |   1548.00 |          0.00 |          0.00 |          0.00 |     13.10 |        86.90 |
|  2023.00 |   1573.00 |          0.00 |          0.00 |          0.00 |     12.00 |        88.00 |

### `11_danisman_yuku.sql`

**Soru:** Danışman başına aktif öğrenci sayısı fakültelere göre nasıl? En yüklü 10 danışman kim?  
**Kavramlar:** self-join yerine iki aşamalı toplama, NTILE ile çeyreklik  
**Sonuç:** 10 satır, 4 ms

| danisman                     | bolum                            |   aktif_ogrenci |   yuk_ceyregi |
|:-----------------------------|:---------------------------------|----------------:|--------------:|
| Dr. Öğr. Üyesi Merve Taş     | Elektrik-Elektronik Mühendisliği |              42 |             1 |
| Doç. Dr. Mehmet Ekinci       | Elektrik-Elektronik Mühendisliği |              39 |             1 |
| Dr. Öğr. Üyesi Cem Işık      | Matematik                        |              38 |             1 |
| Doç. Dr. Enes Kocabaş        | İktisat                          |              38 |             1 |
| Doç. Dr. Deniz Uçar          | Bilgisayar Mühendisliği          |              37 |             1 |
| Dr. Öğr. Üyesi Zeynep Çelik  | Matematik                        |              37 |             1 |
| Prof. Dr. Kemal Duman        | Bilgisayar Mühendisliği          |              36 |             1 |
| Dr. Öğr. Üyesi Selim Erdoğan | Matematik                        |              36 |             1 |

### `12_sinamali_ogrenciler.sql`

**Soru:** Son dönemde sınamalı (GANO < 1,80) duruma düşen aktif öğrenciler bölümlere göre ne kadar?  
**Kavramlar:** en son dönemi bulmak için MAX alt sorgusu, oran  
**Sonuç:** 20 satır, 3 ms

| bolum                           |   aktif_ogrenci |   sinamali |   sinamali_orani |   onur_listesi |
|:--------------------------------|----------------:|-----------:|-----------------:|---------------:|
| Tarih                           |             278 |        114 |            41.00 |             48 |
| Kimya                           |             261 |        107 |            41.00 |             41 |
| Fizik                           |             211 |         85 |            40.30 |             22 |
| Matematik                       |             291 |        107 |            36.80 |             45 |
| İç Mimarlık                     |             187 |         66 |            35.30 |             43 |
| Siyaset Bilimi ve Kamu Yönetimi |             331 |        115 |            34.70 |             71 |
| Matematik Öğretmenliği          |             239 |         83 |            34.70 |             48 |
| İşletme                         |             453 |        152 |            33.60 |             94 |

### `13_burs_ve_basari.sql`

**Soru:** Burs türlerine ve gelir grubuna göre öğrencilerin GANO ve ayrılma oranları nedir?  
**Kavramlar:** LEFT JOIN ile "bursu olmayanları" da tutmak, COALESCE  
**Sonuç:** 7 satır, 1.741 ms

| gelir_grubu   | burs                |   ogrenci |   ort_gano |   ayrilma_orani |
|:--------------|:--------------------|----------:|-----------:|----------------:|
| düşük         | Bursu yok           |      1528 |       1.89 |           31.20 |
| düşük         | Sosyal Destek Bursu |      1309 |       2.22 |           13.10 |
| düşük         | Üstün Başarı Bursu  |        99 |       2.80 |           10.10 |
| orta          | Bursu yok           |      4219 |       2.23 |           17.00 |
| orta          | Üstün Başarı Bursu  |       434 |       2.94 |            8.30 |
| yüksek        | Bursu yok           |      1537 |       2.36 |           11.50 |
| yüksek        | Üstün Başarı Bursu  |       266 |       3.00 |            6.00 |

### `14_ders_saati_ve_devam.sql`

**Soru:** Dersin saati devam oranını ve notu etkiliyor mu?  
**Kavramlar:** GROUP BY ile basit karşılaştırma (istatistiksel test Python'da)  
**Sonuç:** 4 satır, 183 ms

| ders_saati   |   kayit |   ort_devam |   devamsizliktan_kalan |   ort_puan |
|:-------------|--------:|------------:|-----------------------:|-----------:|
| 08:30        |  116953 |       82.70 |                   8.62 |      72.60 |
| 10:30        |  148510 |       88.30 |                   2.56 |      74.10 |
| 13:30        |  128134 |       88.20 |                   2.54 |      74.10 |
| 15:30        |   96432 |       88.30 |                   2.47 |      74.40 |

### `15_bolum_birincileri.sql`

**Soru:** 2020 kohortunda her bölümün en yüksek GANO'lu 3 mezunu kim?  
**Kavramlar:** ROW_NUMBER() OVER (PARTITION BY … ORDER BY …), ilk N kayıt problemi  
**Sonuç:** 60 satır, 1.801 ms

| bolum                            |   sira |   ogrenci_no | ad_soyad       |   gano |
|:---------------------------------|-------:|-------------:|:---------------|-------:|
| Bilgisayar Mühendisliği          |      1 |    202001094 | Ebru Yıldız    |   4.00 |
| Bilgisayar Mühendisliği          |      2 |    202001013 | Ceren Bozkurt  |   3.95 |
| Bilgisayar Mühendisliği          |      3 |    202001100 | Onur Uçar      |   3.91 |
| Elektrik-Elektronik Mühendisliği |      1 |    202002061 | Murat Karakaya |   3.91 |
| Elektrik-Elektronik Mühendisliği |      2 |    202002020 | Melis Uysal    |   3.71 |
| Elektrik-Elektronik Mühendisliği |      3 |    202002076 | Melis Polat    |   3.63 |
| Endüstri Mühendisliği            |      1 |    202005058 | Esra Şahin     |   3.96 |
| Endüstri Mühendisliği            |      2 |    202005002 | Ali Erdem      |   3.86 |

## 3. Hipotez testleri

| # | Hipotez | Test | Etki | p (Holm) | Gerçek değer |
|---|---|---|---|---|---|
| H1 | Genel not ortalaması (GANO) bölümlere göre farklıdır | Kruskal–Wallis H | ε² = 0,033 | < 0,001 | — |
| H2 | Aynı dersi aynı öğrenci profiline veren hocalar arasında not farkı vardır | Sabit etkiler modeli + Wald ki-kare | hoca std (puan) = 3,155 | < 0,001 | 3,50 |
| H3 | Aynı öğrenci, aynı ders ve aynı hoca sabitken notlar yıllar içinde yükseliyor (not enflasyonu) | Yüksek boyutlu sabit etkiler modeli | puan / yıl = 0,483 [0,405; 0,562] | < 0,001 | 0,40 |
| H4 | Ön koşul dersindeki başarı, yetenek sabitken bile sonraki dersin notunu yükseltir | OLS, öğrenci kümeli standart hata | eğim (kontrollü) = 0,304 [0,297; 0,311] | < 0,001 | — |
| H5 | 08:30 derslerinde devam oranı diğer saatlerden düşüktür | Mann–Whitney U | ortalama fark (puan) = -5,600 [-5,658; -5,541] | < 0,001 | -6,00 |
| H6 | Sosyal Destek Bursu okulu bırakma riskini azaltır (kura ile doğal deney) | Ki-kare, risk farkı | risk farkı = -0,182 [-0,226; -0,138] | < 0,001 | — |

**H1.** Bölüm, GANO'daki sıra varyansının %3,3 kadarını açıklıyor (küçük etki). Medyan GANO en düşük Fizik (1,91), en yüksek Bilgisayar Mühendisliği (2,57). Bölümlerin ortalama giriş puanı ile ortalama GANO'su arasındaki sıra korelasyonu ρ = 0,78: yüksek puanlı bölümlerin öğrencileri zor derslere rağmen daha yüksek ortalama yapıyor.

**H2.** Öğrenci yeteneği ve ders zorluğu sabitken hocalar arasındaki not cömertliği farkının standart sapması 3,16 puan (ham tahmin 3,16, örnekleme gürültüsünden arındırılmış). En cömert %10'luk dilim ile en katı %10'luk dilim arasında yaklaşık 8,4 puan fark var; bu, bir harf notu aralığından (5 puan) büyük. Toplam puan varyansının %4,8 kadarı hocadan geliyor. Model ayrıca devamda +10 puanın nota +2,9 puan eklediğini gösteriyor.

**H3.** Yılda 0,48 puan (%95 GA 0,40–0,56): 8 yılda yaklaşık 3,9 puan, neredeyse bir harf notu. Tüm derslerle yapılan tahmin 0,56 çıkıyor ve yanlı: ön koşul zincirlerindeki başarı aktarımı zamanla birikerek yıl etkisi gibi görünüyor. Ham yıllık ortalama ise artışın yaklaşık yarısını gösteriyor; çünkü yıllar ilerledikçe ortalamaya farklı sınıf düzeyleri, dersler ve öğrenci profilleri karışıyor (bileşim etkisi).

**H4.** Saf modelde ön koşulda +10 puan sonraki derste +7,0 puanla birlikte gidiyor. Ancak bunun büyük kısmı yetenek: öğrencinin diğer derslerdeki ortalaması kontrol edilince etki +3,0 puana iniyor (%95 GA 3,0–3,1). Kalan kısım ön koşul dersinin kendine özgü katkısı.

**H5.** 08:30 derslerinde ortalama devam 5,6 puan düşük (Cliff's δ = -0,35, orta). Etkisi en çok devamsızlıktan kalmada görülüyor: 08:30'da %8,6, diğer saatlerde %2,5 (3,4 kat). Şubeler saatlere rastgele atandığı için bu fark nedensel okunabilir.

**H6.** Kuraya giren dar gelirli öğrencilerde ayrılma oranı bursu kazananlarda %33,3, kaybedenlerde %51,5: 18,2 puanlık azalma (%95 GA 13,8–22,6). Her 5 bursta bir öğrenci okulda kalıyor. Tüm öğrenciler üzerinden yapılan saf karşılaştırma ise etkiyi yalnızca 1,3 puan gösteriyor; çünkü burs alanların hepsi zaten riskli olan dar gelir grubundan.

## 4. Erken uyarı modeli

Eğitim 5.683 öğrenci (2016–2019), test 4.305 öğrenci (2020–2022), test pozitif oranı %5,6.

| Model | ROC-AUC | PR-AUC | Brier | En riskli %10: kesinlik | duyarlılık | kaldıraç |
|---|---:|---:|---:|---:|---:|---:|
| Referans: yalnızca 1. yıl GANO | 0,744 | 0,173 | — | %20,9 | %37,5 | 3,75× |
| Lojistik regresyon | 0,737 | 0,171 | 0,050 | %20,2 | %36,2 | 3,63× |
| Gradyan artırma (HistGB) | 0,740 | 0,168 | 0,050 | %19,3 | %34,6 | 3,46× |

Permütasyon önemi (PR-AUC kaybı):

- 1. yıl GANO: 0,0497 ± 0,0116
- 1. yıl kalınan ders: 0,0231 ± 0,0091
- 1. yıl devamsızlıktan kalınan ders: 0,0044 ± 0,0039
- Gelir grubu: 0,0042 ± 0,0013
- Sosyal Destek Bursu: 0,0013 ± 0,0030
- 1. yıl devam ortalaması: 0,0006 ± 0,0011
- Üstün Başarı Bursu: 0,0003 ± 0,0026
- Güz → Bahar not değişimi: -0,0000 ± 0,0000
- 1. yıl kazanılan AKTS: -0,0007 ± 0,0009
- Giriş puanı: -0,0012 ± 0,0012
- Fakülte: -0,0018 ± 0,0013
