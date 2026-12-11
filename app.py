"""
¿Dónde concentrar la venta de alimento balanceado para cerdos en el Sureste?
Proyecto final · Big Data · Universidad Marista de Mérida
Equipo: Juan José Molina, Jenaro Medina, Raúl Sandoval
"""
import json
import unicodedata
from pathlib import Path

import duckdb
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

DATA = Path(__file__).parent / "data"
CSV_SIAP = DATA / "siap_cierre_pecuario_2025.csv"
EQUIPO = ["Juan José Molina", "Jenaro Medina", "Raúl Sandoval"]
SURESTE = ["Yucatán", "Campeche", "Quintana Roo", "Tabasco", "Chiapas"]
OPCIONALES = ["Veracruz", "Oaxaca"]
CA_DEFAULT = 2.8  # conversión alimenticia de granja completa (kg alimento / kg de cerdo en pie vendido)

st.set_page_config(page_title="Alimento porcino · Sureste", page_icon="🐖", layout="wide")


# ---------------------------------------------------------------- datos
def _sin_acentos(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", str(s).lower()) if unicodedata.category(c) != "Mn")


# Consulta base: se ejecuta sobre el archivo ORIGINAL del SIAP, sin modificarlo.
# Ojo: 3 municipios del Sureste (Calakmul, Escárcega y Ocosingo) aparecen en dos DDR,
# por eso el cruce también usa la clave del DDR y el mapa suma por municipio.
SQL_BASE = f"""
SELECT
    p.Nomestado     AS estado,
    p.Cveestado     AS cve_ent,
    p.Nomddr        AS ddr,
    p.Cvempio       AS cve_mun,
    p.Nommunicipio  AS municipio,
    p.Volumen       AS ton_en_pie,
    p.Precio        AS precio_pie_kg,
    p.Valor         AS valor_miles_pesos,
    p.Peso          AS peso_prom_kg,
    c.Volumen       AS ton_en_canal,
    c.Asacrificado  AS cerdos_sacrificados
FROM read_csv('{CSV_SIAP.as_posix()}', encoding = 'latin-1') p
LEFT JOIN read_csv('{CSV_SIAP.as_posix()}', encoding = 'latin-1') c
       ON c.Cveestado = p.Cveestado AND c.Cvempio = p.Cvempio AND c.Cveddr = p.Cveddr
      AND c.Nomespecie = 'Porcino' AND c.Nomproducto = 'Carne'
WHERE p.Nomespecie = 'Porcino' AND p.Nomproducto = 'Ganado en Pie'
"""


@st.cache_data
def cargar():
    df = duckdb.sql(SQL_BASE).df()
    df = df[df.estado.isin(SURESTE + OPCIONALES)].copy()
    cen = pd.read_csv(DATA / "centroides_municipios.csv")
    df = df.merge(cen, on=["cve_ent", "cve_mun"], how="left")
    # Dos claves de Veracruz están cruzadas entre SIAP e INEGI: se corrigen por nombre.
    mal = df.municipio.map(_sin_acentos).str[:6] != df.municipio_inegi.map(_sin_acentos).str[:6]
    mal &= df.cve_ent == 30
    for i in df[mal].index:
        fila = cen[(cen.cve_ent == 30) & (cen.municipio_inegi.map(_sin_acentos) == _sin_acentos(df.at[i, "municipio"]))]
        if len(fila):
            df.loc[i, ["cve_mun_inegi", "lat", "lon"]] = [fila.cve_mun.iloc[0], fila.lat.iloc[0], fila.lon.iloc[0]]
    df["cve_mun_inegi"] = df.get("cve_mun_inegi", pd.Series(index=df.index, dtype=float)).fillna(df.cve_mun).astype(int)
    df["geo_id"] = df.cve_ent.astype(str) + "-" + df.cve_mun_inegi.astype(str)
    geo = json.load(open(DATA / "municipios_sureste.geojson", encoding="utf-8"))
    return df, geo


def mercado(df, ca, cautivo, excluir):
    """Toneladas de alimento al año que consumiría la producción de cada municipio y la parte disponible."""
    d = df.copy()
    d["alimento_total_t"] = d.ton_en_pie * ca
    d["pct_cautivo"] = d.estado.map(cautivo).fillna(0) / 100
    d.loc[d.municipio.isin(excluir), "pct_cautivo"] = 1.0
    d["alimento_disponible_t"] = d.alimento_total_t * (1 - d.pct_cautivo)
    return d


def por_ddr(d):
    g = (d.groupby(["estado", "ddr"], as_index=False)
           .agg(municipios=("municipio", "count"), ton_en_pie=("ton_en_pie", "sum"),
                cerdos=("cerdos_sacrificados", "sum"), alimento_total_t=("alimento_total_t", "sum"),
                alimento_disponible_t=("alimento_disponible_t", "sum")))
    g["zona"] = "DDR " + g.ddr + " (" + g.estado + ")"
    return g.sort_values("alimento_disponible_t", ascending=False).reset_index(drop=True)


CORTES = [0, 1_000, 5_000, 10_000, 25_000, 50_000, float("inf")]
ETIQUETAS = ["< 1 mil", "1 a 5 mil", "5 a 10 mil", "10 a 25 mil", "25 a 50 mil", "> 50 mil"]
COLORES = ["#fff3c4", "#fdd27a", "#f9a03f", "#e8642c", "#c3301f", "#7f0d1e"]


def _anillos(geom):
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    for poly in polys:
        yield poly[0]  # contorno exterior


def mapa(dm, geo, entidades):
    """Mapa de municipios dibujado con polígonos propios: no depende de servidores de mapas externos."""
    valor = dict(zip(dm.geo_id, dm.alimento_disponible_t))
    grupos = {i: ([], []) for i in range(-1, len(ETIQUETAS))}
    for f in geo["features"]:
        if f["properties"]["cve_ent"] not in entidades:
            continue
        v = valor.get(f["id"])
        k = -1 if v is None or v <= 0 else next(i for i in range(len(ETIQUETAS)) if v < CORTES[i + 1])
        xs, ys = grupos[k]
        for anillo in _anillos(f["geometry"]):
            xs += [c[0] for c in anillo] + [None]
            ys += [c[1] for c in anillo] + [None]
    fig = go.Figure()
    for k, (xs, ys) in grupos.items():
        if not xs:
            continue
        fig.add_trace(go.Scatter(
            x=xs, y=ys, fill="toself", mode="lines", line=dict(color="white", width=0.4),
            fillcolor="#e3e3e3" if k < 0 else COLORES[k], hoverinfo="skip",
            name="Sin producción registrada" if k < 0 else ETIQUETAS[k] + " t"))
    fig.add_trace(go.Scatter(
        x=dm.lon, y=dm.lat, mode="markers", marker=dict(size=6, opacity=0), showlegend=False,
        customdata=dm[["municipio", "estado", "ddr", "ton_en_pie", "alimento_disponible_t"]],
        hovertemplate="<b>%{customdata[0]}</b> (%{customdata[1]})<br>DDR %{customdata[2]}"
                      "<br>Cerdo en pie: %{customdata[3]:,.0f} t<br>Alimento: %{customdata[4]:,.0f} t/año<extra></extra>"))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False, scaleanchor="x", scaleratio=1.05)
    fig.update_layout(height=620, margin=dict(l=0, r=0, t=0, b=0), plot_bgcolor="white",
                      legend=dict(title="Alimento disponible (t/año)", yanchor="top", y=0.98, x=0.01,
                                  bgcolor="rgba(255,255,255,0.85)"))
    return fig


def fmt(x, dec=0):
    return f"{x:,.{dec}f}"


df, geo = cargar()

# ---------------------------------------------------------------- recomendación con supuestos base
base = mercado(df[df.estado.isin(SURESTE)], CA_DEFAULT, {}, [])
ddr_base = por_ddr(base)
z1, z2 = ddr_base.iloc[0], ddr_base.iloc[1]
total_base = base.ton_en_pie.sum()
share_z1 = z1.ton_en_pie / total_base
quiebre = 1 - z2.ton_en_pie / z1.ton_en_pie  # % cautivo en la zona 1 que la haría perder el primer lugar
segundo_frente = ddr_base[(ddr_base.estado == z2.estado)].head(2)

# ---------------------------------------------------------------- encabezado
st.title("¿En qué zonas del Sureste conviene concentrar la venta de alimento balanceado para cerdos?")
st.markdown(
    "**Decisión:** a qué zonas asigna primero la empresa su fuerza de ventas y su logística de alimento "
    "balanceado porcino. **Para quién:** la dirección comercial de una empresa de alimentos balanceados. "
    "**Criterio:** maximizar las ventas potenciales, medidas como toneladas de alimento que consume la "
    "producción porcina de cada zona y que no está cautiva de integradoras con planta propia."
)

st.success(
    f"**Recomendación:** concentrar la fuerza de ventas en el **{z1.zona}**, que produce el "
    f"**{share_z1:.0%}** del cerdo del Sureste (≈ {fmt(z1.alimento_total_t)} t de alimento al año), y abrir como "
    f"segundo frente el centro de **{z2.estado}** ({' y '.join('DDR ' + segundo_frente.ddr)}). "
    f"La recomendación se sostiene mientras menos del **{quiebre:.0%}** de la producción del {z1.zona} esté "
    f"cautiva de integradoras que fabrican su propio alimento."
)

# ---------------------------------------------------------------- controles
with st.sidebar:
    st.header("Supuestos del escenario")
    estados = st.multiselect("Estados a comparar", SURESTE + OPCIONALES, default=SURESTE,
                             help="El Sureste se define como los 5 estados preseleccionados. "
                                  "Veracruz y Oaxaca se pueden agregar si la empresa también los atiende.")
    ca = st.slider("Conversión alimenticia de granja completa (kg de alimento por kg de cerdo vendido)",
                   2.4, 3.4, CA_DEFAULT, 0.1,
                   help="Incluye el alimento de cerdas, sementales y lechones. Granjas mexicanas reportan "
                        "entre 2.76 y 2.89 (BM Editores).")
    st.subheader("Mercado cautivo")
    st.caption("Parte de la producción que pertenece a integradoras con planta de alimento propia "
               "o a sus aparceros. No hay dato público: es el supuesto que más mueve la decisión.")
    cautivo = {e: st.slider(f"% cautivo en {e}", 0, 100, 0, 5, key=f"cau_{e}") for e in estados}
    excluir = st.multiselect("Excluir municipios (p. ej., donde ya sabemos que hay un complejo integrado)",
                             sorted(df[df.estado.isin(estados)].municipio.unique()))
    st.subheader("Meta comercial")
    meta = st.slider("Participación de mercado meta (%)", 1, 50, 10)
    precio = st.number_input("Precio de lista por tonelada de alimento (MXN, opcional)", 0, 50000, 0, 500,
                             help="Si lo capturan, la app convierte toneladas a pesos.")
    nivel = st.radio("Nivel de análisis", ["Distrito de Desarrollo Rural (zona de venta)", "Municipio"])

if not estados:
    st.warning("Elige al menos un estado.")
    st.stop()

d = mercado(df[df.estado.isin(estados)], ca, cautivo, excluir)
g = por_ddr(d)
top = g.iloc[0]
if d.alimento_disponible_t.sum() <= 0:
    st.warning("Con estos supuestos no queda mercado disponible: todo se marcó como cautivo.")

# ---------------------------------------------------------------- números clave
c1, c2, c3, c4 = st.columns(4)
c1.metric("Mercado de alimento (t/año)", fmt(d.alimento_disponible_t.sum()),
          help="Toneladas de cerdo en pie × conversión alimenticia × (1 − % cautivo), estados seleccionados")
c2.metric("Zona #1 (DDR)", top.ddr, f"{top.estado} · {fmt(top.alimento_disponible_t)} t/año", delta_color="off")
venta = top.alimento_disponible_t * meta / 100
c3.metric(f"Venta potencial zona #1 (t/año)", fmt(venta),
          f"${fmt(venta * precio / 1e6, 1)} millones/año" if precio else f"con {meta}% de participación",
          delta_color="off")
c4.metric("Cerdos sacrificados 2025", fmt(d.cerdos_sacrificados.sum()))

if top.zona != z1.zona:
    st.info(f"Con los supuestos que elegiste, la zona #1 cambia a **{top.zona}**. Esto muestra qué tan "
            "sensible es la recomendación al mercado cautivo.")

# ---------------------------------------------------------------- pestañas
t1, t2, t3, t4, t5 = st.tabs(["🗺️ Mapa", "📊 Ranking", "⚖️ Sensibilidad", "🔎 Verificación", "📚 Fuentes y límites"])

with t1:
    st.caption("Toneladas de alimento al año que consumiría la producción porcina disponible de cada municipio.")
    dm = (d.groupby(["geo_id", "estado", "municipio"], as_index=False)
            .agg(ddr=("ddr", lambda x: ", ".join(sorted(set(x)))), ton_en_pie=("ton_en_pie", "sum"),
                 cerdos_sacrificados=("cerdos_sacrificados", "sum"),
                 alimento_disponible_t=("alimento_disponible_t", "sum"), lat=("lat", "first"), lon=("lon", "first")))
    fig = mapa(dm, geo, set(d.cve_ent))
    st.plotly_chart(fig, width="stretch")

with t2:
    if nivel.startswith("Distrito"):
        tabla = g.head(15)
        y, etiqueta = "zona", "Zona de venta (DDR)"
    else:
        tabla = (d.groupby(["estado", "municipio"], as_index=False)
                   [["ton_en_pie", "cerdos_sacrificados", "alimento_total_t", "alimento_disponible_t"]].sum()
                   .sort_values("alimento_disponible_t", ascending=False).head(15))
        tabla["zona"] = tabla.municipio + " (" + tabla.estado + ")"
        y, etiqueta = "zona", "Municipio"
    fig = px.bar(tabla, x="alimento_disponible_t", y=y, orientation="h", color="estado",
                 labels={"alimento_disponible_t": "Alimento disponible (t/año)", y: etiqueta, "estado": "Estado"})
    fig.update_layout(yaxis={"categoryorder": "total ascending"}, height=550, margin=dict(l=0, r=0, t=10, b=0))
    st.plotly_chart(fig, width="stretch")
    pm = d.groupby(["estado", "municipio"]).alimento_disponible_t.sum()
    acum = pm.sort_values(ascending=False).cumsum()
    tot = d.alimento_disponible_t.sum()
    if tot > 0:
        n80 = int((acum / tot < 0.8).sum()) + 1
        st.markdown(f"**Concentración:** {n80} de {len(pm)} municipios suman el 80% del mercado disponible; "
                    f"los 10 primeros, el {acum.iloc[min(9, len(acum) - 1)] / tot:.0%}.")
    st.dataframe(tabla.drop(columns=[c for c in ["zona"] if c in tabla and nivel.startswith("Distrito")]),
                 hide_index=True, width="stretch")
    st.download_button("Descargar el ranking completo (CSV)",
                       (g if nivel.startswith("Distrito") else d).to_csv(index=False).encode("utf-8"),
                       "ranking_alimento_porcino.csv", "text/csv")

with t3:
    st.markdown(f"¿Qué pasa si una parte de la producción de **{z1.estado}** está cautiva? La gráfica mueve "
                f"el % cautivo de {z1.estado} de 0 a 100 y deja los demás estados sin cautivo.")
    filas = []
    for pct in range(0, 101, 5):
        s = por_ddr(mercado(df[df.estado.isin(SURESTE)], ca, {z1.estado: pct}, []))
        for _, r in s.iterrows():
            filas.append({"pct": pct, "zona": r.zona, "t": r.alimento_disponible_t})
    sens = pd.DataFrame(filas)
    zonas = ddr_base.head(5).zona.tolist()
    sens = sens[sens.zona.isin(zonas)]
    fig = px.line(sens, x="pct", y="t", color="zona", markers=True,
                  labels={"pct": f"% de la producción de {z1.estado} cautiva", "t": "Alimento disponible (t/año)",
                          "zona": "Zona"})
    fig.add_vline(x=quiebre * 100, line_dash="dash", line_color="gray",
                  annotation_text=f"Punto de quiebre ≈ {quiebre:.0%}")
    fig.update_layout(height=480, margin=dict(l=0, r=0, t=30, b=0))
    st.plotly_chart(fig, width="stretch")
    st.markdown(
        f"Con conversión de {ca}, el {z1.zona} sigue siendo el mayor mercado mientras menos del **{quiebre:.0%}** "
        f"de su producción sea cautiva. Arriba de ese punto, el primer lugar pasa al **{z2.zona}**. "
        "Para decidir con certeza, el dato que falta es qué parte de la producción de Yucatán vende o fabrica "
        "su propio alimento.")

with t4:
    st.markdown("Cada cifra de la app sale de una consulta SQL sobre el archivo **original** del SIAP "
                "(`data/siap_cierre_pecuario_2025.csv`). Las mismas consultas están en "
                "`consultas_verificacion.sql` para correrlas fuera de la app.")
    consultas = {
        "1. Producción de cerdo en pie por estado del Sureste (t, 2025)": f"""
SELECT Nomestado AS estado, ROUND(SUM(Volumen)) AS ton_en_pie
FROM read_csv('{CSV_SIAP.as_posix()}', encoding='latin-1')
WHERE Nomespecie = 'Porcino' AND Nomproducto = 'Ganado en Pie'
  AND Nomestado IN ('Yucatán','Campeche','Quintana Roo','Tabasco','Chiapas')
GROUP BY 1 ORDER BY 2 DESC""",
        "2. Peso de cada DDR en la producción del Sureste": f"""
WITH s AS (
  SELECT Nomestado, Nomddr, SUM(Volumen) AS t
  FROM read_csv('{CSV_SIAP.as_posix()}', encoding='latin-1')
  WHERE Nomespecie = 'Porcino' AND Nomproducto = 'Ganado en Pie'
    AND Nomestado IN ('Yucatán','Campeche','Quintana Roo','Tabasco','Chiapas')
  GROUP BY 1, 2)
SELECT Nomestado AS estado, Nomddr AS ddr, ROUND(t) AS ton_en_pie,
       ROUND(100 * t / SUM(t) OVER (), 1) AS pct_sureste,
       ROUND(t * {CA_DEFAULT}) AS alimento_t_ca_{str(CA_DEFAULT).replace('.', '_')}
FROM s ORDER BY t DESC LIMIT 10""",
        "3. Cerdos sacrificados por estado (cabezas, 2025)": f"""
SELECT Nomestado AS estado, SUM(Asacrificado) AS cerdos
FROM read_csv('{CSV_SIAP.as_posix()}', encoding='latin-1')
WHERE Nomespecie = 'Porcino' AND Nomproducto = 'Carne'
  AND Nomestado IN ('Yucatán','Campeche','Quintana Roo','Tabasco','Chiapas')
GROUP BY 1 ORDER BY 2 DESC""",
        "4. Los 10 municipios con más producción": f"""
SELECT Nomestado AS estado, Nomddr AS ddr, Nommunicipio AS municipio, ROUND(Volumen) AS ton_en_pie
FROM read_csv('{CSV_SIAP.as_posix()}', encoding='latin-1')
WHERE Nomespecie = 'Porcino' AND Nomproducto = 'Ganado en Pie'
  AND Nomestado IN ('Yucatán','Campeche','Quintana Roo','Tabasco','Chiapas')
ORDER BY Volumen DESC LIMIT 10""",
    }
    for titulo, sql in consultas.items():
        with st.expander(titulo):
            st.code(sql.replace(CSV_SIAP.as_posix(), "data/siap_cierre_pecuario_2025.csv").strip(), language="sql")
            st.dataframe(duckdb.sql(sql).df(), hide_index=True, width="stretch")

with t5:
    st.markdown(f"""
**Datos**
- **Producción pecuaria municipal, cierre 2025.** Dirección General del Servicio de Información Agroalimentaria
  y Pesquera (SIAP), Secretaría de Agricultura y Desarrollo Rural. Datos abiertos, cifras definitivas.
  Descarga: [nube.agricultura.gob.mx/datosAbiertos/Pecuario.php](https://nube.agricultura.gob.mx/datosAbiertos/Pecuario.php).
  Se usan las filas *Porcino · Ganado en Pie* (toneladas, precio, valor) y *Porcino · Carne* (cerdos sacrificados).
- **Límites municipales.** Marco geoestadístico INEGI/CONABIO 2023, en la versión GeoJSON de
  [PhantomInsights/mexico-geojson](https://github.com/PhantomInsights/mexico-geojson) (licencia MIT), simplificada para la app.
- **Conversión alimenticia.** Supuesto de {CA_DEFAULT} kg de alimento por kg de cerdo vendido, dentro del rango de
  2.76 a 2.89 que reportan granjas mexicanas (BM Editores, *Administración eficiente y rentable de una empresa porcina*).
- **Sin datos personales:** las cifras son agregados por municipio publicados por el gobierno.

**Cómo se calcula el mercado**

`alimento (t/año) = toneladas de cerdo en pie × conversión alimenticia × (1 − % cautivo)`

**Límites que pueden cambiar la recomendación**
1. **Mercado cautivo (el más importante).** En Yucatán, gran parte de la producción es de integradoras que fabrican
   su propio alimento o lo venden a sus aparceros. El SIAP no separa esa producción. Si más del {quiebre:.0%} de la
   producción del {z1.zona} es cautiva, la zona #1 pasa a ser el {z2.zona} (pestaña *Sensibilidad*).
2. **Toneladas no son clientes.** El SIAP no dice cuántas granjas hay ni de qué tamaño. Un municipio con una sola
   granja grande pesa igual que uno con cien granjas chicas, y la estrategia de venta es muy distinta.
3. **Lugar de registro.** La producción se asigna al municipio donde se reporta, que puede no ser donde están los
   cerdos ni donde se entrega el alimento.
4. **Conversión alimenticia única.** Granjas de traspatio y tecnificadas consumen distinto; aquí se usa un solo valor.
5. **Año 2025.** Es el último cierre definitivo; no incluye granjas nuevas o cerradas en 2026.

**Dato que pediríamos para decidir mejor:** el número de unidades de producción porcina por municipio y su tamaño
(Censo Agropecuario 2022 del INEGI) y la parte de la producción de cada zona que está integrada o en aparcería.
""")

st.divider()
st.caption(f"Equipo: {' · '.join(EQUIPO)} · Big Data, Universidad Marista de Mérida · "
           "Datos: SIAP, cierre pecuario 2025 (cifras definitivas) · Límites: INEGI/CONABIO 2023.")
