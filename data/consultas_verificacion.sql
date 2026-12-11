-- Consultas para verificar cada cifra de la app y de la presentación.
-- Se corren en DuckDB desde la carpeta del repositorio:
--   duckdb -c ".read consultas_verificacion.sql"
-- o en Python, con duckdb.sql() para cada consulta.
-- Fuente: SIAP, Cierre de la producción pecuaria 2025, nivel municipal (archivo original, sin cambios).

CREATE OR REPLACE VIEW siap AS
SELECT * FROM read_csv('data/siap_cierre_pecuario_2025.csv', encoding = 'latin-1');

CREATE OR REPLACE VIEW cerdo_pie AS
SELECT * FROM siap
WHERE Nomespecie = 'Porcino' AND Nomproducto = 'Ganado en Pie'
  AND Nomestado IN ('Yucatán', 'Campeche', 'Quintana Roo', 'Tabasco', 'Chiapas');

-- Cifra 1. Producción total del Sureste: 439,700 t de cerdo en pie en 259 municipios
--          (262 registros: Calakmul, Escárcega y Ocosingo aparecen en dos DDR)
SELECT ROUND(SUM(Volumen)) AS ton_en_pie, COUNT(*) AS registros,
       COUNT(DISTINCT (Cveestado, Cvempio)) AS municipios FROM cerdo_pie;

-- Cifra 2. Producción por estado (Yucatán 304,107 t, Chiapas 99,192 t, etc.)
SELECT Nomestado, ROUND(SUM(Volumen)) AS ton_en_pie FROM cerdo_pie GROUP BY 1 ORDER BY 2 DESC;

-- Cifra 3. El DDR Mérida produce el 45% del cerdo del Sureste (199,238 t)
--          y el DDR Tuxtla Gutiérrez es el segundo (55,636 t)
SELECT Nomestado, Nomddr, ROUND(SUM(Volumen)) AS ton_en_pie,
       ROUND(100 * SUM(Volumen) / SUM(SUM(Volumen)) OVER (), 1) AS pct_sureste
FROM cerdo_pie GROUP BY 1, 2 ORDER BY 3 DESC LIMIT 10;

-- Cifra 4. Mercado de alimento con conversión 2.8: 1,231,159 t/año en el Sureste
--          y 557,867 t/año en el DDR Mérida
SELECT ROUND(SUM(Volumen) * 2.8) AS alimento_sureste_t,
       ROUND(SUM(Volumen) FILTER (WHERE Nomddr = 'Mérida' AND Nomestado = 'Yucatán') * 2.8) AS alimento_ddr_merida_t
FROM cerdo_pie;

-- Cifra 5. Punto de quiebre: la zona #1 cambia si más del 72% del DDR Mérida es cautivo
--          (1 − producción DDR Tuxtla / producción DDR Mérida)
SELECT ROUND(100 * (1 - SUM(Volumen) FILTER (WHERE Nomddr = 'Tuxtla Gutiérrez')
                      / SUM(Volumen) FILTER (WHERE Nomddr = 'Mérida' AND Nomestado = 'Yucatán')), 1) AS pct_quiebre
FROM cerdo_pie;

-- Cifra 6. Cerdos sacrificados en el Sureste en 2025: 4,116,941 cabezas
SELECT SUM(Asacrificado) AS cerdos FROM siap
WHERE Nomespecie = 'Porcino' AND Nomproducto = 'Carne'
  AND Nomestado IN ('Yucatán', 'Campeche', 'Quintana Roo', 'Tabasco', 'Chiapas');

-- Cifra 7. Los 10 municipios con más producción (Jiquipilas, Chis., es el #1 con 34,524 t)
SELECT Nomestado, Nomddr, Nommunicipio, ROUND(Volumen) AS ton_en_pie
FROM cerdo_pie ORDER BY Volumen DESC LIMIT 10;

-- Cifra 8. Tamaño de las dos zonas recomendadas
--          DDR Mérida: 52 municipios, 199,238 t, 1,849,808 cerdos, valor en pie de $10,072 millones
--          Centro de Chiapas (DDR Tuxtla Gutiérrez + Villa Flores): 29 municipios, 74,351 t, 722,312 cerdos
SELECT p.Nomestado, p.Nomddr, COUNT(DISTINCT p.Cvempio) AS municipios, ROUND(SUM(p.Volumen)) AS ton_en_pie,
       SUM(c.Asacrificado) AS cerdos, ROUND(SUM(p.Valor) / 1000) AS valor_millones_pesos,
       ROUND(SUM(p.Volumen) * 2.8) AS alimento_t
FROM cerdo_pie p
JOIN siap c ON c.Cveestado = p.Cveestado AND c.Cvempio = p.Cvempio AND c.Cveddr = p.Cveddr
           AND c.Nomespecie = 'Porcino' AND c.Nomproducto = 'Carne'
WHERE p.Nomddr IN ('Mérida', 'Tuxtla Gutiérrez', 'Villa Flores')
GROUP BY 1, 2 ORDER BY 4 DESC;

-- ============ VARIABLES NUEVAS: crecimiento, competencia y flete ============

-- Cifra 9. Crecimiento anual 2020–2023 por DDR del Sureste (Valladolid 6.1%, Mérida 2.1%, Tuxtla Gutiérrez 7.1%)
SELECT ddr, t2020, t2023, ROUND(100 * (POWER(t2023 / t2020, 1.0 / 3) - 1), 1) AS crecimiento_pct
FROM read_csv('data/siap_porcino_ddr_2020_2024.csv')
WHERE cve_ent IN (4, 7, 23, 27, 31) ORDER BY t2023 DESC LIMIT 10;

-- Cifra 10. Saltos de registro: Mérida 127,702 → 193,247 t (2023 → 2024) y Tuxtla Gutiérrez 8,021 → 55,636 t (2024 → 2025)
SELECT h.ddr, h.t2023, h.t2024, ROUND(SUM(s.Volumen), 1) AS t2025
FROM read_csv('data/siap_porcino_ddr_2020_2024.csv') h
JOIN siap s ON s.Cveestado = h.cve_ent AND s.Cveddr = h.cve_ddr
           AND s.Nomespecie = 'Porcino' AND s.Nomproducto = 'Ganado en Pie'
WHERE h.ddr IN ('Mérida', 'Tuxtla Gutiérrez', 'Valladolid') GROUP BY ALL;

-- Cifra 11. Fábricas de alimento para animales (DENUE, SCIAN 311110) por estado del Sureste
--           Yucatán 21, Chiapas 14, Campeche 3, Tabasco 2, Quintana Roo 1
SELECT cve_ent, COUNT(*) AS fabricas, SUM(empleados_estimados) AS empleados_estimados
FROM read_csv('data/denue_alimentos_animales_sureste.csv')
WHERE cve_ent IN (4, 7, 23, 27, 31) GROUP BY 1 ORDER BY 2 DESC;

-- Cifra 12. Grupo Porcícola Mexicano (Kekén) tiene 4 plantas de alimento registradas en Yucatán
SELECT municipio, personal, empresa FROM read_csv('data/denue_alimentos_animales_sureste.csv')
WHERE empresa LIKE '%PORCICOLA MEXICANO%';

-- Cifra 13. Ningún municipio del DDR Valladolid tiene fábricas de alimento registradas
--           (el DDR Mérida tiene 19, y la app cuenta 18 porque una es PROVI, la planta de la empresa)
WITH mun_ddr AS (SELECT DISTINCT Cveestado AS cve_ent, Cvempio AS cve_mun, Nomddr AS ddr FROM siap)
SELECT m.ddr, COUNT(f.municipio) AS fabricas
FROM mun_ddr m LEFT JOIN read_csv('data/denue_alimentos_animales_sureste.csv') f
  ON f.cve_ent = m.cve_ent AND f.cve_mun = m.cve_mun
WHERE m.cve_ent = 31 GROUP BY 1 ORDER BY 2 DESC;

-- Cifra 15. PROVI: el registro del DENUE de la planta de la empresa (no se cuenta como competencia)
SELECT municipio, personal, empresa, lat, lon FROM read_csv('data/denue_alimentos_animales_sureste.csv')
WHERE empresa LIKE '%AVEPECUARIOS%';

-- Cifra 14. Flete: costo por t-km = 20.1 MXN/km (CANACAR 2025) × 2 (regreso vacío) / 30 t ≈ 1.34 → se usa 1.35
SELECT ROUND(20.1 * 2 / 30, 2) AS mxn_por_t_km;

-- ============ EXCLUSIÓN DE GRANJAS DE KEKÉN (REPDA) ============

-- Cifra 16. Producción porcina 2025 de los municipios de Yucatán con títulos de agua de Grupo Porcícola Mexicano:
--           83,423 t de cerdo en pie, 27% de Yucatán (11 municipios con producción en el SIAP)
WITH kek AS (SELECT DISTINCT strip_accents(lower(municipio)) AS k FROM read_csv('data/repda_grupo_porcicola_mexicano_yucatan.csv'))
SELECT COUNT(DISTINCT Nommunicipio) AS municipios, ROUND(SUM(Volumen)) AS ton_en_pie,
       ROUND(100 * SUM(Volumen) / (SELECT SUM(Volumen) FROM cerdo_pie WHERE Cveestado = 31), 1) AS pct_yucatan
FROM cerdo_pie WHERE Cveestado = 31 AND strip_accents(lower(Nommunicipio)) IN (SELECT k FROM kek);

-- Cifra 17. Mercado abierto del DDR Mérida sin los municipios de Kekén: ≈ 458,149 t de alimento al año (× 2.8)
WITH kek AS (SELECT DISTINCT strip_accents(lower(municipio)) AS k FROM read_csv('data/repda_grupo_porcicola_mexicano_yucatan.csv'))
SELECT Nomddr, ROUND(SUM(Volumen)) AS ton_en_pie_abierta, ROUND(SUM(Volumen) * 2.8) AS alimento_t
FROM cerdo_pie WHERE Cveestado = 31 AND strip_accents(lower(Nommunicipio)) NOT IN (SELECT k FROM kek)
GROUP BY 1 ORDER BY 2 DESC;
