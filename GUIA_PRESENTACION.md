# Guía de la presentación: 7 minutos + 3 de preguntas

Todo se presenta **con la app abierta en vivo**: https://alimento-porcino-sureste.streamlit.app
Cada cifra sale de la app o de `consultas_verificacion.sql` (el número entre corchetes es la consulta que la respalda).
Reparto sugerido: unos 2 minutos y 20 segundos por integrante, pero **los tres deben saberse todo**.

---

## 1. La pregunta y el criterio · 1 min · Juan José
*Pantalla: título y recuadro verde.*

- "Somos PROVI, empresa de alimento balanceado para cerdos con planta en Emiliano Zapata Oriente, Mérida. La decisión
  es **a qué zona del Sureste dirigimos el esfuerzo de ventas**."
- "Decidimos por **Distrito de Desarrollo Rural (DDR)**, porque así se arma una ruta de venta y reparto."
- "El criterio es **maximizar ventas rentables** en el **mercado que de verdad podemos ganar**. Usamos un **puntaje
  con 4 variables**: tamaño del mercado abierto, crecimiento, competencia y flete. Los pesos se mueven en la app."

## 2. La evidencia · 2 min · Jenaro
*Pantalla: fundamentos, pestañas Mapa, Competencia y Puntaje.*

1. **Primero quitamos lo que no se puede vender.** Kekén solo compra alimento de su propia fábrica. Con el REPDA
   de CONAGUA ubicamos sus granjas en 11 municipios de Yucatán y quitamos esa producción: **83,423 t de cerdo en pie,
   el 27% del estado** [Cifra 16]. En el mapa salen en gris.
2. **Mercado abierto:** el DDR Mérida es el más grande del Sureste, con ≈ **458 mil t de alimento al año** [Cifra 17].
   Fuente: SIAP, cierre 2025.
3. **Competencia:** sin contar nuestra planta ni las 4 de Kekén, hay **14 fábricas de alimento** en el DDR Mérida
   [Cifra 11 y 12]. Es la zona más disputada.
4. **Flete:** estamos a ≈ 53 km, **≈ $71 por tonelada**. Cualquier otra zona nos cuesta $129 por tonelada o más
   [Cifra 14].

## 3. La recomendación y a quién beneficia · 1 min · Raúl
*Pantalla: recuadro verde y números clave.*

- "Recomendamos **concentrar la fuerza de ventas en el DDR Mérida**, empezando por los municipios con más producción
  abierta (Mérida, Suma y Sudzal), y **abrir Ticul como segunda ruta**."
- "Con 10% de participación serían ≈ 45,800 t al año."
- "¿A quién beneficia? A la empresa, que vende donde está el mercado abierto más grande y el flete más barato. Y a
  los productores independientes del DDR Mérida, con un proveedor local que no es su competidor."
- "Mérida queda 1.º en 3 de los 4 escenarios y 2.º en el otro." [pestaña Sensibilidad]

## 4. Alternativas descartadas · 1 min · Juan José
*Pantalla: "Las alternativas, comparadas" en los fundamentos.*

- **DDR Ticul (segunda ruta):** ≈ 76 mil t, crece 3.7% anual, una sola fábrica competidora, a 95 km ($129/t).
  Es buena segunda ruta, pero su mercado es una sexta parte del de Mérida.
- **DDR Valladolid:** parecía el mejor antes de quitar a Kekén, pero Cantamayec y Sotuta son granjas de Kekén.
  Lo que queda está 93% en Yaxcabá, que probablemente también es de Kekén (ver Limitaciones).
- **DDR Tuxtla Gutiérrez (Chiapas):** su producción salta de 8 mil t en 2024 a 56 mil en 2025 (cambio de registro)
  y está a ≈ 830 km (≈ $1,100/t de flete) [Cifra 10].

## 5. Limitaciones y el dato que pediríamos · 1.5 min · Jenaro y Raúl
*Pantalla: fundamentos (Riesgos) y pestaña Crecimiento.*

- **Excluimos municipios completos, no granjas.** Si en Abalá o Umán hay productores independientes, el mercado
  real es algo mayor que el que mostramos.
- **Yaxcabá probablemente es de Kekén.** No aparece en el REPDA a su nombre, pero su producción saltó de 268 t en
  2023 a 25,786 t en 2025, mientras Sotuta (Kekén) cayó de 38,940 t en 2024 a 1,035 t [Cifra 7 de la app]. Parece la
  misma producción registrada en otro municipio. Se puede excluir en vivo desde la barra lateral.
- **Saltos en el SIAP.** Yucatán sube 46% en 2024 y Chiapas se multiplica en 2025. Por eso ofrecemos año base
  2023 y medimos el crecimiento 2020–2023. Con base 2023, Mérida sigue siendo la #1.
- **Dato que pediríamos:** el padrón de granjas por municipio con su dueño y tamaño (Censo Agropecuario 2022 o
  SENASICA) para quitar solo las granjas integradas, no el municipio completo.

**Cierre (10 s):** "Quitamos el mercado que nunca podríamos ganar. Lo que queda dice que nuestro mejor mercado
abierto está en casa: el DDR Mérida, con el flete más barato. Ahí hay que competir mejor, y Ticul es la siguiente ruta."

---

## Preguntas probables y cómo responderlas

**¿No era Valladolid antes?**
Sí. Antes de quitar a Kekén, Valladolid salía #1. Al cruzar con el REPDA vimos que Cantamayec y Sotuta son granjas de
Kekén, y Yaxcabá probablemente también. Es un buen ejemplo de por qué validamos los datos: la recomendación cambió
cuando quitamos el mercado imposible de alcanzar.

**¿Cómo saben que son granjas de Kekén?**
El REPDA de CONAGUA registra los títulos de agua de Grupo Porcícola Mexicano. Consultamos los 106 municipios de
Yucatán y encontramos sus 21 títulos de uso pecuario o de diferentes usos en 13 municipios; 11 tienen producción
porcina en el SIAP.

**Si Mérida tiene tanta competencia, ¿por qué ahí?**
Porque es el mercado abierto más grande (≈ 458 mil t, seis veces Ticul) y nuestro flete ahí es el más barato. Con
10% de participación ya son ≈ 45,800 t. Hay que ganar con servicio y precio entregado.

**¿Cómo se calcula el puntaje?**
Cada variable se califica de 0 a 100 frente a las demás zonas y se promedian con pesos 40/20/20/20, que se pueden
mover en vivo. Mérida gana mientras el tamaño del mercado pese al menos lo mismo que las demás variables (también con
25/25/25/25). Si el crecimiento pesa el doble que el mercado, gana Ticul; si la competencia pesa 60% o más, gana
Valladolid (que no tiene fábricas, pero sí el riesgo de Yaxcabá). Por eso decimos cuál peso elegimos y por qué: el
tamaño del mercado abierto es lo que más explica las ventas.

**¿Por qué crecimiento 2020–2023 y no hasta 2025?**
Porque en 2024 y 2025 hay saltos de registro, no crecimiento real. La pestaña Crecimiento los muestra.

**¿De dónde sale el flete?**
CANACAR reporta 20.1 pesos por km de tractocamión en 2025. Con 30 t por viaje y regreso vacío salen ≈ 1.35 pesos por
tonelada-km. La distancia es la línea recta × 1.3.

**¿Por qué hay una fábrica junto a su planta?**
Es nuestra planta, PROVI. No la contamos como competencia [Cifra 15].

**¿Verificaron las cifras?**
Sí: están en `consultas_verificacion.sql` y en la pestaña Verificación, que corre las consultas en vivo.
