# Alimento balanceado porcino en el Sureste: ¿dónde concentrar la venta?

Proyecto final de Big Data, Universidad Marista de Mérida.
Equipo: Juan José Molina, Jenaro Medina y Raúl Sandoval.

## La pregunta
¿En qué zonas del Sureste (Yucatán, Campeche, Quintana Roo, Tabasco y Chiapas) debe concentrar su fuerza de
ventas una empresa de alimentos balanceados para cerdos?
**Criterio:** maximizar las ventas potenciales, es decir, las toneladas de alimento que consume la producción
porcina de cada zona y que no está cautiva de integradoras que fabrican su propio alimento.

## Recomendación
Concentrar la fuerza de ventas en el **DDR Mérida (Yucatán)**, que produce el 45% del cerdo del Sureste
(≈ 557,867 t de alimento al año), y abrir como segundo frente el centro de **Chiapas** (DDR Tuxtla Gutiérrez y
DDR Villa Flores). La recomendación se sostiene mientras menos del 72% de la producción del DDR Mérida sea cautiva.

## Archivos
| Archivo | Qué es |
|---|---|
| `app.py` | La app de Streamlit |
| `requirements.txt` | Librerías que instala Streamlit Cloud |
| `data/siap_cierre_pecuario_2025.csv` | Archivo **original** del SIAP, sin cambios (3.4 MB, Latin-1) |
| `data/municipios_sureste.geojson` | Límites municipales simplificados (INEGI/CONABIO 2023) |
| `data/centroides_municipios.csv` | Un punto por municipio, para el mapa |
| `consultas_verificacion.sql` | Las consultas que comprueban cada cifra |
| `GUIA_PRESENTACION.md` | Guion de 7 minutos y preguntas probables |

## Fuentes
- SIAP (Secretaría de Agricultura). *Cierre de la producción pecuaria 2025*, nivel municipal, datos abiertos,
  cifras definitivas: https://nube.agricultura.gob.mx/datosAbiertos/Pecuario.php
- Límites municipales: INEGI/CONABIO 2023, versión GeoJSON de https://github.com/PhantomInsights/mexico-geojson (MIT).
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
- **Pregunta:** ¿En qué zonas del Sureste debe concentrar su fuerza de ventas una empresa de alimento balanceado porcino?
- **Criterio:** maximizar ventas potenciales (toneladas de alimento demandadas por la producción porcina no cautiva).
- **Base:** SIAP, Cierre de la producción pecuaria 2025, nivel municipal (datos abiertos):
  https://nube.agricultura.gob.mx/datosAbiertos/Pecuario.php
