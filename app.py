"""
¿A qué zona del Sureste conviene dirigir la venta de alimento balanceado para cerdos?
Proyecto final · Big Data · Universidad Marista de Mérida
Equipo: Juan José Molina, Jenaro Medina, Raúl Sandoval
"""
import json
import unicodedata
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

DATA = Path(__file__).parent / "data"
CSV_SIAP = DATA / "siap_cierre_pecuario_2025.csv"
CSV_HIST = DATA / "siap_porcino_ddr_2020_2024.csv"
CSV_DENUE = DATA / "denue_alimentos_animales_sureste.csv"
CSV_HIST_MUN = DATA / "siap_porcino_mun_yucatan_2020_2024.csv"
CSV_REPDA = DATA / "repda_grupo_porcicola_mexicano_yucatan.csv"
EQUIPO = ["Juan José Molina", "Jenaro Medina", "Raúl Sandoval"]
SURESTE = ["Yucatán", "Campeche", "Quintana Roo", "Tabasco", "Chiapas"]
OPCIONALES = ["Veracruz", "Oaxaca"]
CA_DEFAULT = 2.8          # kg de alimento por kg de cerdo en pie vendido (granja completa)
PLANTA = dict(nombre="PROVI, Emiliano Zapata Oriente, Mérida", lat=20.98229, lon=-89.57222)  # coordenadas del DENUE
FACTOR_CARRETERA = 1.3    # km por carretera ≈ km en línea recta × 1.3
FLETE_DEFAULT = 1.35      # MXN por tonelada-km (ver Fuentes)
MIN_MERCADO = 10_000      # t de alimento al año para considerar una zona
PESOS_DEFAULT = dict(mercado=40, crecimiento=20, competencia=20, cercania=20)
BASES = {"2025 (último cierre)": "2025", "2023 (serie estable)": "2023"}

st.set_page_config(page_title="Alimento porcino · Sureste", page_icon="🐖", layout="wide")


# ---------------------------------------------------------------- utilidades
def _sin_acentos(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", str(s).lower()) if unicodedata.category(c) != "Mn")


def km_linea_recta(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, [lat1, lon1, lat2, lon2])
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 6371 * 2 * np.arcsin(np.sqrt(a))


def fmt(x, dec=0):
    return f"{x:,.{dec}f}"


# ---------------------------------------------------------------- datos
# Consulta base sobre el archivo ORIGINAL del SIAP 2025. Calakmul, Escárcega y Ocosingo aparecen
# en dos DDR, por eso el cruce usa también la clave del DDR y el mapa suma por municipio.
SQL_BASE = f"""
SELECT
    p.Nomestado     AS estado,
    p.Cveestado     AS cve_ent,
    p.Cveddr        AS cve_ddr,
    p.Nomddr        AS ddr,
    p.Cvempio       AS cve_mun,
    p.Nommunicipio  AS municipio,
    p.Volumen       AS ton_en_pie,
    p.Precio        AS precio_pie_kg,
    p.Valor         AS valor_miles_pesos,
    c.Asacrificado  AS cerdos_sacrificados
FROM read_csv('{CSV_SIAP.as_posix()}', encoding = 'latin-1') p
LEFT JOIN read_csv('{CSV_SIAP.as_posix()}', encoding = 'latin-1') c
       ON c.Cveestado = p.Cveestado AND c.Cvempio = p.Cvempio AND c.Cveddr = p.Cveddr
      AND c.Nomespecie = 'Porcino' AND c.Nomproducto = 'Carne'
WHERE p.Nomespecie = 'Porcino' AND p.Nomproducto = 'Ganado en Pie'
"""

# A qué DDR pertenece cada municipio (según el SIAP, con cualquier especie), para ubicar las fábricas del DENUE.
SQL_MUN_DDR = f"""
SELECT Cveestado AS cve_ent, Cvempio AS cve_mun, MIN(Cveddr) AS cve_ddr
FROM read_csv('{CSV_SIAP.as_posix()}', encoding = 'latin-1') GROUP BY 1, 2
"""


@st.cache_data
def cargar():
    df = duckdb.sql(SQL_BASE).df()
    df = df[df.estado.isin(SURESTE + OPCIONALES)].copy()
    cen = pd.read_csv(DATA / "centroides_municipios.csv")
    df = df.merge(cen, on=["cve_ent", "cve_mun"], how="left")
    # Dos claves de Veracruz están cruzadas entre SIAP e INEGI: se corrigen por nombre.
    mal = (df.municipio.map(_sin_acentos).str[:6] != df.municipio_inegi.map(_sin_acentos).str[:6]) & (df.cve_ent == 30)
    df["cve_mun_inegi"] = df.cve_mun
    for i in df[mal].index:
        fila = cen[(cen.cve_ent == 30) & (cen.municipio_inegi.map(_sin_acentos) == _sin_acentos(df.at[i, "municipio"]))]
        if len(fila):
            df.loc[i, ["cve_mun_inegi", "lat", "lon"]] = [fila.cve_mun.iloc[0], fila.lat.iloc[0], fila.lon.iloc[0]]
    df["geo_id"] = df.cve_ent.astype(str) + "-" + df.cve_mun_inegi.astype(int).astype(str)
    geo = json.load(open(DATA / "municipios_sureste.geojson", encoding="utf-8"))
    hist = pd.read_csv(CSV_HIST)
    denue = pd.read_csv(CSV_DENUE).merge(duckdb.sql(SQL_MUN_DDR).df(), on=["cve_ent", "cve_mun"], how="left")
    hist_mun = pd.read_csv(CSV_HIST_MUN)
    repda = pd.read_csv(CSV_REPDA)
    # Municipios de Yucatán con títulos de agua pecuarios o de diferentes usos de Grupo Porcícola Mexicano (REPDA),
    # con el nombre que usa el SIAP. Algunos (p. ej. Kopomá, Opichén) no tienen producción porcina en el SIAP.
    yuc = df[df.cve_ent == 31][["municipio"]].drop_duplicates()
    yuc["k"] = yuc.municipio.map(_sin_acentos)
    keken = sorted(yuc[yuc.k.isin(set(repda.municipio.map(_sin_acentos)))].municipio)
    return df, geo, hist, denue, hist_mun, repda, keken


def mercado(df, ca, cautivo, excluir):
    """Toneladas de alimento al año que consumiría la producción de cada municipio y la parte disponible."""
    d = df.copy()
    d["alimento_total_t"] = d.ton_en_pie * ca
    d["pct_cautivo"] = d.estado.map(cautivo).fillna(0) / 100
    d["excluido"] = d.municipio.isin(excluir)
    d.loc[d.excluido, "pct_cautivo"] = 1.0
    d["alimento_disponible_t"] = d.alimento_total_t * (1 - d.pct_cautivo)
    return d


def zonas(d, hist, denue, *, ca, cautivo, base, flete, pesos, planta, excluir_propia, minimo=MIN_MERCADO):
    """Una fila por DDR con las 4 variables, su puntaje de 0 a 100 y el puntaje total ponderado."""
    d = d.copy()
    d["km"] = km_linea_recta(planta["lat"], planta["lon"], d.lat, d.lon) * FACTOR_CARRETERA
    g = (d.groupby(["estado", "cve_ent", "cve_ddr", "ddr"])
           .apply(lambda x: pd.Series({
               "municipios": x.cve_mun.nunique(),
               "ton_en_pie_2025": x.ton_en_pie.sum(),
               "cerdos": x.cerdos_sacrificados.sum(),
               "mercado_2025_t": x.alimento_disponible_t.sum(),
               "km": np.average(x.km, weights=x.ton_en_pie) if x.ton_en_pie.sum() > 0 else x.km.mean(),
           }), include_groups=False)
           .reset_index())
    # Serie 2020–2023 sin los municipios excluidos (solo hay serie municipal para Yucatán).
    h = hist[["cve_ent", "cve_ddr", "t2020", "t2023"]].copy()
    ex = d[d.excluido & (d.cve_ent == 31)][["cve_ddr", "cve_mun"]].drop_duplicates()
    if len(ex):
        quita = (hist_mun.merge(ex, on=["cve_ddr", "cve_mun"]).groupby("cve_ddr")[["t2020", "t2023"]].sum()
                 .reset_index().assign(cve_ent=31))
        h = h.merge(quita, on=["cve_ent", "cve_ddr"], how="left", suffixes=("", "_ex")).fillna({"t2020_ex": 0, "t2023_ex": 0})
        h["t2020"] -= h.t2020_ex
        h["t2023"] -= h.t2023_ex
    g = g.merge(h[["cve_ent", "cve_ddr", "t2020", "t2023"]], on=["cve_ent", "cve_ddr"], how="left")
    g["mercado_2023_t"] = g.t2023 * ca * (1 - g.estado.map(cautivo).fillna(0) / 100)
    g["crecimiento_pct"] = ((g.t2023.clip(lower=0) / g.t2020.where(g.t2020 > 0)) ** (1 / 3) - 1) * 100
    comp = denue.copy()
    comp["dist_planta"] = km_linea_recta(planta["lat"], planta["lon"], comp.lat, comp.lon)
    if excluir_propia:
        comp = comp[comp.dist_planta > 1]
    comp = comp.groupby(["cve_ent", "cve_ddr"]).agg(fabricas=("personal", "size"),
                                                    empleados_competencia=("empleados_estimados", "sum"))
    g = g.merge(comp, on=["cve_ent", "cve_ddr"], how="left").fillna({"fabricas": 0, "empleados_competencia": 0})
    g["mercado_t"] = g[f"mercado_{base}_t"]
    g["flete_mxn_t"] = g.km * flete
    g = g[g.mercado_t >= minimo].copy()
    if g.empty:
        return g
    g["competencia_por_10mil_t"] = g.empleados_competencia / (g.mercado_t / 1e4)

    def escala(v, invertir=False):
        v = v.fillna(v.median())
        r = (v - v.min()) / (v.max() - v.min()) * 100 if v.max() > v.min() else v * 0 + 100
        return 100 - r if invertir else r

    g["p_mercado"] = g.mercado_t / g.mercado_t.max() * 100
    g["p_crecimiento"] = escala(g.crecimiento_pct)
    g["p_competencia"] = escala(g.competencia_por_10mil_t, invertir=True)
    g["p_cercania"] = escala(g.km, invertir=True)
    total = sum(pesos.values()) or 1
    g["puntaje"] = sum(g[f"p_{k}"] * v for k, v in pesos.items()) / total
    g["zona"] = "DDR " + g.ddr + " (" + g.estado + ")"
    g = g.sort_values("puntaje", ascending=False).reset_index(drop=True)
    g["lugar"] = g.index + 1
    return g


# ---------------------------------------------------------------- mapa
CORTES = [0, 1_000, 5_000, 10_000, 25_000, 50_000, float("inf")]
ETIQUETAS = ["< 1 mil", "1 a 5 mil", "5 a 10 mil", "10 a 25 mil", "25 a 50 mil", "> 50 mil"]
COLORES = ["#fff3c4", "#fdd27a", "#f9a03f", "#e8642c", "#c3301f", "#7f0d1e"]


def _anillos(geom):
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    for poly in polys:
        yield poly[0]


def mapa(dm, geo, entidades, fabricas, planta, excluidos=frozenset()):
    """Mapa de municipios dibujado con polígonos propios: no depende de servidores de mapas externos."""
    valor = dict(zip(dm.geo_id, dm.alimento_disponible_t))
    grupos = {i: ([], []) for i in range(-2, len(ETIQUETAS))}
    for f in geo["features"]:
        if f["properties"]["cve_ent"] not in entidades:
            continue
        v = valor.get(f["id"])
        k = (-2 if f["id"] in excluidos else -1 if v is None or v <= 0
             else next(i for i in range(len(ETIQUETAS)) if v < CORTES[i + 1]))
        xs, ys = grupos[k]
        for anillo in _anillos(f["geometry"]):
            xs += [c[0] for c in anillo] + [None]
            ys += [c[1] for c in anillo] + [None]
    fig = go.Figure()
    for k, (xs, ys) in grupos.items():
        if xs:
            fig.add_trace(go.Scatter(
                x=xs, y=ys, fill="toself", mode="lines", line=dict(color="white", width=0.4),
                fillcolor={-2: "#7d8597", -1: "#e3e3e3"}.get(k, COLORES[k] if k >= 0 else None), hoverinfo="skip",
                name={-2: "Excluido (Kekén u otro)", -1: "Sin producción registrada"}.get(k, ETIQUETAS[k] + " t" if k >= 0 else "")))
    fig.add_trace(go.Scatter(
        x=dm.lon, y=dm.lat, mode="markers", marker=dict(size=6, opacity=0), showlegend=False,
        customdata=dm[["municipio", "estado", "ddr", "ton_en_pie", "alimento_disponible_t"]],
        hovertemplate="<b>%{customdata[0]}</b> (%{customdata[1]})<br>DDR %{customdata[2]}"
                      "<br>Cerdo en pie: %{customdata[3]:,.0f} t<br>Alimento: %{customdata[4]:,.0f} t/año<extra></extra>"))
    fb = fabricas[fabricas.cve_ent.isin(entidades)]
    fig.add_trace(go.Scatter(
        x=fb.lon, y=fb.lat, mode="markers", name="Fábrica de alimento (DENUE)",
        marker=dict(symbol="x", size=np.clip(np.sqrt(fb.empleados_estimados) * 1.6, 6, 22), color="#1f2a44",
                    line=dict(width=1, color="white")),
        customdata=fb[["municipio", "personal", "empresa"]].fillna(""),
        hovertemplate="<b>Fábrica de alimento</b><br>%{customdata[0]}<br>%{customdata[1]}<br>%{customdata[2]}<extra></extra>"))
    fig.add_trace(go.Scatter(
        x=[planta["lon"]], y=[planta["lat"]], mode="markers", name="Tu planta",
        marker=dict(symbol="star", size=20, color="#2e7d32", line=dict(width=1.5, color="white")),
        hovertemplate=f"<b>Tu planta</b><br>{planta['nombre']}<extra></extra>"))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False, scaleanchor="x", scaleratio=1.05)
    fig.update_layout(height=640, margin=dict(l=0, r=0, t=0, b=0), plot_bgcolor="white",
                      legend=dict(title="Alimento disponible (t/año)", yanchor="top", y=0.98, x=0.01,
                                  bgcolor="rgba(255,255,255,0.85)"))
    return fig


# ---------------------------------------------------------------- cálculo con supuestos base
df, geo, hist, denue, hist_mun, repda, KEKEN = cargar()
d5 = df[df.estado.isin(SURESTE)]


@st.cache_data
def escenarios(excluir_propia, excl_base):
    """Ranking de zonas en 4 escenarios: año base 2025 o 2023 × 0% o 70% de mercado cautivo en Yucatán."""
    filas = []
    for base_lbl, base in BASES.items():
        for caut in (0, 70):
            z = zonas(mercado(d5, CA_DEFAULT, {"Yucatán": caut}, list(excl_base)), hist, denue, ca=CA_DEFAULT,
                      cautivo={"Yucatán": caut}, base=base, flete=FLETE_DEFAULT, pesos=PESOS_DEFAULT,
                      planta=PLANTA, excluir_propia=excluir_propia)
            for _, r in z.iterrows():
                filas.append({"escenario": f"Base {base} · {caut}% cautivo adicional en Yucatán", "zona": r.zona,
                              "lugar": r.lugar, "puntaje": r.puntaje})
    e = pd.DataFrame(filas)
    resumen = (e.groupby("zona").agg(peor_lugar=("lugar", "max"), lugar_promedio=("lugar", "mean"),
                                     escenarios=("lugar", "size"))
                 .query("escenarios == 4").sort_values(["peor_lugar", "lugar_promedio"]).reset_index())
    return e, resumen


# ---------------------------------------------------------------- controles
with st.sidebar:
    st.header("Tu empresa")
    with st.expander(f"Planta: {PLANTA['nombre']}"):
        lat = st.number_input("Latitud", value=PLANTA["lat"], format="%.5f")
        lon = st.number_input("Longitud", value=PLANTA["lon"], format="%.5f")
    planta = dict(PLANTA, lat=lat, lon=lon)
    flete = st.slider("Costo de flete (MXN por tonelada-km)", 0.5, 3.0, FLETE_DEFAULT, 0.05,
                      help="Con 20.1 MXN por km de tractocamión (CANACAR, 2025), 30 t por viaje y regreso vacío: "
                           "20.1 × 2 ÷ 30 ≈ 1.35 MXN por t-km. Cámbienlo por su costo real.")
    excluir_propia = st.checkbox("No contar mi planta como competencia", value=True,
                                 help="Quita del conteo las fábricas del DENUE a menos de 1 km de la planta.")
    excl_keken = st.checkbox("Excluir municipios con granjas de Kekén (REPDA)", value=True,
                             help="Grupo Porcícola Mexicano solo compra alimento de su propia fábrica: es mercado "
                                  "imposible de alcanzar. Se excluye toda la producción porcina de los municipios donde "
                                  f"tiene títulos de agua pecuarios: {', '.join(KEKEN)}.")

    st.header("Peso de cada variable")
    st.caption("Cuánto importa cada criterio en el puntaje final (se normaliza a 100%).")
    pesos = {
        "mercado": st.slider("Tamaño del mercado", 0, 100, PESOS_DEFAULT["mercado"], 5),
        "crecimiento": st.slider("Crecimiento", 0, 100, PESOS_DEFAULT["crecimiento"], 5),
        "competencia": st.slider("Poca competencia", 0, 100, PESOS_DEFAULT["competencia"], 5),
        "cercania": st.slider("Cercanía a la planta (flete)", 0, 100, PESOS_DEFAULT["cercania"], 5),
    }

    st.header("Supuestos del mercado")
    base_lbl = st.radio("Año base del tamaño de mercado", list(BASES),
                        help="2025 es el último cierre, pero trae cambios de registro (ver pestaña Crecimiento). "
                             "2023 es el último año de la serie estable.")
    base = BASES[base_lbl]
    estados = st.multiselect("Estados a comparar", SURESTE + OPCIONALES, default=SURESTE)
    ca = st.slider("Conversión alimenticia (kg de alimento por kg de cerdo vendido)", 2.4, 3.4, CA_DEFAULT, 0.1,
                   help="Granja completa: incluye cerdas, sementales y lechones. Granjas mexicanas reportan 2.76 a 2.89.")
    st.caption("**Mercado cautivo:** producción de integradoras que fabrican su propio alimento o lo venden a sus aparceros.")
    cautivo = {e: st.slider(f"% cautivo en {e}", 0, 100, 0, 5, key=f"cau_{e}") for e in estados}
    excluir_extra = st.multiselect("Excluir otros municipios",
                                   sorted(set(df[df.estado.isin(estados)].municipio) - set(KEKEN if excl_keken else [])),
                                   help="En Yucatán también se descuentan de la serie 2020–2023; en otros estados solo del año 2025.")
    excluir = list(excluir_extra) + (KEKEN if excl_keken else [])
    st.header("Meta comercial")
    meta = st.slider("Participación de mercado meta en la zona (%)", 1, 50, 10)
    minimo = st.slider("Tamaño mínimo de zona (t de alimento al año)", 0, 50_000, MIN_MERCADO, 5_000)

if not estados:
    st.warning("Elige al menos un estado.")
    st.stop()

# ---------------------------------------------------------------- recomendación robusta
EXCL_BASE = tuple(KEKEN if excl_keken else [])
denue_todo = denue
if excl_keken:  # las plantas de Kekén solo alimentan sus propias granjas: no compiten por el mercado abierto
    denue = denue[~denue.empresa.fillna("").str.contains("PORCICOLA MEXICANO")]
esc, resumen = escenarios(excluir_propia, EXCL_BASE)
rec = resumen.iloc[0]
zb = zonas(mercado(d5, CA_DEFAULT, {}, list(EXCL_BASE)), hist, denue, ca=CA_DEFAULT, cautivo={}, base="2025",
           flete=FLETE_DEFAULT, pesos=PESOS_DEFAULT, planta=PLANTA, excluir_propia=excluir_propia)
zr = zb[zb.zona == rec.zona].iloc[0]
grande = zb.sort_values("mercado_t", ascending=False).iloc[0]
gpm = denue_todo[(denue_todo.cve_ent == grande.cve_ent) & (denue_todo.cve_ddr == grande.cve_ddr)
            & denue_todo.empresa.fillna("").str.contains("PORCICOLA MEXICANO")]

st.title("¿A qué zona del Sureste conviene dirigir la venta de alimento balanceado para cerdos?")
st.markdown(
    "**Decisión:** a qué Distrito de Desarrollo Rural (DDR) asigna la empresa su siguiente esfuerzo de ventas. "
    "**Para quién:** la dirección comercial de una empresa de alimentos balanceados con planta en "
    f"{PLANTA['nombre']}. **Criterio:** maximizar las ventas rentables, con un puntaje que combina cuatro "
    "variables: **tamaño del mercado**, **crecimiento**, **competencia** y **cercanía a la planta**."
)
segunda = zb[zb.zona != rec.zona].iloc[0]
comp_txt = ("no tiene fábricas de alimento registradas" if zr.fabricas == 0
            else f"tiene {int(zr.fabricas)} fábricas de alimento competidoras")
txt = (f"**Recomendación:** dirigir el siguiente esfuerzo de ventas al **{rec.zona}**: ≈ {fmt(zr.mercado_t)} t de "
       f"alimento al año de mercado abierto, crece {zr.crecimiento_pct:.1f}% anual (2020–2023), {comp_txt} y queda a "
       f"≈ {fmt(zr.km)} km de tu planta (flete ≈ ${fmt(zr.flete_mxn_t)}/t). Nunca baja del lugar "
       f"{int(rec.peor_lugar)} en los 4 escenarios probados (año base 2025 o 2023, con 0% o 70% de mercado cautivo "
       f"adicional en Yucatán). Segunda ruta: **{segunda.zona}**.")
if EXCL_BASE:
    txt += (f" Ya se excluyó la producción de los {len(EXCL_BASE)} municipios donde Grupo Porcícola Mexicano (Kekén) "
            "tiene granjas, porque solo compran alimento de su propia fábrica.")
st.success(txt)

# ---------------------------------------------------------------- fundamentos en bullets
def _lugar(n):
    return f"{int(n)}.º"


def _concentracion(z):
    """Participación de los 2 municipios con más producción (sin excluidos) dentro de una zona."""
    p = (d5[(d5.cve_ent == z.cve_ent) & (d5.cve_ddr == z.cve_ddr) & ~d5.municipio.isin(EXCL_BASE)]
         .groupby("municipio").ton_en_pie.sum().sort_values(ascending=False))
    return p, (p.head(2).sum() / p.sum() if p.sum() > 0 else 0)


rank_mercado = int((zb.mercado_t > zr.mercado_t).sum()) + 1
lugares_rec = esc[esc.zona == rec.zona].sort_values("escenario")
otras = zb[zb.zona != rec.zona].head(3)
fuera = zb[zb.estado != zr.estado].sort_values("mercado_t", ascending=False).head(1)
prod_rec, conc_rec = _concentracion(zr)
kek_t = d5[d5.municipio.isin(EXCL_BASE)].ton_en_pie.sum()
kek_pct = kek_t / d5[d5.cve_ent == 31].ton_en_pie.sum() if len(EXCL_BASE) else 0

b_datos = [
    f"**Es el mercado abierto {'más grande' if rank_mercado == 1 else f'número {rank_mercado}'} del Sureste.** "
    f"Consume ≈ {fmt(zr.mercado_t)} t de alimento al año. Con 10% de participación serían ≈ "
    f"{fmt(zr.mercado_t * 0.10)} t al año.",
    f"**Crecimiento:** {zr.crecimiento_pct:.1f}% anual entre 2020 y 2023 (serie estable del SIAP"
    + (", sin los municipios de Kekén" if EXCL_BASE else "") + ").",
    (f"**Competencia:** no hay fábricas de alimento registradas en sus {int(zr.municipios)} municipios."
     if zr.fabricas == 0 else
     f"**Competencia:** es alta: {int(zr.fabricas)} fábricas de alimento con ≈ {fmt(zr.empleados_competencia)} empleados"
     + (" (sin contar tu planta ni las de Kekén, que solo alimentan sus propias granjas)." if EXCL_BASE else ".")),
    f"**Flete:** queda a ≈ {fmt(zr.km)} km de tu planta, ≈ ${fmt(zr.flete_mxn_t)} por tonelada"
    + (f"; llevarlo al mercado grande fuera de {zr.estado}, el {fuera.zona.iloc[0]}, cuesta ≈ "
       f"${fmt(fuera.flete_mxn_t.iloc[0])} por tonelada."
       if len(fuera) else "."),
    f"**Aguanta los cambios de supuestos:** sus lugares en los 4 escenarios son "
    f"{', '.join(_lugar(x) for x in lugares_rec.lugar)}.",
]
if EXCL_BASE:
    b_datos.insert(0, f"**Mercado cautivo descontado:** se quitaron {fmt(kek_t)} t de cerdo en pie ({kek_pct:.0%} de "
                      f"Yucatán) de {len(EXCL_BASE)} municipios con granjas de Kekén según el REPDA: {', '.join(EXCL_BASE)}. "
                      "Kopomá y Opichén también tienen títulos, pero el SIAP no les registra producción porcina.")

b_otras = []
for _, o in otras.iterrows():
    _, conc_o = _concentracion(o)
    linea = (f"**{o.zona}:** ≈ {fmt(o.mercado_t)} t ({o.mercado_t / zr.mercado_t:.0%} del mercado de la recomendada), "
             f"crece {o.crecimiento_pct:.1f}% anual, {int(o.fabricas)} fábrica{'s' if o.fabricas != 1 else ''} "
             f"competidora{'s' if o.fabricas != 1 else ''}, flete ≈ ${fmt(o.flete_mxn_t)}/t.")
    if conc_o >= 0.8:
        p_o, _ = _concentracion(o)
        linea += (f" Ojo: el {p_o.iloc[0] / p_o.sum():.0%} de su producción está en un solo municipio "
                  f"({p_o.index[0]}).")
    b_otras.append(linea)

# Yaxcabá: probable producción de Kekén registrada en otro municipio (Sotuta cae y Yaxcabá sube en 2025)
nota_yax = ""
if excl_keken and "Yaxcabá" not in EXCL_BASE:
    hy = hist_mun[(hist_mun.cve_ddr == 182) & (hist_mun.cve_mun.isin([104, 69]))].set_index("cve_mun")
    t25 = d5[d5.cve_ent == 31].groupby("municipio").ton_en_pie.sum()
    if {104, 69} <= set(hy.index) and {"Yaxcabá", "Sotuta"} <= set(t25.index):
        nota_yax = (f"**Yaxcabá (DDR Valladolid) probablemente también es de Kekén.** No aparece en el REPDA a su nombre, "
                    f"pero su producción saltó de {fmt(hy.loc[104, 't2023'])} t en 2023 a {fmt(t25['Yaxcabá'])} t en 2025, "
                    f"mientras Sotuta, municipio vecino con granjas de Kekén, cayó de {fmt(hy.loc[69, 't2024'])} t en 2024 "
                    f"a {fmt(t25['Sotuta'])} t en 2025. Parece la misma producción registrada en otro municipio. "
                    "Si se excluye (barra lateral, *Excluir otros municipios*), el DDR Valladolid casi desaparece.")

b_riesgo = []
if zr.fabricas > 0:
    b_riesgo.append(f"**Es la zona más disputada.** La ventaja de tu planta es el flete: ≈ ${fmt(zr.flete_mxn_t)}/t contra "
                    f"≈ ${fmt(otras.flete_mxn_t.min())}/t o más en cualquier otra zona. Hay que competir con servicio y "
                    "precio entregado, no solo con precio de lista.")
if conc_rec >= 0.5:
    b_riesgo.append(f"El **{conc_rec:.0%}** de la producción está en dos municipios ({prod_rec.index[0]} y "
                    f"{prod_rec.index[1]}). Si son granjas integradas, ese mercado no está abierto.")
b_riesgo.append("**Se excluye todo el municipio**, no solo la granja de Kekén. Si en esos municipios hay productores "
                "independientes, el mercado real es algo mayor." if EXCL_BASE else
                "**Mercado cautivo:** parte de la producción puede ser de integradoras con alimento propio.")
if nota_yax:
    b_riesgo.append(nota_yax)

top_mun = prod_rec.head(3)
with st.expander(f"¿Por qué el {rec.zona}? Los fundamentos", expanded=True):
    st.markdown("**Lo que dicen los datos**\n" + "\n".join(f"- {x}" for x in b_datos)
                + "\n\n**Las alternativas, comparadas**\n" + "\n".join(f"- {x}" for x in b_otras)
                + "\n\n**Riesgos y cuidados**\n" + "\n".join(f"- {x}" for x in b_riesgo)
                + f"\n\n**Siguiente paso:** asignar la fuerza de ventas primero al {rec.zona}, empezando por los "
                  f"municipios con más producción abierta ({', '.join(top_mun.index)}), y abrir el {segunda.zona} "
                  "como segunda ruta.")

# ---------------------------------------------------------------- cálculo con los controles
d = mercado(df[df.estado.isin(estados)], ca, cautivo, excluir)
z = zonas(d, hist, denue, ca=ca, cautivo=cautivo, base=base, flete=flete, pesos=pesos, planta=planta,
          excluir_propia=excluir_propia, minimo=minimo)
if z.empty:
    st.warning("Con estos supuestos ninguna zona alcanza el tamaño mínimo. Baja el mínimo o el % cautivo.")
    st.stop()
top = z.iloc[0]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Zona #1 con tus supuestos", top.ddr, f"{top.estado} · puntaje {top.puntaje:.0f}/100", delta_color="off")
c2.metric("Mercado de la zona #1 (t/año)", fmt(top.mercado_t), f"crece {top.crecimiento_pct:.1f}% anual",
          delta_color="off")
venta = top.mercado_t * meta / 100
c3.metric(f"Venta potencial con {meta}% (t/año)", fmt(venta),
          f"flete ≈ ${fmt(venta * top.flete_mxn_t / 1e6, 1)} millones/año", delta_color="off")
c4.metric("Flete a la zona #1", f"${fmt(top.flete_mxn_t)}/t", f"≈ {fmt(top.km)} km por carretera", delta_color="off")
if top.zona != rec.zona:
    fila_rec = z[z.zona == rec.zona]
    pos = (f"queda en el lugar {int(fila_rec.lugar.iloc[0])} ({fila_rec.puntaje.iloc[0]:.1f} puntos)"
           if len(fila_rec) else "no alcanza el tamaño mínimo")
    st.info(f"En este escenario el primer lugar es **{top.zona}** ({top.puntaje:.1f} puntos) y {rec.zona} {pos}. "
            "La recomendación no depende de un solo escenario: elige la zona que se mantiene arriba en los 4 "
            "(pestaña *Sensibilidad*).")

t0, t1, t2, t3, t4, t5, t6 = st.tabs(["🏆 Puntaje", "🗺️ Mapa", "📈 Crecimiento", "🏭 Competencia",
                                      "⚖️ Sensibilidad", "🔎 Verificación", "📚 Fuentes y límites"])

with t0:
    st.caption(f"Zonas con al menos {fmt(minimo)} t de alimento al año. Cada variable se califica de 0 a 100 "
               "frente a las demás zonas y se pondera con los pesos de la barra lateral.")
    largo = z.head(12).melt(id_vars=["zona"], value_vars=["p_mercado", "p_crecimiento", "p_competencia", "p_cercania"],
                            var_name="variable", value_name="valor")
    tot_p = sum(pesos.values()) or 1
    largo["aporte"] = largo.apply(lambda r: r.valor * pesos[r.variable[2:]] / tot_p, axis=1)
    largo["variable"] = largo.variable.map({"p_mercado": "Mercado", "p_crecimiento": "Crecimiento",
                                            "p_competencia": "Poca competencia", "p_cercania": "Cercanía"})
    fig = px.bar(largo, x="aporte", y="zona", color="variable", orientation="h",
                 color_discrete_sequence=["#c3301f", "#f9a03f", "#1f2a44", "#2e7d32"],
                 labels={"aporte": "Puntaje (0–100)", "zona": "", "variable": "Aporte de"})
    fig.update_layout(yaxis={"categoryorder": "total ascending"}, height=520, margin=dict(l=0, r=0, t=10, b=0))
    st.plotly_chart(fig, width="stretch")
    tabla = z[["lugar", "zona", "puntaje", "mercado_t", "crecimiento_pct", "fabricas", "empleados_competencia",
               "km", "flete_mxn_t"]].rename(columns={
        "lugar": "#", "zona": "Zona", "puntaje": "Puntaje", "mercado_t": "Mercado (t alimento/año)",
        "crecimiento_pct": "Crecimiento anual 2020–23 (%)", "fabricas": "Fábricas competidoras",
        "empleados_competencia": "Empleados en competencia", "km": "Km a la planta", "flete_mxn_t": "Flete (MXN/t)"})
    st.dataframe(tabla.round({"Puntaje": 1, "Mercado (t alimento/año)": 0, "Crecimiento anual 2020–23 (%)": 1,
                              "Km a la planta": 0, "Flete (MXN/t)": 0}), hide_index=True, width="stretch")
    st.download_button("Descargar la tabla (CSV)", z.to_csv(index=False).encode("utf-8"), "zonas_puntaje.csv", "text/csv")

with t1:
    st.caption("Color: toneladas de alimento al año que consumiría la producción porcina disponible de cada municipio "
               "(cierre 2025). ✕: fábricas de alimento para animales del DENUE (tamaño según empleados). ★: tu planta.")
    dm = (d.groupby(["geo_id", "estado", "municipio"], as_index=False)
            .agg(ddr=("ddr", lambda x: ", ".join(sorted(set(x)))), ton_en_pie=("ton_en_pie", "sum"),
                 alimento_disponible_t=("alimento_disponible_t", "sum"), lat=("lat", "first"), lon=("lon", "first")))
    st.plotly_chart(mapa(dm, geo, set(d.cve_ent), denue_todo, planta, frozenset(d[d.excluido].geo_id)), width="stretch")

with t2:
    st.markdown("**Producción de cerdo en pie por estado, 2020–2025 (t).** Los saltos de 2024 (Yucatán) y 2025 "
                "(Chiapas y Campeche) no son crecimiento normal: municipios que reportaban decenas de toneladas pasan a "
                "miles de un año a otro. Son cambios en cómo se registra la producción. Por eso el crecimiento se mide "
                "con **2020–2023**, el periodo en que la serie es consistente.")
    serie = hist.merge(d.groupby(["cve_ent", "cve_ddr", "estado"], as_index=False).ton_en_pie.sum()
                        .rename(columns={"ton_en_pie": "t2025"}), on=["cve_ent", "cve_ddr"], how="left")
    nombres = d.drop_duplicates("cve_ent").set_index("cve_ent").estado
    serie["estado"] = serie.cve_ent.map(nombres)
    serie = serie.dropna(subset=["estado"])
    por_estado = serie.groupby("estado")[[f"t{y}" for y in range(2020, 2026)]].sum().reset_index()
    largo = por_estado.melt(id_vars="estado", var_name="año", value_name="t")
    largo["año"] = largo["año"].str[1:].astype(int)
    fig = px.line(largo, x="año", y="t", color="estado", markers=True,
                  labels={"t": "Cerdo en pie (t)", "año": "", "estado": "Estado"})
    fig.add_vrect(x0=2023.5, x1=2025.3, fillcolor="#f9a03f", opacity=0.12, line_width=0,
                  annotation_text="Cambios de registro", annotation_position="top left")
    fig.update_layout(height=430, margin=dict(l=0, r=0, t=30, b=0))
    st.plotly_chart(fig, width="stretch")
    st.markdown("**Crecimiento anual promedio 2020–2023 por zona (%)**")
    fig = px.bar(z.sort_values("crecimiento_pct"), x="crecimiento_pct", y="zona", orientation="h", color="estado",
                 labels={"crecimiento_pct": "% anual", "zona": "", "estado": "Estado"})
    fig.update_layout(height=420, margin=dict(l=0, r=0, t=10, b=0))
    st.plotly_chart(fig, width="stretch")

with t3:
    st.markdown("Fábricas de **alimentos para animales** (SCIAN 311110) registradas en el DENUE del INEGI. "
                "Incluyen alimento para cerdos, aves y ganado, así que miden la competencia en general.")
    fb = denue_todo[denue_todo.cve_ent.isin(set(d.cve_ent))].copy()
    fb["dist_planta_km"] = km_linea_recta(planta["lat"], planta["lon"], fb.lat, fb.lon)
    cerca = fb[fb.dist_planta_km <= 1]
    if len(cerca) and not excluir_propia:
        st.warning(f"La fábrica a menos de 1 km de tu planta "
                   f"({', '.join(cerca.empresa.fillna('sin nombre').unique())}) se está contando como competencia. "
                   "Si es tu propia planta, marca *No contar mi planta como competencia* en la barra lateral.")
    grandes = fb[fb.empresa.notna()].sort_values(["cve_ent", "empleados_estimados"], ascending=[True, False])
    st.markdown("**Fábricas con 51 empleados o más** (solo se muestran nombres de empresas grandes; los "
                "establecimientos chicos pueden llevar nombre de persona)")
    st.dataframe(grandes[["municipio", "personal", "empresa", "dist_planta_km"]]
                 .rename(columns={"municipio": "Municipio", "personal": "Personal", "empresa": "Empresa",
                                  "dist_planta_km": "Km a tu planta (línea recta)"}).round(0),
                 hide_index=True, width="stretch")
    n_gpm = fb.empresa.fillna("").str.contains("PORCICOLA MEXICANO").sum()
    if n_gpm:
        st.info(f"El DENUE registra **{n_gpm} plantas de alimento de Grupo Porcícola Mexicano (Kekén)** en Yucatán. "
                "Solo alimentan las granjas de Kekén, así que "
                + ("**no se cuentan como competencia** y sus granjas se excluyen del mercado (casilla de la barra lateral)."
                   if excl_keken else "son mercado cautivo que no se le puede vender."))

with t4:
    st.markdown("**¿La recomendación aguanta si cambian los supuestos?** Lugar de cada zona en los 4 escenarios "
                "(pesos y demás supuestos en su valor base).")
    piv = esc.pivot_table(index="zona", columns="escenario", values="lugar").reindex(resumen.zona)
    piv["Peor lugar"] = resumen.set_index("zona").peor_lugar
    st.dataframe(piv.head(10).astype("Int64"), width="stretch")
    st.markdown("**Puntaje de las zonas cuando cambia el % cautivo en Yucatán** (con tus pesos y año base).")
    filas = []
    for pct in range(0, 101, 10):
        cz = dict(cautivo, **{"Yucatán": pct})
        s = zonas(mercado(df[df.estado.isin(estados)], ca, cz, excluir), hist, denue, ca=ca, cautivo=cz, base=base,
                  flete=flete, pesos=pesos, planta=planta, excluir_propia=excluir_propia, minimo=minimo)
        filas += [{"pct": pct, "zona": r.zona, "puntaje": r.puntaje} for _, r in s.iterrows()]
    sens = pd.DataFrame(filas)
    sens = sens[sens.zona.isin(z.head(5).zona)]
    fig = px.line(sens, x="pct", y="puntaje", color="zona", markers=True,
                  labels={"pct": "% de la producción de Yucatán cautiva", "puntaje": "Puntaje (0–100)", "zona": "Zona"})
    fig.update_layout(height=450, margin=dict(l=0, r=0, t=10, b=0))
    st.plotly_chart(fig, width="stretch")

with t5:
    st.markdown("Cada cifra sale de una consulta SQL sobre los archivos de `data/`. Las mismas consultas están en "
                "`consultas_verificacion.sql`.")
    P = lambda f: f.as_posix()
    consultas = {
        "1. Producción de cerdo en pie por DDR, 2025 (SIAP original)": f"""
SELECT Nomestado AS estado, Nomddr AS ddr, ROUND(SUM(Volumen)) AS ton_en_pie,
       ROUND(SUM(Volumen) * {CA_DEFAULT}) AS alimento_t
FROM read_csv('{P(CSV_SIAP)}', encoding='latin-1')
WHERE Nomespecie = 'Porcino' AND Nomproducto = 'Ganado en Pie'
  AND Nomestado IN ('Yucatán','Campeche','Quintana Roo','Tabasco','Chiapas')
GROUP BY 1, 2 ORDER BY 3 DESC LIMIT 10""",
        "2. Crecimiento anual 2020–2023 por DDR (extracto SIAP)": f"""
SELECT ddr, t2020, t2023, ROUND(100 * (POWER(t2023 / t2020, 1.0 / 3) - 1), 1) AS crecimiento_pct
FROM read_csv('{P(CSV_HIST)}')
WHERE cve_ent IN (4, 7, 23, 27, 31) AND t2023 > 3000 ORDER BY crecimiento_pct DESC""",
        "3. Fábricas de alimento por municipio en Yucatán (DENUE)": f"""
SELECT municipio, COUNT(*) AS fabricas, SUM(empleados_estimados) AS empleados_estimados
FROM read_csv('{P(CSV_DENUE)}') WHERE cve_ent = 31 GROUP BY 1 ORDER BY 3 DESC""",
        "4. Plantas de Grupo Porcícola Mexicano (DENUE)": f"""
SELECT municipio, personal, empresa FROM read_csv('{P(CSV_DENUE)}')
WHERE empresa LIKE '%PORCICOLA MEXICANO%'""",
        "5. Saltos de registro: Tuxtla Gutiérrez y Mérida, 2023 → 2025": f"""
SELECT h.ddr, h.t2023, h.t2024, ROUND(SUM(s.Volumen), 1) AS t2025
FROM read_csv('{P(CSV_HIST)}') h
JOIN read_csv('{P(CSV_SIAP)}', encoding='latin-1') s
  ON s.Cveestado = h.cve_ent AND s.Cveddr = h.cve_ddr
 AND s.Nomespecie = 'Porcino' AND s.Nomproducto = 'Ganado en Pie'
WHERE h.ddr IN ('Tuxtla Gutiérrez', 'Mérida', 'Valladolid') GROUP BY ALL""",
        "6. Granjas de Kekén: títulos de agua por municipio (REPDA)": f"""
SELECT municipio, COUNT(*) AS titulos, ROUND(SUM(volumen_m3_anio)) AS m3_anio
FROM read_csv('{P(CSV_REPDA)}') GROUP BY 1 ORDER BY 3 DESC""",
        "7. Sotuta y Yaxcabá, 2023 → 2025 (¿producción reasignada?)": f"""
SELECT m.cve_mun, s.Nommunicipio AS municipio, m.t2023, m.t2024, ROUND(s.Volumen, 1) AS t2025
FROM read_csv('{P(CSV_HIST_MUN)}') m
JOIN read_csv('{P(CSV_SIAP)}', encoding='latin-1') s
  ON s.Cveestado = 31 AND s.Cvempio = m.cve_mun AND s.Cveddr = m.cve_ddr
 AND s.Nomespecie = 'Porcino' AND s.Nomproducto = 'Ganado en Pie'
WHERE m.cve_mun IN (69, 104)""",
    }
    for titulo, sql in consultas.items():
        with st.expander(titulo):
            st.code(sql.replace(P(DATA) + "/", "data/").strip(), language="sql")
            st.dataframe(duckdb.sql(sql).df(), hide_index=True, width="stretch")

with t6:
    st.markdown(f"""
**Datos**
- **Producción pecuaria municipal, cierre 2025.** SIAP, Secretaría de Agricultura y Desarrollo Rural. Datos abiertos,
  cifras definitivas: [nube.agricultura.gob.mx/datosAbiertos/Pecuario.php](https://nube.agricultura.gob.mx/datosAbiertos/Pecuario.php).
  Archivo original sin cambios en `data/siap_cierre_pecuario_2025.csv`.
- **Producción porcina 2020–2024 por DDR.** Mismo portal del SIAP (cierres 2020 a 2024, nivel municipal), sumada por DDR
  en `data/siap_porcino_ddr_2020_2024.csv` (solo *Porcino · Ganado en pie*, 7 estados).
- **Competencia.** DENUE del INEGI, descarga masiva del sector 31-33 consultada el 10 de diciembre de 2026, clase
  311110 *Elaboración de alimentos para animales*. En `data/denue_alimentos_animales_sureste.csv` se guardan municipio,
  rango de personal, coordenadas y fecha de alta; el nombre de la empresa solo para las de 51 empleados o más.
  Los empleados se estiman con el punto medio de cada rango.
- **Flete.** {FLETE_DEFAULT} MXN por tonelada-km, a partir del costo de 20.1 MXN por km de tractocamión que reporta
  CANACAR para 2025, con 30 t por viaje y regreso vacío. Distancia por carretera ≈ línea recta × {FACTOR_CARRETERA}.
- **Granjas de Kekén.** Registro Público de Derechos de Agua (REPDA) de CONAGUA, corte del 16 de noviembre de 2026:
  21 títulos de uso pecuario o de diferentes usos de Grupo Porcícola Mexicano, ubicados por municipio con la búsqueda
  avanzada por tipo de aprovechamiento (subterráneos). En `data/repda_grupo_porcicola_mexicano_yucatan.csv`.
  Kopomá y Opichén tienen títulos, pero el SIAP no les registra producción porcina.
- **Planta:** Proveedora de Alimentos Avepecuarios (PROVI), coordenadas de su registro en el DENUE (colonia Emiliano Zapata Oriente, Mérida).
- **Límites municipales:** INEGI/CONABIO 2023 (versión GeoJSON de PhantomInsights/mexico-geojson, licencia MIT).
- **Conversión alimenticia:** {CA_DEFAULT} kg de alimento por kg de cerdo vendido (granjas mexicanas: 2.76 a 2.89, BM Editores).
- **Sin datos personales:** solo agregados por municipio y empresas grandes con razón social.

**Cómo se calcula el puntaje**

1. *Mercado* = t de cerdo en pie × conversión × (1 − % cautivo). Se califica en proporción a la zona más grande.
2. *Crecimiento* = crecimiento anual promedio 2020–2023 de la producción del DDR.
3. *Competencia* = empleados estimados en fábricas de alimento del DDR por cada 10 mil t de mercado (menos es mejor).
4. *Cercanía* = km por carretera desde la planta al centro productivo del DDR (menos es mejor).

Crecimiento, competencia y cercanía se califican de 0 a 100 entre las zonas; el puntaje final es el promedio ponderado.

**Límites que pueden cambiar la recomendación**
1. **Mercado cautivo.** Se excluye toda la producción de los municipios donde Kekén tiene títulos de agua (REPDA). Es
   una aproximación: en esos municipios puede haber productores independientes, y Kekén puede tener granjas
   registradas en otro municipio (p. ej. Yaxcabá). La pestaña *Sensibilidad* prueba además 70% cautivo adicional.
2. **Saltos en la serie del SIAP.** Yucatán sube 46% en 2024, y Tuxtla Gutiérrez pasa de 8 mil a 56 mil t en 2025.
   Son cambios de registro; por eso se ofrece el año base 2023 y el crecimiento se mide 2020–2023.
3. **La competencia se mide donde está la fábrica**, no hasta dónde reparte. Una planta de Mérida también vende en Valladolid.
4. **Toneladas no son clientes.** No sabemos cuántas granjas hay ni de qué tamaño.
5. **Flete aproximado:** línea recta × {FACTOR_CARRETERA}, un solo costo por t-km y sin casetas.

**Datos que pediríamos para decidir mejor:** unidades de producción porcina por municipio y tamaño (Censo Agropecuario
2022), qué parte de cada zona está integrada o en aparcería, y la capacidad instalada de las fábricas competidoras.
""")

st.divider()
st.caption(f"Equipo: {' · '.join(EQUIPO)} · Big Data, Universidad Marista de Mérida · Datos: SIAP (cierres pecuarios "
           "2020–2025), DENUE del INEGI (diciembre de 2026), CANACAR · Límites: INEGI/CONABIO 2023.")
