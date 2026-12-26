-- Soru: Dönem dönem geçme oranı ve ortalama puan nasıl değişti? Bir önceki aynı döneme (Güz→Güz) göre fark?
-- Kavramlar: LAG() pencere fonksiyonu, PARTITION BY season
WITH donem AS (
    SELECT t.term_id, t.academic_year, t.season,
           COUNT(*)                     AS kayit,
           AVG(e.score)                 AS ort_puan,
           AVG(g.is_passing)            AS gecme
    FROM enrollments e
    JOIN sections s    ON s.section_id = e.section_id
    JOIN terms t       ON t.term_id = s.term_id
    JOIN grade_scale g ON g.letter = e.letter_grade
    GROUP BY t.term_id
)
SELECT academic_year AS akademik_yil, season AS donem, kayit,
       ROUND(ort_puan, 2)                                                     AS ort_puan,
       ROUND(ort_puan - LAG(ort_puan) OVER (PARTITION BY season ORDER BY term_id), 2) AS gecen_yila_fark,
       ROUND(gecme * 100, 1)                                                  AS gecme_orani
FROM donem
ORDER BY term_id;
