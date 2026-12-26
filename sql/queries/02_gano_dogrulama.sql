-- Soru: View ile hesaplanan GANO, dönem kayıtlarındaki son GANO ile tutarlı mı?
-- Kavramlar: CTE, pencere fonksiyonu (ROW_NUMBER), iki kaynağın karşılaştırılması
WITH son_kayit AS (
    SELECT student_id, cumulative_gpa,
           ROW_NUMBER() OVER (PARTITION BY student_id ORDER BY term_id DESC) AS rn
    FROM term_records
)
SELECT COUNT(*)                                        AS ogrenci,
       SUM(CASE WHEN ABS(v.gpa - k.cumulative_gpa) <= 0.011 THEN 1 ELSE 0 END) AS tutarli,
       ROUND(MAX(ABS(v.gpa - k.cumulative_gpa)), 3)    AS en_buyuk_fark
FROM v_student_gpa v
JOIN son_kayit k ON k.student_id = v.student_id AND k.rn = 1;
