# Borrador de protocolo: modelos temporales con 41 personas (14-12-2026)

**Estado: aprobado por Mario el 14-12-2026 con las recomendaciones de la sección 8 (4 arquitecturas, hiperparámetros fijos, 5 particiones, ambas tareas). Registrado en `resultados/modelos_temporales_41p_14-12-2026/protocolo.json` con el script `scripts/modelos_temporales_41p.py`.**
Cuando Mario lo apruebe: se escribe `scripts/modelos_temporales_41p.py`, se registra `resultados/modelos_temporales_41p_<fecha>/protocolo.json` (con el hash del script y de cada entrada) en un commit propio, y recién después se corre una sola vez. Al terminar, auditoría independiente antes de escribir el informe.

## 1. Pregunta

¿Un modelo temporal que recibe la secuencia ordenada de las últimas 32 ventanas detecta mejor la atención y la activación que el modelo estático de referencia que recibe la misma información resumida (HGB con media y desviación de esas 32 ventanas)?

Es la hipótesis de la tesis ("los modelos temporales multimodales obtienen un mejor desempeño fuera de muestra que los modelos estáticos comparables") con las arquitecturas que nombra el objetivo específico: LSTM, BiLSTM, TCN y Transformer. En el cierre solo se evaluó la GRU.

**Lo que ya se sabe y hay que declarar:** en septiembre (diseño anterior, otras etiquetas, 25 personas) LSTM, BiLSTM, TCN y Transformer no superaron a la referencia estática. En el cierre con 41 personas, la GRU tampoco mostró ventaja sobre el HGB con historial. Un nulo concluyente es por lo tanto un resultado esperable y válido. Las 41 personas ya se consultaron, así que esto no es una confirmación independiente.

## 2. Qué no cambia (igual que el cierre)

| Elemento | Valor |
|---|---|
| Personas | Las 41 del análisis principal |
| Ventanas | 2 s con paso de 1 s |
| Etiqueta de atención | *Modelo Profesor* con PCA congelado, etiqueta **original** (la decisión 4 de la minuta sigue abierta; todos los resultados principales usan la original) |
| Etiqueta de activación | GSR V2 (`etiquetas_gsr_calidad_v2_01-11-2026`) |
| Entradas de atención | EEG (variables y canales) + GSR. Prohibidas: ojo y pupila |
| Entradas de activación | EEG (variables y canales) + ojo + pupila. Prohibida: GSR |
| Preprocesamiento | `V3.preprocessor()` ajustado solo con las personas de entrenamiento de cada grupo |
| Pesos | `V3.weights` (equilibra clase dentro de persona y personas entre sí) |
| Historial | 32 ventanas previas de la misma sesión, todas las ventanas (no solo etiquetadas), `V3.sequences` |
| Particiones | Las 5 particiones repetidas de 8 grupos de la reapertura (semillas 1101 a 1105), ya registradas |
| HGB | 7 hojas en atención, 15 en activación, resto de `V3.HGB` |
| Métrica | AUC por persona, promediada sobre las 5 particiones |

## 3. Modelos

Todos los modelos se entrenan en las mismas filas y grupos. Las redes comparten todo salvo el cuerpo:

- Entrada: `Linear(d, 64) + ReLU`, como la GRU del cierre.
- Salida: `Dropout(0,3) + Linear(64, 1)`, tomada en la **última ventana válida** de la secuencia (la ventana actual).
- Entrenamiento: AdamW, lr 0,001, weight decay 0,01, 12 épocas, batch 256, pérdida BCE ponderada, sin early stopping.
- Tres semillas (1, 2, 3) por grupo; la predicción es el promedio de las tres.

| Nombre | Cuerpo | Detalle |
|---|---|---|
| `hgb_c1` | — | Referencia estática sin historial |
| `hgb_c32` | — | **Referencia estática comparable**: ventana actual + media y desviación de las 32 previas |
| `gru_c32` | GRU 1 capa, 64 | Igual que en el cierre; se vuelve a entrenar para tener las mismas filas |
| `lstm_c32` | LSTM 1 capa, 64 | Estado oculto en la última ventana válida |
| `bilstm_c32` | LSTM bidireccional 1 capa, 32 por dirección | La secuencia solo contiene el pasado y la ventana actual, así que la dirección inversa **no ve el futuro** |
| `tcn_c32` | 4 bloques residuales causales, kernel 3, dilataciones 1/2/4/8, 64 canales | Campo receptivo de 61 ventanas, mayor que 32 |
| `transformer_c32` | 2 capas de encoder, d_model 64, 4 cabezas, feed-forward 128, posiciones aprendidas | Máscara causal y de relleno |

Hiperparámetros fijados de antemano, sin búsqueda, iguales a los de la GRU del cierre en todo lo común (ver decisión B).

## 4. Contrastes

**Principales (8 pruebas, Holm sobre las 8):** para cada arquitectura A ∈ {LSTM, BiLSTM, TCN, Transformer} y cada tarea:

> `A_c32 − hgb_c32`: ¿el modelo temporal supera al estático que recibe la misma información resumida?

**Secundarios (descriptivos, p sin ajustar):**

- `A_c32 − hgb_c1`: ¿el modelo temporal supera al estático sin historial?
- `A_c32 − gru_c32`: ¿alguna arquitectura supera a la GRU del cierre?
- `hgb_c32 − hgb_c1`: réplica del contraste principal del cierre, como control de que la corrida reproduce lo conocido. Sirve para chequear que la corrida es coherente, no es un resultado nuevo.

**Descriptivos:** AUC media con IC 95 % por modelo y tarea; exactitud balanceada con umbral 0,5.

## 5. Inferencia y reglas de decisión (las mismas del cierre)

- Diferencia de AUC por persona (n = 41; en activación, las personas con ambas clases).
- IC 95 % y 90 % bootstrap por persona (20.000 remuestreos, semilla 20261029).
- Permutación de signos bilateral (200.000, semilla 20261116).
- Margen de equivalencia ±0,02 (la decisión 2 de la minuta sigue abierta; se usa el mismo margen de todo el cierre).

| Decisión | Regla |
|---|---|
| Respaldo | p Holm < 0,05 e IC 95 % inferior > 0 |
| Efecto relevante | además IC 95 % inferior > 0,02 |
| Inferior | IC 95 % superior < 0 (tiene precedencia sobre nulo) |
| Nulo concluyente | IC 90 % completo dentro de (−0,02; +0,02) |
| Inconcluso | cualquier otro caso |

## 6. Ejecución

1. Prueba de tiempo con **datos sintéticos** del mismo tamaño (no se mira ninguna métrica real) para estimar la duración.
2. Registro del protocolo en Git (commit y push verificado) antes de correr.
3. Una sola corrida. Si se corta, se reanuda desde el archivo parcial con las mismas semillas, sin cambiar nada.
4. Auditoría independiente de los resultados (recálculo desde las predicciones).
5. Informe con todas las pruebas, incluidas las nulas o inferiores. Respaldo obligatorio al cerrar.

Volumen: 4 arquitecturas nuevas + GRU = 5 redes × 3 semillas × 8 grupos × 5 particiones × 2 tareas = 1.200 entrenamientos de red, más 160 HGB.

## 7. Límites que se declaran desde ya

- Una sola configuración por arquitectura, sin búsqueda: un nulo no descarta que otra configuración rinda más.
- Las redes reciben las mismas variables por ventana que el HGB, no la señal cruda.
- Las 41 personas ya se consultaron: no es una confirmación independiente.
- La escala por persona usa toda su sesión (decisión 6 de la minuta, abierta).
- En atención, parte de lo que el EEG detecta es conducta ocular (cerca de un tercio, según la limpieza ocular). Esto también vale para estos modelos.

## 8. Decisiones que necesito de Mario antes de registrar

| | Pregunta | Opciones | Recomendación |
|---|---|---|---|
| A | ¿Qué arquitecturas? | Las 4 / solo algunas | Las 4: son las que nombra el objetivo |
| B | ¿Hiperparámetros? | (1) Fijos, iguales a la GRU / (2) Búsqueda anidada dentro de cada grupo de entrenamiento | (1): comparación pareja con la GRU y costo acotado; se declara el límite. La (2) cumple mejor el objetivo 4 ("seleccionando hiperparámetros dentro del entrenamiento"), pero multiplica el costo unas 8 a 16 veces |
| C | ¿Particiones? | 5 repetidas (como la reapertura) / 1 (como el cierre final) | 5, si la prueba de tiempo dice que cabe en unos 2 días; si no, 1 |
| D | ¿Ambas tareas? | Atención y activación / solo atención | Ambas: la activación debe seguir aunque se espere un nulo, para no ajustar la pregunta a la respuesta |
