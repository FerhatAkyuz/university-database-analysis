-- Soru: Son dönemde sınamalı (GANO < 1,80) duruma düşen aktif öğrenciler bölümlere göre ne kadar?
-- Kavramlar: en son dönemi bulmak için MAX alt sorgusu, oran
SELECT d.name AS bolum,
       COUNT(*) AS aktif_ogrenci,
       SUM(CASE WHEN tr.standing = 'sınamalı' THEN 1 ELSE 0 END) AS sinamali,
       ROUND(AVG(CASE WHEN tr.standing = 'sınamalı' THEN 1.0 ELSE 0 END) * 100, 1) AS sinamali_orani,
       SUM(CASE WHEN tr.standing IN ('onur', 'yüksek onur') THEN 1 ELSE 0 END) AS onur_listesi
FROM term_records tr
JOIN students s    ON s.student_id = tr.student_id AND s.status = 'aktif'
JOIN departments d ON d.department_id = s.department_id
WHERE tr.term_id = (SELECT MAX(term_id) FROM term_records)
GROUP BY d.name
ORDER BY sinamali_orani DESC;
