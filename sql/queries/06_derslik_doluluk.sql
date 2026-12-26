-- Soru: Derslik türlerine göre ortalama doluluk oranı nedir? Hangi derslikler kapasitesinin üstünde kullanılıyor?
-- Kavramlar: view üzerinden JOIN, oran hesabı, CASE ile kategorileme
SELECT r.room_type                                                  AS derslik_turu,
       COUNT(*)                                                     AS sube,
       ROUND(AVG(v.students * 1.0 / r.capacity) * 100, 1)           AS ort_doluluk,
       SUM(CASE WHEN v.students > r.capacity THEN 1 ELSE 0 END)     AS kapasite_asimi,
       SUM(CASE WHEN v.students * 1.0 / r.capacity < 0.4 THEN 1 ELSE 0 END) AS yuzde40_alti
FROM v_section_stats v
JOIN classrooms r ON r.classroom_id = v.classroom_id
GROUP BY r.room_type
ORDER BY ort_doluluk DESC;
