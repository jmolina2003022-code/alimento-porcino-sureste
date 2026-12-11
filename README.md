# Alimento balanceado porcino en el Sureste: ¿dónde concentrar la venta?

Proyecto final de Big Data, Universidad Marista de Mérida.
Equipo: Juan José Molina, Jenaro Medina y Raúl Sandoval.

## La pregunta
¿A qué Distrito de Desarrollo Rural (DDR) del Sureste (Yucatán, Campeche, Quintana Roo, Tabasco y Chiapas) debe
dirigir su siguiente esfuerzo de ventas una empresa de alimentos balanceados para cerdos con planta en
Emiliano Zapata Oriente, Mérida (PROVI)?
**Criterio:** maximizar las ventas rentables con un puntaje que combina cuatro variables: tamaño del mercado,
crecimiento, competencia y cercanía a la planta (flete). Los pesos se ajustan en la app.

## Recomendación
Concentrar la fuerza de ventas en el **DDR Mérida (Yucatán)** y abrir el **DDR Ticul** como segunda ruta. Antes se
excluye el mercado imposible de alcanzar: la producción de los 11 municipios donde Grupo Porcícola Mexicano (Kekén)
tiene granjas según el REPDA de CONAGUA (83,423 t de cerdo en pie, 27% de Yucatán), porque solo compran alimento de
su propia fábrica. Con eso, el DDR Mérida es el mercado abierto más grande del Sureste (≈ 458 mil t de alimento al
año), con el flete más barato (≈ $71/t), aunque también el más competido (14 fábricas sin contar a PROVI ni a Kekén).
Queda 1.º en 3 de los 4 escenarios probados y 2.º en el otro.

## Archivos
| Archivo | Qué es |
|---|---|
| `app.py` | La app de Streamlit |
| `requirements.txt` | Librerías que instala Streamlit Cloud |
| `data/siap_cierre_pecuario_2025.csv` | Archivo **original** del SIAP, sin cambios (3.4 MB, Latin-1) |
| `data/municipios_sureste.geojson` | Límites municipales simplificados (INEGI/CONABIO 2023) |
| `data/centroides_municipios.csv` | Un punto por municipio, para el mapa |
| `data/siap_porcino_ddr_2020_2024.csv` | Producción porcina 2020–2024 por DDR (suma de los cierres municipales del SIAP) |
| `data/denue_alimentos_animales_sureste.csv` | Fábricas de alimento para animales del DENUE (SCIAN 311110), sin datos personales |
| `data/siap_porcino_mun_yucatan_2020_2024.csv` | Producción porcina 2020–2024 por municipio de Yucatán (SIAP) |
| `data/repda_grupo_porcicola_mexicano_yucatan.csv` | Títulos de agua de Grupo Porcícola Mexicano por municipio (REPDA, CONAGUA) |
| `.streamlit/config.toml` | Tema claro de la app |
| `consultas_verificacion.sql` | Las consultas que comprueban cada cifra |
| `GUIA_PRESENTACION.md` | Guion de 7 minutos y preguntas probables |

## Fuentes
- SIAP (Secretaría de Agricultura). *Cierre de la producción pecuaria 2025*, nivel municipal, datos abiertos,
  cifras definitivas: https://nube.agricultura.gob.mx/datosAbiertos/Pecuario.php
- Límites municipales: INEGI/CONABIO 2023, versión GeoJSON de https://github.com/PhantomInsights/mexico-geojson (MIT).
- Cierres pecuarios 2020–2024 del mismo portal del SIAP (crecimiento).
- DENUE del INEGI, descarga masiva del sector 31-33 (10 de diciembre de 2026), clase 311110 (competencia).
- REPDA de CONAGUA (corte 16 de noviembre de 2026): títulos de Grupo Porcícola Mexicano ubicados por municipio.
- Flete: 20.1 MXN por km de tractocamión (CANACAR, 2025), 30 t por viaje y regreso vacío ≈ 1.35 MXN por t-km.
- Conversión alimenticia de granja completa de 2.76 a 2.89 en granjas mexicanas: BM Editores,
  *Administración eficiente y rentable de una empresa porcina*.

## Publicar en Streamlit Community Cloud
1. En GitHub, creen un repositorio **público** nuevo (por ejemplo `alimento-porcino-sureste`).
2. Suban **todo el contenido** de esta carpeta, con la carpeta `data/` incluida (botón *Add file → Upload files*,
   arrastren los archivos y la carpeta, y luego *Commit changes*).
3. Entren a https://share.streamlit.io con su cuenta de GitHub y elijan *Create app → Deploy a public app from GitHub*.
4. Repository: el que crearon · Branch: `main` · Main file path: `app.py`. Opcional: en *App URL* pongan un nombre
   corto, como `alimento-porcino-sureste`.
5. Clic en *Deploy*. La primera vez tarda 2 o 3 minutos. Copien el link para Canvas.

## Correrla en su computadora
```
pip install -r requirements.txt
streamlit run app.py
```

## Entrega del hito 1 (texto sugerido)
- **Integrantes:** Juan José Molina, Jenaro Medina, Raúl Sandoval.
- **Pregunta:** ¿A qué DDR del Sureste debe dirigir su siguiente esfuerzo de ventas una empresa de alimento balanceado porcino con planta en Mérida?
- **Criterio:** maximizar ventas rentables (puntaje de mercado, crecimiento, competencia y flete).
- **Base:** SIAP, Cierre de la producción pecuaria 2025, nivel municipal (datos abiertos):
  https://nube.agricultura.gob.mx/datosAbiertos/Pecuario.php
