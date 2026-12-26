-- Soru: Burs türlerine ve gelir grubuna göre öğrencilerin GANO ve ayrılma oranları nedir?
-- Kavramlar: LEFT JOIN ile "bursu olmayanları" da tutmak, COALESCE
SELECT s.income_group                                          AS gelir_grubu,
       COALESCE(sc.name, 'Bursu yok')                          AS burs,
       COUNT(*)                                                AS ogrenci,
       ROUND(AVG(g.gpa), 2)                                    AS ort_gano,
       ROUND(AVG(CASE WHEN s.status = 'ayrıldı' THEN 1.0 ELSE 0 END) * 100, 1) AS ayrilma_orani
FROM students s
LEFT JOIN student_scholarships ss ON ss.student_id = s.student_id
LEFT JOIN scholarships sc         ON sc.scholarship_id = ss.scholarship_id
LEFT JOIN v_student_gpa g         ON g.student_id = s.student_id
WHERE s.cohort_year <= 2021
GROUP BY s.income_group, burs
ORDER BY s.income_group, burs;
