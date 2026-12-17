# Auditoría independiente de resultados: S1, contexto continuo con 41 personas (16-12-2026)

La hizo un agente independiente el 16-12-2026, con código propio. No usó `report()`, no reentrenó ningún modelo y no modificó archivos del repositorio, salvo este informe. Sus scripts quedaron fuera del repositorio, en `/tmp/audit_cc/` (`a1_hist.py`, `a2_stats.py`, `a3_pos.py`, `a4.py`).

**Veredicto: resultados válidos, con reservas de interpretación.** La cronología, la integridad de las predicciones, las cifras y las decisiones se reproducen exactamente. No hay fuga de personas ni de ventanas futuras. El único cambio respecto de la etapa del 14-12 es la definición del historial. Las reservas no afectan la comparación registrada. Lo que limitan es su lectura: en atención, la pérdida del HGB al pasar al historial continuo es la pérdida de la señal de posición en la página (hallazgo 1).

| Punto | Resultado |
|---|---|
| 1. Registro y hashes | OK |
| 2. Único cambio: el historial; propiedades de `continuous_indices` y cobertura | OK |
| 3. Archivos de predicciones | OK |
| 4. Recálculo de AUC, contrastes, IC, p, Holm y decisiones | OK (diferencia 0,0) |
| 5. Robustez por partición y dejando fuera a una persona | OK en atención; inestable en activación (esperable) |
| 6. Riesgos de interpretación | Reservas (hallazgos 1 a 4) |

## 1. Registro y cronología

- `e7f19876` (16-12 14:52:41 −03) agrega `protocolo.json` y `scripts/contexto_continuo_41p.py`. `8d1e6e52` (16-12 21:45:42 −03) agrega las predicciones, los CSV y los logs. Ambos commits están en `origin/main`.
- `created_utc` del protocolo: 17:52:41 UTC, es decir, 14:52:41 −03. El primer grupo terminó a las 14:59 (activación) y a las 15:04 (atención). `run()` exige que los hashes coincidan y `assert not dest.exists()` impide sobrescribir.
- Los 25 sha256 de `inputs` coinciden con los archivos actuales. Entre ellos están `temporales_core.py`, que la auditoría anterior echaba de menos, y las 10 predicciones de la etapa del 14-12 usadas en los secundarios. Ningún script de los que importa la etapa cambió después de su registro.
- Los logs muestran una sola pasada por tarea: 40 grupos cada uno, sin repeticiones, y `FIN_*`.
- Entre ambos commits se registraron S2 y S3, que declaran no haber visto S1. Es compatible con la cronología, porque S1 terminó a las 21:44.

## 2. El único cambio es el historial

Comparé conceptualmente `contexto_continuo_41p.py` con `modelos_temporales_41p.py`:

- `run()` es idéntico salvo dos cosas:
  - agrega `T.hist['cont'] = continuous_indices(T.all)` y pasa la clave `'cont'` a `V3.hgb_matrix` y a `V3.sequences`;
  - deja de entrenar `hgb_c1` y `hgb_c32`, que se toman de la etapa anterior.
- Todo lo demás se reutiliza importando los mismos objetos, no copiándolos:
  - redes, entrenamiento y predicción: `M.fit_net`, `M.predict`, `M.NET` y `M.ARCH`;
  - semillas de red 1, 2 y 3, con probabilidades promediadas;
  - HGB: `V3.HGB`, con 7 hojas en atención y 15 en activación;
  - particiones: `folds_rep` de la reapertura (1101 a 1105), idénticas a las del protocolo;
  - preprocesamiento: `R.fold_setup`, que ajusta imputación y escala solo con las filas etiquetadas de entrenamiento;
  - pesos: `V3.weights` sobre las filas de entrenamiento;
  - etiquetas y señales prohibidas: `V3.Task`. Lo verifiqué sobre los datos: atención usa 360 columnas y activación 367, sin solapamiento con `FORBIDDEN`.
- Los resúmenes `summary_rep`, que dan media y desviación, y el armado de secuencias son las mismas funciones con otros índices.

Verificación de `continuous_indices` sobre los datos reales, en ambas tareas y en las 22.211 ventanas:

- Una implementación propia por fuerza bruta (ventanas con inicio en [t − 31, t] y las últimas 32) da índices y longitudes idénticos.
- La última posición válida es siempre la ventana actual. El orden es estrictamente cronológico y el relleno es contiguo a la derecha.
- Todas las ventanas del historial son de la misma persona y el mismo registro. Hay un registro por persona.
- La distancia entre la ventana más antigua y la actual es de 31 s como máximo. No hay ventanas con marca de tiempo posterior a la actual.

Cobertura en filas etiquetadas. Reproduce exactamente `coverage` del protocolo.

| Tarea | Historial | Mediana | Media | Con 32 ventanas | P5 a P95 | Con 5 o menos |
|---|---|---|---|---|---|---|
| atención | original | 5 | 7,8 | 0,78 % | | 53 % |
| atención | continuo | 24 | 24,1 | 0,78 % | 16 a 29 | 1,1 % |
| activación | original | 9 | 12,6 | 1,58 % | | 14 % |
| activación | continuo | 27 | 25,8 | 1,58 % | 19 a 30 | 0,3 % |

Que la fracción con 32 ventanas sea idéntica no es un error. Entre estímulos siempre hay un hueco de unos 2 a 3 s; en el historial, los saltos de 1 s son 441.337 y los de 3 s, unos 30.000. Por eso 32 ventanas dentro de 31 s solo ocurren dentro de un segmento de 32 s o más. El 95 % de los historiales de atención cruza al menos un borde de estímulo, y el 92 % en activación. Solo el 5 % y el 8 % de las filas, respectivamente, conservan el mismo historial que antes.

## 3. Archivos de predicciones

En las 10 combinaciones de tarea y semilla:

- hay 41 personas por semilla, cada una en un solo grupo, y los grupos coinciden con `folds_rep`;
- cada `source_row` tiene exactamente las 6 estrategias `*_cont`, con una sola etiqueta;
- no hay NaN y todas las probabilidades están entre 0 y 1;
- hay 22.176 filas por estrategia en atención y 11.796 en activación;
- las filas, la persona, la etiqueta y el grupo son idénticos a los de las predicciones del 14-12;
- las 41 personas tienen ambas clases en cada combinación de semilla y estrategia.

## 4. Recálculo

El recálculo siguió el protocolo:

- AUC por persona en cada semilla, promediada sobre las 5;
- bootstrap por persona (20.000 remuestreos, semilla 20261029, percentiles);
- inversión de signos bilateral (200.000, semilla 20261116);
- Holm sobre las 8 pruebas principales;
- "inferior" antes que "nulo"; los secundarios con p sin ajustar.

La diferencia máxima con `contrastes.csv`, `descriptivos.csv` y `auc_por_persona_*.csv` es 0,0 en delta, IC95, IC90, p, p Holm, AUC y AUC por persona. Las 24 decisiones, la columna `improved` y el número de personas coinciden.

| Tarea | Contraste principal | Delta | IC95 | p Holm | Mejoran | Decisión |
|---|---|---|---|---|---|---|
| atención | lstm_cont − hgb_cont | −0,0373 | [−0,0525; −0,0244] | < 0,0001 | 4/41 | inferior |
| atención | bilstm_cont − hgb_cont | −0,0415 | [−0,0585; −0,0267] | < 0,0001 | 5/41 | inferior |
| atención | tcn_cont − hgb_cont | −0,0280 | [−0,0409; −0,0165] | 0,0001 | 10/41 | inferior |
| atención | transformer_cont − hgb_cont | −0,0265 | [−0,0392; −0,0154] | 0,0001 | 8/41 | inferior |
| activación | lstm_cont − hgb_cont | −0,0186 | [−0,0570; +0,0215] | 1 | 18/41 | inconcluso |
| activación | bilstm_cont − hgb_cont | −0,0207 | [−0,0571; +0,0161] | 1 | 19/41 | inconcluso |
| activación | tcn_cont − hgb_cont | +0,0097 | [−0,0336; +0,0564] | 1 | 19/41 | inconcluso |
| activación | transformer_cont − hgb_cont | +0,0005 | [−0,0329; +0,0336] | 1 | 21/41 | inconcluso |

Secundarios relevantes, con p sin ajustar:

- hgb_cont − hgb_c32: atención −0,0141 [−0,0206; −0,0073], inferior; activación +0,0221 [−0,0084; +0,0523], inconcluso.
- hgb_cont − hgb_c1: atención +0,0149, respaldo; activación +0,0586, efecto relevante.
- A_cont − A_c32: en atención, negativo para las 5 redes (de −0,010 a −0,027). En activación va de −0,030 (BiLSTM) a +0,023 (TCN).

## 5. Robustez

| Tarea | Contraste | Delta por partición (mín a máx) | Particiones negativas | Dejando fuera a una persona (mín a máx) |
|---|---|---|---|---|
| atención | lstm_cont − hgb_cont | −0,042 a −0,029 | 5/5 | −0,039 a −0,033 |
| atención | bilstm_cont − hgb_cont | −0,052 a −0,036 | 5/5 | −0,043 a −0,037 |
| atención | tcn_cont − hgb_cont | −0,033 a −0,020 | 5/5 | −0,029 a −0,024 |
| atención | transformer_cont − hgb_cont | −0,033 a −0,022 | 5/5 | −0,028 a −0,023 |
| atención | hgb_cont − hgb_c32 (secundario) | −0,016 a −0,011 | 5/5 | −0,016 a −0,013 |
| activación | lstm_cont − hgb_cont | −0,033 a −0,003 | 5/5 | −0,027 a −0,013 |
| activación | bilstm_cont − hgb_cont | −0,050 a +0,005 | 4/5 | −0,029 a −0,014 |
| activación | tcn_cont − hgb_cont | −0,012 a +0,026 | 1/5 | +0,001 a +0,016 |
| activación | transformer_cont − hgb_cont | −0,020 a +0,012 | 2/5 | −0,006 a +0,006 |
| activación | hgb_cont − hgb_c32 (secundario) | +0,016 a +0,034 | 0/5 | +0,016 a +0,028 |

En atención el signo es estable en todas las particiones y ante la exclusión de cualquier persona. En activación el signo de TCN y Transformer cambia entre particiones, coherente con "inconcluso". hgb_cont − hgb_c32 en activación es positivo en las 5 particiones, pero su IC95 por persona incluye el 0.

## 6. Hallazgos, de mayor a menor severidad

1. **(Moderado, interpretación) En atención, la pérdida del HGB con historial continuo es la pérdida de la señal de posición en la página.**
   - En la etapa anterior, el historial se reiniciaba en cada estímulo, así que su longitud era exactamente la posición en el estímulo (`R.stimulus_position` se define así). El HGB podía inferirla del resumen; por ejemplo, la desviación es 0 en la primera ventana. Las redes la veían en la longitud de la secuencia.
   - Con el historial continuo, la longitud es casi constante (de 16 a 29 ventanas) y ya no informa la posición.
   - Calculé la AUC por persona contando solo pares de filas en el mismo tramo de posición (1, 2, 3, 4–5, 6–10, 11–20 y 21–32):

     | Contraste (atención) | Global | Dentro del mismo tramo de posición |
     |---|---|---|
     | hgb_cont − hgb_c32 | −0,0141 (mejoran 10/41) | +0,0002 (mejoran 20/41) |
     | hgb_c32 − hgb_c1 | +0,0290 | +0,0097 |
     | hgb_cont − hgb_c1 | +0,0149 | +0,0100 |

   - Por tramo, hgb_cont gana en las posiciones 1 y 2 (+0,018 y +0,012), donde ahora ve algo del estímulo anterior, y pierde de la posición 4 en adelante (de −0,004 a −0,015).
   - Esto concuerda con el explicativo del 18-11 y con la fase 3 de la reapertura: en atención, la mejora del historial es el tiempo transcurrido en el estímulo, no el contenido de las ventanas previas.
   - Lectura correcta: **"el historial continuo empeora al HGB en atención" no significa que el contexto largo perjudique, sino que borra la posición, que era lo único útil del historial segmentado.** Lo mismo vale, en menor grado, para las redes: A_cont − A_c32 dentro de cada posición queda entre −0,002 y −0,004 en LSTM, TCN y Transformer, frente a −0,011 a −0,013 en global.

2. **(Moderado, interpretación) El "inferior" de las redes en atención no se debe a la posición.** Dentro del mismo tramo de posición, A_cont − hgb_cont sigue siendo claramente negativo: −0,039 (LSTM), −0,044 (BiLSTM), −0,031 (TCN) y −0,032 (Transformer). Con historiales de unas 24 ventanas, la conclusión de la etapa anterior se mantiene y se refuerza: con esta configuración fija, las redes no aprovechan el orden mejor que un resumen de media y desviación. Que antes recibían historiales cortos ya no explica su desventaja. Sigue vigente la reserva de la auditoría anterior: es una configuración sin búsqueda, frente a un HGB con hojas elegidas por validación.

3. **(Menor, interpretación) El historial continuo mezcla estímulos sin marcar los bordes.**
   - El 92 % a 95 % de los historiales cruza un estímulo. Las redes reciben las ventanas pegadas: el salto de unos 3 s entre estímulos no aparece como entrada, y la posición del Transformer cuenta ventanas, no segundos.
   - El riesgo que declara el protocolo (que el historial codifique el cambio de página y aproveche el patrón por posición) no se materializó como mejora: el contexto continuo no mejoró ningún modelo en atención.
   - En activación, el HGB con historial continuo mejora dentro de cada tramo de posición (+0,038, 28/41), coherente con la fase 3: lo útil en activación es el estado de los últimos segundos, entre estímulos. Es un secundario sin ajustar e inconcluso; no debe presentarse como hallazgo.

4. **(Menor, lectura) Los secundarios usan p sin ajustar.** De 16 pruebas secundarias, `contrastes.csv` rotula 1 como "respaldo", 1 como "efecto relevante", 1 como "nulo concluyente" y 7 como "inferior", todas "(sin ajustar)". Por ejemplo, "nulo concluyente" en gru_cont − gru_c32 de atención tiene p = 0,07. El protocolo las declara descriptivas.

5. **(Informativo) Las AUC de activación siguen siendo bajas** (de 0,55 a 0,59) y muy variables entre particiones. "Inconcluso" no permite afirmar ventaja ni equivalencia.

## Sin problemas

- Las redes y el HGB se evalúan en las mismas filas, con las mismas etiquetas, pesos, preprocesamiento por grupo y particiones, que también coinciden con los de la etapa del 14-12.
- No hay personas de prueba en entrenamiento ni ventanas futuras en la entrada.
- `coverage` se calculó sin usar valores de etiqueta ni predicciones: usa solo cuáles filas tienen etiqueta.
- La familia de Holm y la precedencia de "inferior" sobre "nulo" se aplicaron como estaban registradas.
