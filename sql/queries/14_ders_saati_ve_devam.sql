-- Soru: Dersin saati devam oranını ve notu etkiliyor mu?
-- Kavramlar: GROUP BY ile basit karşılaştırma (istatistiksel test Python'da)
SELECT s.start_time                                AS ders_saati,
       COUNT(*)                                    AS kayit,
       ROUND(AVG(e.attendance_pct), 1)             AS ort_devam,
       ROUND(AVG(CASE WHEN e.letter_grade = 'DZ' THEN 1.0 ELSE 0 END) * 100, 2) AS devamsizliktan_kalan,
       ROUND(AVG(e.score), 1)                      AS ort_puan
FROM enrollments e
JOIN sections s ON s.section_id = e.section_id
GROUP BY s.start_time
ORDER BY s.start_time;
