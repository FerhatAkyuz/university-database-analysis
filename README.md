# 🎓 Üniversite Veritabanı Analizi

[![CI](https://github.com/FerhatAkyuz/university-database-analysis/actions/workflows/ci.yml/badge.svg)](https://github.com/FerhatAkyuz/university-database-analysis/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%20|%203.11%20|%203.12-3776AB)
![SQLite](https://img.shields.io/badge/SQLite-15%20tablo-003B57)
![SQL](https://img.shields.io/badge/SQL-15%20sorgu-orange)
![Tests](https://img.shields.io/badge/testler-43-success)
![License](https://img.shields.io/badge/lisans-MIT-lightgrey)

Sıfırdan tasarlanmış **15 tablolu ilişkisel bir üniversite veritabanı**: 14 bin öğrenci, 282 öğretim elemanı, 726 ders ve 9 akademik yılda
**490 bin ders kaydı**. Projede bu veritabanı SQL ile sorgulanıyor, aynı sorular pandas `merge` ile tekrar çözülüp sonuçların birebir
aynı çıktığı test ediliyor. Ardından gerçek bir öğrenci işleri biriminin soracağı altı soru istatistiksel olarak yanıtlanıyor.

![Özet](figures/00_ozet.png)

---

## İçindekiler

1. [Amaç](#1-amaç)
2. [Veritabanı tasarımı](#2-veritabanı-tasarımı)
3. [Veri nasıl üretildi?](#3-veri-nasıl-üretildi)
4. [SQL sorgu kataloğu](#4-sql-sorgu-kataloğu)
5. [SQL ↔ pandas: aynı soru, iki dil](#5-sql--pandas-aynı-soru-iki-dil)
6. [Bulgular](#6-bulgular)
7. [Hipotez tablosu: tahmin ve gerçek](#7-hipotez-tablosu-tahmin-ve-gerçek)
8. [Erken uyarı modeli](#8-erken-uyarı-modeli)
9. [Metodolojik dersler](#9-metodolojik-dersler)
10. [Sınırlılıklar](#10-sınırlılıklar)
11. [Kurulum ve kullanım](#11-kurulum-ve-kullanım)
12. [Proje yapısı](#12-proje-yapısı)

---

## 1. Amaç

Gerçek öğrenci verisi kişisel veri olduğu için paylaşılamaz. Bu projede amaç üç katmanlı:

| Katman | Ne öğreniliyor? |
|---|---|
| **Veritabanı tasarımı** | Normalizasyon, birincil/yabancı anahtar, çoka-çok ilişki (müfredat), kendine referans (ön koşul), `CHECK` kısıtları, indeks, görünüm (VIEW) |
| **SQL ve birleştirme** | `INNER/LEFT JOIN`, self-join, `GROUP BY/HAVING`, CTE, `NOT EXISTS`, pencere fonksiyonları (`ROW_NUMBER`, `RANK`, `LAG`, `NTILE`) ve her birinin pandas karşılığı |
| **Analiz** | Sabit etkiler modeli, rakip riskler (sağkalım), doğal deney, karıştırıcı değişken, zaman bazlı model doğrulama |

Verinin simülasyonla üretilmesinin büyük bir avantajı var: **gerçek parametreleri biliyoruz.** "Hocalar arasında not farkı ne kadar?"
sorusunun doğru cevabı simülasyonda 3,44 puan. Kullanılan yöntem 3,16 buluyorsa yöntem çalışıyor demektir. Gerçek veride bunu hiçbir
zaman göremezsiniz. Proje boyunca her tahmin, veriyi üreten gerçek değerle karşılaştırılıyor.

**Araştırma soruları**

| # | Soru |
|---|---|
| H1 | Genel not ortalaması (GANO) bölümden bölüme değişiyor mu? |
| H2 | Aynı dersi veren hocalar arasında not verme farkı var mı, ne kadar? |
| H3 | Not enflasyonu var mı? (aynı öğrenci, aynı ders, aynı hoca sabitken) |
| H4 | Ön koşul dersindeki başarı, sonraki dersin notunu gerçekten etkiliyor mu, yoksa ikisi de öğrencinin yeteneğinden mi geliyor? |
| H5 | Sabah 08:30 dersleri devamı düşürüyor mu? |
| H6 | Sosyal Destek Bursu okulu bırakmayı azaltıyor mu? |
| — | Okulu bırakacak öğrenciler 1. yılın sonunda önceden tespit edilebilir mi? |

---

## 2. Veritabanı tasarımı

![ER diyagramı](figures/01_er_diyagrami.png)

Şema [`sql/schema.sql`](sql/schema.sql) dosyasında; dört yardımcı görünüm [`sql/views.sql`](sql/views.sql) dosyasında.
GitHub'ın yerleşik Mermaid desteğiyle aynı şemanın etkileşimli özeti:

```mermaid
erDiagram
    faculties ||--o{ departments : "içerir"
    departments ||--o{ instructors : "kadro"
    departments ||--o{ students : "kayıtlı"
    departments ||--o{ curriculum : "müfredat"
    courses ||--o{ curriculum : "yer alır"
    courses ||--o{ prerequisites : "ön koşul"
    courses ||--o{ sections : "açılır"
    terms ||--o{ sections : "dönem"
    instructors ||--o{ sections : "verir"
    classrooms ||--o{ sections : "derslik"
    instructors ||--o{ students : "danışman"
    students ||--o{ enrollments : "alır"
    sections ||--o{ enrollments : "kayıt"
    grade_scale ||--o{ enrollments : "harf notu"
    students ||--o{ term_records : "dönem sonu"
    terms ||--o{ term_records : "dönem"
    students ||--o{ student_scholarships : "burs alır"
    scholarships ||--o{ student_scholarships : "verilir"
```

**Tasarım kararları**

- **`sections` (şube) ayrı tablo.** Bir ders aynı dönemde birden çok hocayla birden çok şube olarak açılabilir. Notlar dersle değil şubeyle
  ilişkilendirildiği için "hangi hoca, hangi saat, hangi derslik" bilgisi kaybolmaz. H2 ve H5 analizleri bu sayede mümkün.
- **`curriculum` çoka-çok.** Türk Dili, Atatürk İlkeleri ve Yabancı Dil dersleri 20 bölümün müfredatında ortak. Dersi her bölüm için
  kopyalamak yerine bağlantı tablosu kullanıldı.
- **`prerequisites` dersi kendisine bağlar** (self-referencing). Ön koşul zincirleri self-join ile sorgulanıyor.
- **İş kuralları kısıt olarak yazıldı.** Örneğin `CHECK ((status = 'aktif') = (exit_term_id IS NULL))`: aktif öğrencinin çıkış dönemi
  olamaz, mezunun olmak zorunda. Unvan, giriş puanı aralığı, harf notları da `CHECK` ile korunuyor. Testler bu kısıtların hatalı veriyi
  reddettiğini doğruluyor.
- **`term_records` türetilmiş ama saklanıyor.** Dönem ortalaması ve GANO ders kayıtlarından hesaplanabilir; ancak sınamalı/onur durumu
  o dönemin kurallarına göre verildiği için tarihsel kayıt olarak tutuluyor. `02_gano_dogrulama.sql` saklanan GANO'nun yeniden
  hesaplananla tutarlı olduğunu kontrol ediyor (14.026 öğrencinin tamamı tutarlı).

| Tablo | Satır | Açıklama |
|---|---:|---|
| `faculties` | 6 | 5 akademik fakülte + ortak dersler için rektörlük birimi |
| `departments` | 23 | 20 lisans programı + 3 ortak ders birimi |
| `instructors` | 282 | Unvan, bölüm, işe başlama yılı |
| `students` | 14.026 | 2016–2024 kohortları, giriş puanı, gelir grubu, danışman, durum |
| `courses` | 726 | Ortak, zorunlu, seçmeli ve bitirme dersleri; AKTS |
| `curriculum` | 840 | Bölüm × ders × yarıyıl |
| `prerequisites` | 221 | Ders → ön koşul dersi |
| `terms` | 18 | 2016-17 Güz → 2024-25 Bahar |
| `classrooms` | 66 | Derslik, amfi, laboratuvar, stüdyo; kapasite |
| `sections` | 10.258 | Ders × dönem × hoca × derslik × gün × saat |
| `enrollments` | 490.029 | Vize, final, devam, ham puan, harf notu, kaçıncı deneme |
| `term_records` | 99.630 | Öğrenci × dönem: AKTS, dönem ortalaması, GANO, akademik durum |
| `grade_scale` | 10 | AA … FF, DZ (devamsız) |
| `scholarships` / `student_scholarships` | 2 / 3.120 | Başarı bursu ve kura ile verilen ihtiyaç bursu |

---

## 3. Veri nasıl üretildi?

[`src/unidb/generate.py`](src/unidb/generate.py) tohumlanmış (seed = 2016) bir simülasyon; her çalıştırmada aynı veritabanını üretir.
Veritabanı repoya konmadı (~38 MB): `python -m unidb build` ile 15 saniyede oluşturuluyor. CI her çalıştırmada sıfırdan kuruyor.

Her öğrencinin gözlenmeyen bir **yeteneği**, **motivasyonu** ve (dar gelirlilerde daha olası) **çalışma durumu** var. Bir dersin puanı
şu bileşenlerden oluşuyor:

```
puan = taban + yetenek + motivasyon − ders zorluğu + hoca cömertliği
       + 0,30 × (devam − 89) + 0,40 × (yıl − 2016)                 ← not enflasyonu
       + 0,30 × (ön koşul dersindeki "şans")                        ← ön koşul aktarımı
       + 4 (tekrar alıyorsa) + gürültü
```

Devam oranını 08:30 dersleri (−6 puan) ve çalışmak (−11 puan) düşürüyor; %70'in altı **DZ**. Öğrenci her dönem müfredatına göre ders
seçiyor, ön koşulu sağlamadığı dersi alamıyor, kaldığı dersi tekrar ediyor. GANO 1,80'in altına inerse sınamalıya düşüyor. Okulu bırakma
riski GANO, 1. yıl, çalışma ve sınamalı olma ile artıyor. 14 yarıyılda bitiremeyenin ilişiği kesiliyor.

Sosyal Destek Bursu dar gelirli öğrenciler arasında **kura ile** dağıtılıyor (başvuranların %45'i kazanıyor) ve kazananın çalışma
zorunluluğunu ortadan kaldırıyor. Bu tasarım H6'daki doğal deneyin temeli.

Simülasyon gerçekçi olacak şekilde kalibre edildi: ortalama GANO 2,24 (mezunlarda 2,80), 4 yılda mezuniyet %23, 2016 kohortunda
okulu bırakma %38, harf notları AA %15 … FF %5, devamsızlıktan kalma %4.

---

## 4. SQL sorgu kataloğu

[`sql/queries/`](sql/queries) klasöründeki her dosya bir yönetim sorusunu yanıtlıyor; başlığında soru ve kullandığı SQL kavramları yazılı.
Sonuçlar [`reports/sorgu_sonuclari/`](reports/sorgu_sonuclari) klasörüne CSV olarak, örnek satırlarıyla birlikte
[`reports/rapor.md`](reports/rapor.md) dosyasına yazılıyor.

| Dosya | Soru | SQL kavramları |
|---|---|---|
| `01_bolum_ozeti` | Bölüm bazında öğrenci, mezun, ayrılan, giriş puanı ve GANO | `INNER/LEFT JOIN`, `GROUP BY`, `SUM(CASE…)` |
| `02_gano_dogrulama` | Saklanan GANO ders kayıtlarından hesaplananla tutarlı mı? | CTE, `ROW_NUMBER()`, iki kaynağı karşılaştırma |
| `03_ders_basari_oranlari` | En çok kalınan dersler hangileri? | çoklu `JOIN`, `HAVING` |
| `04_bolumun_en_zor_dersi` | Her bölümün en düşük ortalamalı zorunlu dersi | `RANK() OVER (PARTITION BY …)` |
| `05_hoca_ders_yuku` | Unvana göre ders yükü ve öğrenci sayısı | `COUNT(DISTINCT)` |
| `06_derslik_doluluk` | Derslik tiplerine göre doluluk oranı | görünüm üzerinden `JOIN`, `CASE` |
| `07_ders_tekrari` | Bir dersi en çok kaç kez alan öğrenciler | CTE, iç içe toplama |
| `08_onkosul_butunlugu` | Ön koşulunu geçmeden ders alan var mı? (0 olmalı) | `NOT EXISTS`, ilişkili alt sorgu |
| `09_donemlik_trend` | Dönem ortalamaları ve bir önceki aynı döneme göre değişim | `LAG()` |
| `10_kohort_mezuniyet` | Kohort bazında 4/5/6 yılda mezuniyet ve ayrılma | hesaplanmış alanlar, kohort analizi |
| `11_danisman_yuku` | Danışman başına öğrenci, çeyrekliklere göre | `NTILE(4)` |
| `12_sinamali_ogrenciler` | Bölümlerde sınamalı öğrenci oranı | son dönemi `MAX` alt sorgusuyla bulma |
| `13_burs_ve_basari` | Burs türüne ve gelir grubuna göre GANO ve ayrılma | `LEFT JOIN`, `COALESCE` |
| `14_ders_saati_ve_devam` | Ders saatine göre devam ve DZ oranı | `GROUP BY` |
| `15_bolum_birincileri` | Her bölümün ilk 3 mezunu | `ROW_NUMBER()` ile "ilk N" problemi |

Örnek: bölümün en zor dersi (`04`):

```sql
WITH ders_ort AS (
    SELECT c.department_id, c.code, c.name, COUNT(*) AS kayit, AVG(e.score) AS ort
    FROM enrollments e
    JOIN sections s ON s.section_id = e.section_id
    JOIN courses c  ON c.course_id = s.course_id
    WHERE c.category = 'zorunlu'
    GROUP BY c.course_id
)
SELECT d.name AS bolum, r.code AS ders_kodu, r.name AS en_zor_ders, ROUND(r.ort, 1) AS ort_puan
FROM (SELECT *, RANK() OVER (PARTITION BY department_id ORDER BY ort) AS sira FROM ders_ort) r
JOIN departments d ON d.department_id = r.department_id
WHERE r.sira = 1
ORDER BY r.ort;
```

| bolum | ders_kodu | en_zor_ders | ort_puan |
|---|---|---|---:|
| Fizik | FIZ102 | Matematik I | 54,8 |
| İnşaat Mühendisliği | INS102 | Fizik I | 59,2 |
| İktisat | IKT102 | Matematik I | 59,7 |

Kohort bazında mezuniyet (`10`), yüzde:

| Kohort | Öğrenci | 4 yılda mezun | 5 yılda | 6 yılda | Ayrılan |
|---|---:|---:|---:|---:|---:|
| 2016 | 1.583 | 20,2 | 38,9 | 50,5 | 38,2 |
| 2017 | 1.570 | 22,8 | 42,2 | 53,4 | 38,6 |
| 2018 | 1.509 | 21,8 | 41,0 | 51,7 | 35,7 |

---

## 5. SQL ↔ pandas: aynı soru, iki dil

[`notebooks/01_sql_ve_pandas.ipynb`](notebooks/01_sql_ve_pandas.ipynb) her birleştirme türünü önce SQL, sonra pandas ile yazıp
`assert_frame_equal` ile karşılaştırıyor.

| SQL | pandas |
|---|---|
| `JOIN … ON a.id = b.id` | `a.merge(b, on="id", validate="many_to_one")` |
| `LEFT JOIN` + `COALESCE(x, 0)` | `merge(how="left")` + `fillna(0)` |
| self-join (`courses c JOIN courses p`) | aynı tabloyu `rename` edip kendisiyle `merge` |
| `ROW_NUMBER() OVER (PARTITION BY s ORDER BY t DESC)` | `sort_values("t").drop_duplicates("s", keep="last")` |
| `RANK() OVER (PARTITION BY d ORDER BY x)` | `groupby("d")["x"].rank(method="min")` |
| `LAG(x) OVER (PARTITION BY g ORDER BY t)` | `groupby("g")["x"].shift()` |
| `NOT EXISTS (…)` | `merge(how="left", indicator=True)` → `_merge == "left_only"` |

**Küçük ama öğretici bir tuzak: yuvarlama.** GANO'yu SQL görünümü `ROUND(x, 2)` ile, pandas `round(2)` ile hesaplayınca 533 öğrencide
0,01 fark çıktı. pandas yarımları çift sayıya yuvarlıyor (0,125 → 0,12), SQLite ise sayının bellekteki tam ikili değerini yarımı
yukarı yuvarlıyor (0,125 → 0,13; ama 2,675 bellekte 2,67499… olduğu için 2,67). `x*100 + 0,5` hilesi de çarpma hatası yüzünden 226 öğrencide tutmadı. Çözüm,
double değeri `Decimal` ile tam açılımına çevirip `ROUND_HALF_UP` uygulamak oldu. Şimdi 14.026 öğrencinin tamamında fark **0**; bu
bir test olarak CI'da korunuyor.

---

## 6. Bulgular

### 6.1 Öğrenci akışı: kim mezun oluyor, kim ayrılıyor?

![Öğrenci akışı](figures/02_ogrenci_akisi.png)

Mezuniyet oranını basitçe "mezun / toplam" diye hesaplamak yanıltır: 2019 sonrası kohortlar hâlâ okuyor. Ayrılanları "sansürlü"
saymak (Kaplan–Meier) da yanlış, çünkü ayrılan biri bir daha mezun olamaz. Doğru çerçeve **rakip riskler**: mezuniyet ve ayrılma
birbirini dışlayan iki olay, hâlâ okuyanlar gözlem sonunda sansürleniyor (Aalen–Johansen kümülatif insidans tahmincisi).

- 8. yarıyıl sonunda (4 yıl) **%23** mezun, %15 ayrılmış.
- 6 yılın sonunda %54 mezun. 14. yarıyılın sonundaki sıçrama azami sürenin dolması: ilişiği kesilenler.
- Fen-Edebiyat fakültesi belirgin şekilde geride (%53, Eğitim %69). Fizik, Kimya, Tarih ve Matematik gibi giriş puanı düşük, temel
  dersleri zor bölümler ortalamayı aşağı çekiyor (bkz. 6.2).

### 6.2 Bölümler: farkın asıl kaynağı bölüm içinde

![Bölümler](figures/03_bolumler.png)

**H1 · Kruskal–Wallis** H = 304, p < 0,001, ama **ε² = 0,033**: bölüm, GANO'daki sıra varyansının yalnızca %3,3'ünü açıklıyor.
İstatistiksel olarak anlamlı, pratikte küçük bir etki. Medyan GANO en düşük Fizik'te (1,91), en yüksek Bilgisayar Mühendisliği'nde (2,57).
Bölümlerin ortalama giriş puanı ile ortalama GANO'su arasında güçlü bir sıra korelasyonu var (**ρ = 0,78**): yüksek puanlı bölümlerin
öğrencileri, dersleri daha zor olsa da daha yüksek ortalama yapıyor. Kutuların genişliği asıl mesajı veriyor: neredeyse her bölümde öğrencilerin %80'i 1 ile 3,5 arasına
yayılıyor.

### 6.3 Hoca etkisi: aynı ders, farklı not

![Hoca etkisi](figures/04_hoca_etkisi.png)

Bir hocanın öğrencilerinin notu yüksekse bu hocanın cömert olduğunu mu, yoksa iyi öğrencilerin onun şubesini seçtiğini mi gösterir?
Bunu ayırmak için **yüksek boyutlu sabit etkiler modeli** kullanıldı:

```
puan = öğrenci etkisi + ders etkisi + hoca etkisi + β·yıl + γ·devam + δ·tekrar + hata
```

Öğrenci etkisi yeteneği, ders etkisi zorluğu emiyor; geriye kalan hoca etkisi saf not verme farkı. 490 bin gözlem ve ~15 bin sabit etki
için kukla değişken matrisi kurmak yerine **dönüşümlü izdüşüm** (alternating projections) ile değişkenler üç gruptan arındırılıyor,
eğimler Frisch–Waugh–Lovell teoremiyle bulunuyor, sabit etkiler geri-uydurmayla çözülüyor (~3 saniye).

**H2** · Hoca etkisinin standart sapması **3,16 puan** (Wald χ², p < 0,001). En cömert %10 ile en katı %10 arasında **8,4 puan** fark
var; bu, bir harf notu aralığından (5 puan) büyük. Toplam puan varyansının %4,8'i hocadan geliyor.

**Doğrulama:** Tahmin edilen hoca etkileri ile simülasyondaki gerçek değerler arasındaki korelasyon **r = 0,96**. Tahmini standart
sapma 3,16, gerçek 3,44. Hafif küçülme bekleniyor: az öğrencisi olan hocaların etkisi ortalamaya doğru çekiliyor.

### 6.4 Not enflasyonu

![Not enflasyonu](figures/05_not_enflasyonu.png)

**H3** · Aynı öğrenci, aynı ders ve aynı hoca sabitken notlar yılda **+0,48 puan** artıyor (%95 GA 0,40–0,56). Gerçek değer 0,40 ve
güven aralığının içinde. Sekiz yılda yaklaşık 4 puan, neredeyse bir harf notu.

Ham yıllık ortalama artışın yalnızca yarısını gösteriyor (+1,7). Sebep **bileşim etkisi**: 2016-17'de yalnızca 1. sınıflar varken
sonraki yıllarda ortalamaya farklı sınıf düzeyleri, dersler ve tekrar eden öğrenciler karışıyor. Sabit etkiler bu karışımı temizliyor.
Tahminin neden yalnızca ön koşulsuz derslerle yapıldığı [9. bölümde](#9-metodolojik-dersler) anlatılıyor.

### 6.5 Ön koşul dersleri gerçekten işe yarıyor mu?

![Ön koşul](figures/06_onkosul.png)

**H4** · Ham ilişki güçlü: ön koşul dersinde +10 puan, sonraki derste **+7,0 puanla** birlikte gidiyor. Ama iyi öğrenci iki derste de iyi.
Öğrencinin bu iki ders dışındaki tüm derslerdeki ortalaması (yetenek göstergesi) kontrol edilince etki **+3,0 puana** iniyor
(%95 GA 3,0–3,1, öğrenci kümeli standart hata). İlişkinin **%57'si yetenekten**, kalanı ön koşul dersinin kendisinden geliyor.
Simülasyondaki aktarım parametresi de 0,30.

### 6.6 Sabah dersleri

![Ders saati](figures/07_ders_saati.png)

**H5** · 08:30 derslerinde ortalama devam **5,6 puan** düşük (gerçek: 6; Mann–Whitney U, Cliff's δ = −0,35, orta etki). Ortalama fark
küçük görünse de asıl etki eşikte: %70 devam sınırının altına düşüp **devamsızlıktan kalma** 08:30'da %8,6, diğer saatlerde %2,5
(**3,4 kat**). Şubeler saatlere rastgele atandığı için bu fark nedensel okunabilir.
Pratik öneri: zorunlu ve yüksek kalma oranlı dersleri 08:30'a koymamak.

### 6.7 Burs okulu bırakmayı azaltıyor mu? Doğal deney

![Burs deneyi](figures/08_burs_deneyi.png)

Bu projenin en öğretici bulgusu. Burslu ve bursuz öğrencileri doğrudan karşılaştırınca fark **yalnızca 1,3 puan**: burs neredeyse
işe yaramıyor gibi görünüyor. Ama Sosyal Destek Bursu yalnızca dar gelirlilere veriliyor ve dar gelir kendi başına güçlü bir risk faktörü.
Saf karşılaştırma, düşük riskli bursuz öğrencilerle yüksek riskli burslu öğrencileri karşılaştırıyor (**karıştırıcı değişken**).

Doğru karşılaştırma için burs kurasından yararlanıldı. Kuraya giren dar gelirli öğrenciler arasında kazananlar ve kaybedenler
yalnızca şansla ayrılıyor, yani bir **randomize deney** gibi karşılaştırılabilirler:

**H6** · Ayrılma oranı kurayı kazananlarda **%33,3**, kaybedenlerde **%51,5**. Risk farkı **−18,2 puan** (%95 GA −22,6 ile −13,8;
χ² = 62, p < 0,001). Her **5 bursta bir** öğrenci okulda kalıyor (NNT ≈ 5,5).

### 6.8 Ders programı

![Ders programı](figures/11_ders_programi.png)

Şubelerin %30'u 10:30'da, en az şube 15:30'da açılıyor. Derslik doluluğu (`06_derslik_doluluk.sql`) laboratuvar ve stüdyolarda %90'a
yaklaşırken amfilerde %62'de kalıyor: amfi kapasitesi fazla, uygulama mekânı darboğaz.

---

## 7. Hipotez tablosu: tahmin ve gerçek

Altı testin p değerleri Holm yöntemiyle çoklu karşılaştırma için düzeltildi; hepsi düzeltme sonrasında da p < 0,001.

| # | Hipotez | Yöntem | Tahmin | Simülasyondaki gerçek | Sonuç |
|---|---|---|---|---|---|
| H1 | GANO bölüme göre farklı | Kruskal–Wallis | ε² = 0,033 (küçük) | — | ✅ Anlamlı ama küçük |
| H2 | Hocalar arasında not farkı var | Sabit etkiler + Wald χ² | std 3,16 puan, r = 0,96 | 3,44 | ✅ Gerçeği buluyor |
| H3 | Not enflasyonu var | Sabit etkiler | 0,48 / yıl [0,40; 0,56] | 0,40 | ✅ GA gerçeği kapsıyor |
| H4 | Ön koşul gerçekten katkı sağlıyor | OLS, kümeli SH | 0,30 (saf: 0,70) | 0,30 | ✅ Yetenek ayrıştırıldı |
| H5 | 08:30'da devam düşük | Mann–Whitney U | −5,6 puan, δ = −0,35 | −6,0 | ✅ |
| H6 | Burs okulu bırakmayı azaltıyor | Doğal deney, χ² | −18,2 puan [−22,6; −13,8] | (yapısal) | ✅ Saf karşılaştırma gizliyordu |

Testlerin tam yorumları: [`reports/rapor.md`](reports/rapor.md) · makine tarafından okunabilir sonuçlar: [`reports/results.json`](reports/results.json)

---

## 8. Erken uyarı modeli

**Soru:** 1. yılın sonunda elimizdeki bilgiyle, sonraki iki yıl içinde (6. yarıyıla kadar) okulu bırakacak öğrencileri tespit
edebilir miyiz? Danışmanlar bu listeyle öğrencilere erken ulaşabilir.

- **Özellikler** tek bir SQL sorgusuyla (üç CTE) çıkarılıyor: 1. yıl GANO'su, kazanılan AKTS, kalınan ve devamsızlıktan kalınan ders
  sayısı, devam ortalaması, güzden bahara not değişimi, giriş puanı, burs, gelir grubu, fakülte. **Cinsiyet bilerek dışarıda
  bırakıldı**: model öğrencilere cinsiyetlerine göre farklı davranmamalı.
- **Zaman bazlı doğrulama:** 2016–2019 kohortlarıyla eğitim, 2020–2022 kohortlarında test. Rastgele bölme, modelin geleceği
  görmesine izin verirdi.
- Pozitif oran %5,6 (dengesiz sınıf), bu yüzden ana ölçüt **PR-AUC** ve "en riskli %10'luk dilimde kaç ayrılanı yakalıyoruz".

![Erken uyarı](figures/09_erken_uyari.png)

| Model | ROC-AUC | PR-AUC | Brier | En riskli %10: kesinlik | yakalanan ayrılanlar | kaldıraç |
|---|---:|---:|---:|---:|---:|---:|
| **Referans: yalnızca 1. yıl GANO** | **0,744** | **0,173** | — | **%20,9** | **%37,5** | **3,75×** |
| Lojistik regresyon | 0,737 | 0,171 | 0,050 | %20,2 | %36,2 | 3,63× |
| Gradyan artırma (HistGB) | 0,740 | 0,168 | 0,050 | %19,3 | %34,6 | 3,46× |

**Dürüst sonuç: makine öğrenmesi, "1. yıl GANO'su düşük olan risklidir" kuralını geçemedi.** Bu bir başarısızlık değil, önemli bir
bulgu: veritabanındaki 1. yıl bilgisinin neredeyse tamamı GANO'da toplanmış. Kalan sinyalin büyük kısmı (öğrencinin çalışıp
çalışmadığı gibi) veritabanında hiç kaydedilmiyor. Pratik çıkarımlar:

1. Bir danışmanın GANO'ya göre sıraladığı liste, karmaşık bir modelle aynı işi görüyor ve açıklaması çok daha kolay.
2. Daha iyi erken uyarı için daha karmaşık model değil, **daha fazla veri** gerekiyor (çalışma durumu, ders dışı yükler, ilk haftalardaki devam).
3. Modeller iyi kalibre (Brier 0,050): tahmin edilen risk gerçekleşen orana yakın, yani "riski %20" demek gerçekten %20 anlamına geliyor.

![Risk faktörleri](figures/10_risk_faktorleri.png)

Lojistik regresyon katsayıları yönleri doğru buluyor: düşük GANO (1 std artış başına risk 0,58×) ve kalınan ders sayısı (1,41×) en
güçlü sinyaller; iki burs türü de riski azaltıyor. Test kohortunun en riskli 200 öğrencisi
[`reports/erken_uyari_listesi.csv`](reports/erken_uyari_listesi.csv) dosyasında.

---

## 9. Metodolojik dersler

**1. Ön koşullu derslerde enflasyon tahmini yanlı çıkıyor.** Sabit etkiler modeli tüm derslerle kurulunca yıllık enflasyon
**0,56** çıktı; gerçek 0,40 ve güven aralığı (±0,08) gerçeği kapsamıyordu. Teşhis için simülasyon parametreleri tek tek sıfırlandı:

| Simülasyon | Gerçek enflasyon | Tahmin (tüm dersler) |
|---|---:|---:|
| Varsayılan | 0,40 | 0,56 |
| Enflasyon 0 | 0,00 | 0,18 |
| Enflasyon 0, ön koşul aktarımı 0 | 0,00 | 0,02 |

Yanlılığın kaynağı ön koşul aktarımı: öğrencinin ön koşul dersindeki "şanslı" puanı sonraki derse taşınıyor. Öğrenci sabit etkisi
bunu yakalayamıyor, çünkü etki öğrencinin ileriki yıllarındaki derslerde birikiyor ve yıl değişkeniyle ilişkili hâle geliyor.
**Çözüm:** enflasyonu yalnızca ön koşulu olmayan derslerde tahmin etmek → **0,48** [0,40; 0,56]. Enflasyonun 0 olduğu simülasyonda bu
yöntem 0,06 ± 0,04 veriyor. Gerçek veride bu teşhis yapılamazdı; simülasyonun değeri burada ortaya çıkıyor.

**2. Saf karşılaştırma karıştırıcı değişken yüzünden etkiyi gizleyebilir** (H6). Burs etkisi saf karşılaştırmada −1,3, doğal deneyde
−18,2 puan.

**3. "Anlamlı" ≠ "önemli"** (H1). 9 bin öğrencide p < 0,001 neredeyse kaçınılmaz; ε² = 0,033 asıl hikâyeyi anlatıyor.

**4. Basit referans modeli her zaman kurun** (erken uyarı). Referans olmasaydı ROC-AUC 0,74 "iyi bir model" gibi görünürdü.

---

## 10. Sınırlılıklar

- **Veri simülasyondur.** Gerçek kişi ve kurumlarla ilgisi yoktur. Bulgular, simülasyona konan varsayımların yöntemlerle geri
  bulunup bulunamadığını gösterir; gerçek bir üniversite hakkında iddia değildir. Parametreler Türk üniversitelerine ait kamuya açık
  genel örüntülere (mezuniyet süreleri, not dağılımı) benzeyecek şekilde kalibre edildi.
- Sabit etkiler modelinin standart hataları gözlemlerin bağımsız olduğunu varsayıyor; öğrenci düzeyinde kümelenme hesaba katılsaydı
  güven aralıkları biraz genişlerdi.
- Hoca etkisi tahmini, hocaların öğrencilere rastgele atandığı varsayımına dayanıyor. Gerçek hayatta öğrenciler kolay not veren hocayı
  seçebilir; bu durumda öğrenci sabit etkisi bunu kısmen düzeltir.
- Erken uyarı modeli tek bir üniversite simülasyonunda doğrulandı. Gerçek uygulamada adalet ölçütleri (gelir grubuna göre hata
  oranları) ayrıca izlenmeli.

---

## 11. Kurulum ve kullanım

```bash
git clone https://github.com/FerhatAkyuz/university-database-analysis.git
cd university-database-analysis
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt -e .

python -m unidb build                 # veritabanını kur (~15 sn) → data/university.db
python -m unidb sql                   # sorgu kataloğunu listele
python -m unidb sql 04                # tek bir sorguyu çalıştır
python -m unidb run                   # tüm analiz: sorgular, testler, model, grafikler, rapor (~40 sn)
python -m unidb summary               # son çalıştırmanın özeti
pytest                                # 43 test
```

Veritabanını herhangi bir SQLite istemcisiyle (DB Browser for SQLite, DBeaver, VS Code SQLite eklentisi) açıp sorguları kendiniz
deneyebilirsiniz.

---

## 12. Proje yapısı

```
university-database-analysis/
├── sql/
│   ├── schema.sql              # 15 tablo, kısıtlar, indeksler
│   ├── views.sql               # 4 görünüm (son deneme, GANO, şube istatistikleri…)
│   └── queries/                # 15 belgelenmiş analiz sorgusu
├── src/unidb/
│   ├── catalog.py              # fakülte, bölüm, ders, derslik, not ölçeği tanımları
│   ├── config.py               # yollar, simülasyon parametreleri (TRUTH)
│   ├── generate.py             # tohumlanmış veri üretimi → SQLite
│   ├── db.py                   # bağlantı, sorgu kataloğu
│   ├── analysis.py             # pandas birleştirmeleri, GANO, rakip riskler
│   ├── stats.py                # H1–H6, sabit etkiler modeli
│   ├── model.py                # erken uyarı (SQL özellikleri + scikit-learn)
│   ├── viz.py                  # ER diyagramı ve tüm grafikler
│   ├── pipeline.py / report.py # uçtan uca akış, Markdown rapor
│   └── __main__.py             # CLI
├── notebooks/01_sql_ve_pandas.ipynb
├── figures/                    # 12 grafik (2400 px)
├── reports/                    # rapor.md, results.json, sorgu sonuçları, erken uyarı listesi
├── tests/                      # şema, SQL, istatistik ve model testleri
└── .github/workflows/ci.yml    # Python 3.10–3.12, veritabanını sıfırdan kurar
```

---

Ferhat Akyüz · MIT Lisansı
