# Auditoría independiente de resultados: modelos temporales con 41 personas (14-12-2026)

La hizo un agente independiente el 15-12-2026, con código propio. No usó `report()`, no reentrenó ningún modelo y no modificó archivos del repositorio. Sus scripts quedaron fuera del repositorio, en `/tmp/audit_mt/`.

**Veredicto: resultados válidos, con reservas de interpretación.** Las cifras, las decisiones y la cronología se reproducen exactamente. No hay fuga de personas ni de ventanas futuras. Las reservas no invalidan la comparación registrada. Lo que limitan es lo que se puede afirmar con ella (ver hallazgos).

| Punto | Resultado |
|---|---|
| 1. Registro y cronología | OK |
| 2. Script frente a protocolo, particiones e integridad | OK |
| 3. Fuga de información futura | OK |
| 4. Recálculo de AUC, contrastes, IC, p y decisiones | OK (diferencia 0,0) |
| 5. Control hgb_c32 − hgb_c1 | OK (reproduce P1 de la reapertura) |
| 6. Sesgos de la comparación | Reservas (hallazgos 1 a 4) |

## 1. Registro y cronología

- `71ce4871` (14-12 18:46:36 −03) agrega `protocolo.json` y `scripts/modelos_temporales_41p.py`. `0c2fef33` (15-12 00:55) agrega las predicciones, los CSV y los logs. Ambos commits están en `origin/main`.
- `created_utc` del protocolo: 21:46:29 UTC, es decir, 18:46:29 −03. Los primeros grupos terminaron a las 18:52 (activación) y a las 18:56 (atención). `run()` exige que el protocolo exista y que sus hashes coincidan.
- Los 13 sha256 de `inputs` coinciden con los archivos actuales. El script no cambió desde el registro.
- Los logs muestran una sola pasada por tarea: 40 grupos sin repeticiones y un `FIN_*`. Además `assert not dest.exists()` impide sobrescribir.
- Menor: el protocolo no incluye hashes de las dependencias importadas (`temporales_core.py`, `baselines_estaticos.py`, `evaluar_*`, `reconstruir_profesor_atencion_binaria.py`, `eeg_por_canal_v2.py`). Según `git log`, ninguna cambió después de 01-11-2026, así que no hay efecto práctico.

## 2. Script frente a protocolo

- Hiperparámetros: `NET` y `ARCH` coinciden con el protocolo y con `V3.GRU` (hay un assert). HGB coincide con `V3.HGB`, con 7 hojas en atención y 15 en activación. El contexto es 32. Las semillas de red son 1, 2 y 3, con probabilidades promediadas. Las particiones son 1101 a 1105.
- `folds_rep` es idéntico al de `resultados/reapertura_41p_22-11-2026/protocolo.json`.
- Señales prohibidas: `V3.Task` verifica con assert que no estén. Lo confirmé sobre los datos reales:
  - atención usa 360 columnas, ninguna de mirada ni de pupila, e incluye 9 de GSR, que están permitidas;
  - activación usa 367 columnas, ninguna de GSR.
- Preprocesamiento: en `R.fold_setup` la imputación y la escala se ajustan solo con las filas etiquetadas de las personas de entrenamiento. Después solo se aplica `transform` al resto. Los pesos `V3.weights` se calculan con las filas de entrenamiento.
- Integridad, verificada en las predicciones:
  - en cada semilla hay 41 personas, cada una en un solo grupo, y los grupos coinciden con `folds_rep`;
  - hay 22.176 filas por modelo en atención y 11.796 en activación;
  - cada `source_row` tiene exactamente las 7 estrategias, con la misma etiqueta, y el conjunto de filas es igual en las 5 semillas;
  - no hay NaN y todas las probabilidades están entre 0 y 1;
  - las 41 personas tienen ambas clases en cada combinación de semilla y estrategia.

## 3. Fuga de información futura

- Revisé `history_indices` con los datos reales, en ambas tareas. Todos los índices de historial son menores o iguales a la fila actual, tienen marca de tiempo menor o igual y pertenecen a la misma combinación de persona, registro, segmento y estímulo. La última posición válida es la ventana actual. El relleno es contiguo a la derecha.
- Prueba directa con las redes sin entrenar, en modo `eval` y en modo `train`: alterar las posiciones de relleno, que son las posteriores a la ventana actual, no cambia la salida. La diferencia es 0 en GRU, LSTM, BiLSTM y Transformer, y menor que 3e-7 en la TCN, que es ruido de punto flotante. Alterar la ventana actual sí cambia la salida.
- Por arquitectura:
  - BiLSTM: el estado hacia atrás de `pack_padded_sequence` parte en la ventana actual y recorre hacia la más antigua, así que solo usa pasado y presente;
  - TCN: convoluciones causales con relleno a la izquierda; su campo receptivo es de 61 ventanas, mayor que 32;
  - Transformer: máscara causal más máscara de relleno.

## 4. Recálculo

El recálculo siguió el protocolo: AUC por persona en cada semilla, promediada sobre las 5; bootstrap por persona (20.000 remuestreos, semilla 20261029, percentiles); inversión de signos (200.000, semilla 20261116); Holm sobre las 8 pruebas principales; regla de decisión con "inferior" antes que "nulo". La diferencia máxima con `contrastes.csv` y `descriptivos.csv` es 0,0 en delta, IC95, IC90, p, p Holm y AUC. Las 26 decisiones, la columna `improved` y el número de personas coinciden.

| Tarea | Contraste principal | Delta | IC95 | p Holm | Mejoran | Decisión |
|---|---|---|---|---|---|---|
| atención | lstm − hgb_c32 | −0,0404 | [−0,0568; −0,0266] | < 0,0001 | 2/41 | inferior |
| atención | bilstm − hgb_c32 | −0,0287 | [−0,0419; −0,0172] | < 0,0001 | 9/41 | inferior |
| atención | tcn − hgb_c32 | −0,0290 | [−0,0397; −0,0190] | < 0,0001 | 8/41 | inferior |
| atención | transformer − hgb_c32 | −0,0271 | [−0,0375; −0,0176] | < 0,0001 | 6/41 | inferior |
| activación | lstm − hgb_c32 | +0,0172 | [−0,0205; +0,0567] | 0,80 | 21/41 | inconcluso |
| activación | bilstm − hgb_c32 | +0,0315 | [−0,0034; +0,0680] | 0,38 | 28/41 | inconcluso |
| activación | tcn − hgb_c32 | +0,0084 | [−0,0258; +0,0436] | 0,80 | 23/41 | inconcluso |
| activación | transformer − hgb_c32 | +0,0278 | [−0,0033; +0,0603] | 0,38 | 24/41 | inconcluso |

Comprobaciones de robustez:

- La t pareada y Wilcoxon llevan a las mismas conclusiones. En atención, p < 1e-4. En activación, p entre 0,09 y 0,70.
- En atención el delta es negativo en las 5 particiones para las 4 arquitecturas (entre −0,051 y −0,023), y al dejar fuera a cualquier persona la media sigue entre −0,042 y −0,024.
- En activación el signo es inestable entre particiones: la TCN va de −0,008 a +0,028 y la BiLSTM de +0,012 a +0,052. La desviación entre particiones de la AUC por persona es cercana a 0,05, y las AUC absolutas son de 0,55 a 0,59.

## 5. Control

Las probabilidades de `hgb_c1` y `hgb_c32` son idénticas, con diferencia 0,0, a las de `rep_*_*.csv.gz` de la reapertura, en las 10 combinaciones de tarea y semilla y en las mismas filas, etiquetas y grupos. El control reproduce P1 de `confirmatorio.csv`:

- atención: +0,0290 [0,0212; 0,0368];
- activación: +0,0364 [0,0103; 0,0647].

## 6. Hallazgos, de mayor a menor severidad

1. **(Moderado, interpretación) El contexto efectivo es mucho menor que 32.** `history_indices` reinicia el historial ante cualquier hueco distinto de 1 s o al cambiar de segmento o estímulo.

   | Tarea | Filas con 32 ventanas | Filas con 16 o más | Filas con 5 o menos | Media |
   |---|---|---|---|---|
   | atención | 0,8 % | 16 % | 53 % | 7,8 |
   | activación | 1,6 % | 30 % | 14 % | 12,6 |

   El HGB con 32 ventanas usa los mismos índices, así que la comparación es pareja. Pero "secuencia de 32 ventanas" describe el máximo y no el caso típico. Esto limita lo que las redes pueden aprovechar del orden, sobre todo en atención, y no está declarado en el protocolo ni en el borrador.

2. **(Moderado, equidad, declarado) Se compara un HGB ajustado con redes sin búsqueda.** Las hojas del HGB (7 y 15) se eligieron en el cierre V3 por validación interna de train, que no incluía a las 41 personas, y se congelaron. Las redes usan una configuración fija heredada de la GRU, sin búsqueda ni detención temprana. El sesgo favorece al HGB, pero su magnitud probablemente es pequeña, porque solo se eligió entre dos valores de hojas. El protocolo declara el límite. El resultado "inferior" en atención vale para esta configuración y no para las arquitecturas en general.

3. **(Menor, lectura) Las decisiones de los secundarios usan p sin ajustar.** Hay 18 pruebas secundarias, y `contrastes.csv` rotula 9 de ellas como "respaldo" o "efecto relevante" con p sin ajustar. Ejemplos: en activación, transformer − hgb_c1 y bilstm − hgb_c1; en atención, bilstm, tcn y transformer − gru, con deltas de unos +0,011. El protocolo las declara descriptivas, así que no deben presentarse como hallazgos confirmatorios. Bajo Holm sobre las 18 sobrevivirían pocas.

4. **(Menor) En atención las redes no superan al HGB sin historial.** Las cuatro quedan al nivel de `hgb_c1`, con deltas entre −0,011 y +0,002, mientras que `hgb_c32` sí lo supera. Es coherente con la GRU del cierre (gru − hgb_c32 = −0,040). Una explicación posible, no comprobada, es que con secuencias cortas y sin búsqueda las redes no aprovechan el resumen de historial que el HGB sí usa.

5. **(Menor) Los hashes del protocolo no cubren todas las dependencias.** Ver el punto 1. No tiene efecto práctico.

6. **(Informativo) La activación tiene poca señal.** Las AUC están entre 0,52 y 0,59 y hay mucha variación entre particiones. Un "inconcluso" con IC90 entre −0,02 y +0,06 no permite afirmar ventaja ni equivalencia.

## Sin problemas

- Las redes y el HGB se evalúan en las mismas filas, con las mismas etiquetas, la misma ponderación por persona y clase, el mismo preprocesamiento por grupo y las mismas particiones.
- No hay personas de prueba en entrenamiento ni ventanas futuras en la entrada.
- Las señales prohibidas están excluidas en ambas tareas.
- La familia de Holm y la precedencia de "inferior" sobre "nulo" se aplicaron como estaban registradas.
