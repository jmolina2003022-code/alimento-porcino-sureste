# Guía de la presentación: 7 minutos + 3 de preguntas

Todo se presenta **con la app abierta en vivo**. Cada cifra sale de la app o de `consultas_verificacion.sql`
(el número entre corchetes indica qué consulta la respalda).
Reparto sugerido: cada integrante habla unos 2 minutos y 20 segundos, pero **los tres deben saberse todo**.

---

## 1. La pregunta y el criterio · 1 min · Juan José
*Pantalla: el título y el recuadro verde de la app.*

- "Somos una empresa de alimento balanceado para cerdos. La decisión es **dónde concentrar la fuerza de ventas
  en el Sureste**: Yucatán, Campeche, Quintana Roo, Tabasco y Chiapas."
- "Nuestro criterio es **maximizar ventas potenciales**. Lo medimos como las toneladas de alimento que consume
  la producción porcina de cada zona, quitando la parte que está cautiva porque ya tiene su propio alimento."
- "Decidimos por **Distrito de Desarrollo Rural (DDR)** y no por municipio, porque así se organiza una ruta de
  venta y de reparto."

## 2. La evidencia: tres datos con fuente · 2 min · Jenaro
*Pantalla: los números clave, luego las pestañas Mapa y Ranking.*

1. **El Sureste produjo 439,700 t de cerdo en pie en 2025, y Yucatán aporta 304,107 t** [1, 2].
   Fuente: SIAP, cierre pecuario 2025, cifras definitivas por municipio.
2. **El DDR Mérida concentra el 45% de esa producción: 199,238 t en 52 municipios, 1.85 millones de cerdos** [3, 8].
   El segundo lugar, el DDR Tuxtla Gutiérrez (Chiapas), tiene 55,636 t.
3. **Con una conversión de 2.8 kg de alimento por kg de cerdo, el Sureste consume ≈ 1.23 millones de t de
   alimento al año, de las que 557,867 t están en el DDR Mérida** [4].
   El 2.8 está dentro del rango de 2.76 a 2.89 que reportan granjas mexicanas (BM Editores). Muevan el control
   en vivo para mostrar que es un supuesto.

*Dato de apoyo:* 42 de 259 municipios suman el 80% del mercado (pestaña Ranking). El mercado está muy concentrado.

## 3. La recomendación y a quién beneficia · 1 min · Raúl
*Pantalla: recuadro verde y número "Venta potencial zona #1".*

- "Recomendamos **concentrar la fuerza de ventas en el DDR Mérida** y **abrir un segundo frente en el centro de
  Chiapas** (DDR Tuxtla Gutiérrez y Villa Flores)."
- "¿A quién beneficia? A la empresa: con 10% de participación en el DDR Mérida serían ≈ 55,800 t al año. Y a los
  productores de 52 municipios de Yucatán y 29 de Chiapas, que producen 1.85 millones y 722 mil cerdos al año
  respectivamente [8]. Ellos tendrían un proveedor más cerca."

## 4. Alternativas descartadas · 1 min · Juan José
- **Todo Yucatán como un solo bloque:** es demasiado grande para una sola ruta; el DDR Mérida solo ya es el 45% del Sureste.
- **DDR Valladolid o Ticul como segundo frente:** son casi del mismo tamaño que Tuxtla (≈ 51 mil t cada uno), pero
  están en Yucatán. Comparten el mismo riesgo de mercado cautivo. **Chiapas diversifica ese riesgo.**
- **Jiquipilas, Chiapas, por sí solo:** es el municipio #1 (34,524 t) [7], pero un solo municipio puede ser
  un solo cliente grande. Es mejor la zona completa.
- **Campeche, Tabasco y Quintana Roo:** juntos suman 36,400 t, menos que el DDR Tuxtla solo [2].

## 5. Limitaciones y el dato que pediríamos · 1.5 min · Jenaro y Raúl
*Pantalla: pestaña Sensibilidad. Muevan el control "% cautivo en Yucatán" a 80% en vivo.*

- **La más importante: el mercado cautivo.** En Yucatán, mucha producción es de integradoras que fabrican su propio
  alimento o se lo venden a sus aparceros. El SIAP no lo separa. **Si más del 72% del DDR Mérida es cautivo, la
  zona #1 pasa a ser Tuxtla Gutiérrez** [5]. Por eso proponemos Chiapas como segundo frente.
- **Toneladas no son clientes:** no sabemos cuántas granjas hay ni de qué tamaño.
- **Lugar de registro:** la producción se reporta por municipio y puede no ser donde se entrega el alimento.
- **Dato que pediríamos:** el número de unidades de producción porcina por municipio y su tamaño (Censo
  Agropecuario 2022, INEGI), y qué parte de la producción de cada zona está integrada.

**Cierre (10 segundos):** "Con datos públicos, el mercado más grande está en el DDR Mérida. Lo que no sabemos es
cuánto de ese mercado está abierto. Por eso la app deja mover ese supuesto, y por eso abrimos Chiapas como segundo frente."

---

## Preguntas probables y cómo responderlas

**¿De dónde salen los datos y de qué fecha son?**
SIAP, Secretaría de Agricultura: cierre de producción pecuaria 2025, nivel municipal, cifras definitivas. Son datos
abiertos. El archivo original está sin cambios en `data/` y la app lo consulta directo.

**¿Cómo calculan el alimento?**
Toneladas de cerdo en pie × conversión alimenticia × (1 − % cautivo). La conversión incluye a las cerdas y los
lechones, no solo la engorda.

**¿Por qué 2.8?**
Granjas mexicanas reportan de 2.76 a 2.89 (BM Editores). Usamos 2.8. Cambiarlo mueve las toneladas, pero **no
cambia el orden de las zonas**, porque multiplica a todas por igual.

**¿Qué pasa si casi toda la producción de Yucatán es de una integradora?**
Esa es nuestra limitación principal. Arriba del 72% cautivo, la zona #1 es Tuxtla Gutiérrez. Lo mostramos en la
pestaña Sensibilidad. Por eso recomendamos Chiapas como segundo frente: protege a la empresa en ese escenario.

**¿Por qué no incluyeron Veracruz?**
Definimos Sureste como los 5 estados de la región. Veracruz y Oaxaca se pueden agregar en la app con el selector
de estados. Con Veracruz, el mercado total sube a casi 2 millones de t, pero la zona #1 sigue siendo el DDR Mérida.

**¿Verificaron las cifras?**
Sí. Están en `consultas_verificacion.sql` y en la pestaña Verificación, que corre las consultas en vivo. Al
verificar encontramos que Calakmul, Escárcega y Ocosingo aparecen en dos DDR. Corregimos el cruce para no contarlos doble.

**¿Hay datos personales?**
No. Son totales por municipio publicados por el gobierno.

**¿Cuánto vale ese mercado en pesos?**
Depende del precio de lista de la empresa. Hay un campo en la barra lateral: si se captura el precio por tonelada,
la app convierte la venta potencial a pesos.
