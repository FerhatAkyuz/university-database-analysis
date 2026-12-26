-- Soru: Her bölümün zorunlu dersleri arasında en düşük ortalamaya sahip ders hangisi?
-- Kavramlar: pencere fonksiyonu RANK() OVER (PARTITION BY …), alt sorgudan filtreleme
WITH ders_ort AS (
    SELECT c.department_id, c.code, c.name, COUNT(*) AS kayit, AVG(e.score) AS ort
    FROM enrollments e
    JOIN sections s ON s.section_id = e.section_id
    JOIN courses c  ON c.course_id = s.course_id
    WHERE c.category = 'zorunlu'
    GROUP BY c.course_id
)
SELECT d.name AS bolum, r.code AS ders_kodu, r.name AS en_zor_ders, ROUND(r.ort, 1) AS ort_puan, r.kayit
FROM (SELECT *, RANK() OVER (PARTITION BY department_id ORDER BY ort) AS sira FROM ders_ort) r
JOIN departments d ON d.department_id = r.department_id
WHERE r.sira = 1
ORDER BY r.ort;
