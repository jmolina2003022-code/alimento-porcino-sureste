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
