-- Soru: Her kohortun ne kadarı 4, 5 ve 6 yılda mezun oldu? Ne kadarı ayrıldı?
-- Kavramlar: hesaplanmış alanlar, LEFT JOIN, kohort analizi
SELECT s.cohort_year                                                         AS kohort,
       COUNT(*)                                                              AS ogrenci,
       ROUND(AVG(CASE WHEN s.status = 'mezun' AND s.exit_term_id - (2 * (s.cohort_year - 2016) + 1) < 8  THEN 1.0 ELSE 0 END) * 100, 1) AS mezun_4_yil,
       ROUND(AVG(CASE WHEN s.status = 'mezun' AND s.exit_term_id - (2 * (s.cohort_year - 2016) + 1) < 10 THEN 1.0 ELSE 0 END) * 100, 1) AS mezun_5_yil,
       ROUND(AVG(CASE WHEN s.status = 'mezun' AND s.exit_term_id - (2 * (s.cohort_year - 2016) + 1) < 12 THEN 1.0 ELSE 0 END) * 100, 1) AS mezun_6_yil,
       ROUND(AVG(CASE WHEN s.status IN ('ayrıldı', 'ilişiği kesildi') THEN 1.0 ELSE 0 END) * 100, 1) AS ayrilan,
       ROUND(AVG(CASE WHEN s.status = 'aktif' THEN 1.0 ELSE 0 END) * 100, 1) AS hala_aktif
FROM students s
GROUP BY s.cohort_year
ORDER BY s.cohort_year;
