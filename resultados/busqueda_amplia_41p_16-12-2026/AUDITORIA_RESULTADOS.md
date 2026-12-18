# Auditoría independiente de resultados: S3, búsqueda amplia anidada con 41 personas (18-12-2026)

La hizo un agente independiente el 18-12-2026, con código propio. No usó `report()`, no reentrenó la etapa y no modificó archivos del repositorio, salvo este informe. No ajustó ningún modelo: todo se calculó sobre las predicciones y elecciones guardadas. Sus scripts quedaron fuera del repositorio, en `/tmp/audit_s3/`: `a1.py` (registro, archivos, elecciones), `a2.py` (recálculo y robustez), `a3_pos.py` (posición y cruces de borde), `a4_strat.py` (AUC dentro de tramos de posición) y `a5.py` (variables de borde en la posición 1).

**Veredicto: resultados válidos, con reservas de interpretación.** La cronología, el anidamiento, la integridad de las predicciones, las cifras y las decisiones se reproducen exactamente. El incidente de lanzamiento no dejó rastro en los archivos. La ganancia de s3 en atención no es información de posición: sobrevive dentro de los tramos de posición, e incluso crece. Pero se concentra casi entera en los 1 a 3 primeros segundos de cada página, donde R4 ve el final de la página anterior (hallazgo 1).

| Punto | Resultado |
|---|---|
| 1. Registro y hashes | OK |
| 1b. Incidente de lanzamiento (bitácora 17-12) | OK: cada (tarea, partición, grupo) existe una sola vez; sin `fallos.log` |
| 2. Anidamiento, señales prohibidas y elección | OK (80/80 elecciones coherentes con `inner_scores`) |
| 3. Archivos de predicciones | OK |
| 4. Recálculo de AUC, contrastes, IC, p, Holm y decisiones | OK (diferencia 0,0) |
| 5. Robustez por partición y dejando fuera a una persona | OK en ambas tareas |
| 6. Posición en la página y optimismo interno | Reservas (hallazgos 1 a 4) |

## 1. Registro y cronología

- `24bcd8a5` (16-12 17:27:19 −03) agrega `protocolo.json` y `scripts/busqueda_amplia_41p.py`. `created_utc` es 20:27:18 UTC, la misma hora. `ab2bbe2b` (18-12 15:51 −03) agrega los resultados. El protocolo no cambió entre ambos commits.
- El registro es anterior a los resultados de S1 (`8d1e6e52`, 16-12 21:45) y de S2 (`03d7de62`, 17-12 00:43), como declara el protocolo.
- Los 26 sha256 de `inputs` coinciden con los archivos actuales: scripts importados, las 10 predicciones del 14-12, los datos, la partición, las etiquetas y el profesor.
- `run()` exige que los hashes coincidan y `assert not dest.exists()` impide sobrescribir.

**Incidente del 17-12.**
- Hay exactamente 80 `pred_*.csv.gz` y 80 `eleccion_*.json`, uno por cada (tarea, partición 1101 a 1105, grupo 0 a 7). Por construcción, el nombre del archivo es único, y `assert not dest.exists()` habría hecho fallar un segundo intento.
- No hay `fallos.log` ni archivos temporales.
- Cada log de corrida tiene 40 líneas, sin claves repetidas. `lanzador.log` dice `FIN_S3`.
- El archivo más antiguo es de 17-12 08:15:13 (`eleccion_atencion_1102_0.json`) y el más reciente, de 18-12 15:48:30. Todos son posteriores al relanzamiento de las 00:45, lo que concuerda con la bitácora: los procesos detenidos no escribieron predicciones.
- Los 168 archivos de la carpeta están en git, sin cambios pendientes.

## 2. Anidamiento y elección

- **Grupos internos.** En cada uno de los 40 grupos externos, la unión de los 3 grupos internos del protocolo es exactamente el conjunto de personas de entrenamiento externo. Los grupos internos son disjuntos y no contienen personas de prueba. `run()` los lee del protocolo, no los recalcula.
- **Preprocesamiento interno.** Usa `R.fold_setup(T, test + g)`: imputación y escala se ajustan solo con las filas etiquetadas de las personas que no son de prueba externa ni del grupo interno. Una aserción lo comprueba. El puntaje interno usa solo las filas de entrenamiento externo (`train_rows`). El reajuste final usa `R.fold_setup(T, test)`.
- **Señales prohibidas.** `V3.Task` verifica que no se usen: atención trabaja con 360 columnas y activación con 367, sin solapamiento con `FORBIDDEN`. Las 4 representaciones son derivaciones de esas mismas columnas.
- **Historial.** R4 usa `C.continuous_indices`, que ya fue auditado en S1: solo ventanas pasadas de la misma persona.
- **Elección.** Recalculé la elección desde `inner_scores`:
  - en las 10 elecciones de candidato individual, el elegido es el primero del ranking y `inner_score` es igual al máximo;
  - en las 70 de ensamble, `inner_score` supera estrictamente al mejor individual y los miembros son exactamente los 3 o 5 primeros del ranking, con desempate por orden de lista.
  - El puntaje de los ensambles no elegidos no se guardó, así que no puedo verificar la preferencia entre el ensamble de 3 y el de 5.
- **Qué se eligió.**

| Tarea | Elecciones | Representación de los miembros | Modelos |
|---|---|---|---|
| atención | ensamble de 5: 33; ensamble de 3: 7 | R4: 166 de 186; R2: 14; R3: 6 | solo HGB (186/186) |
| activación | ensamble de 3: 23; ensamble de 5: 7; individual: 10 | R4: 98 de 114; R2: 9; R3: 6; R1: 1 | HGB 72, ExtraTrees 33, logística 9 |

  En atención, el mejor candidato individual fue siempre un HGB sobre R4, con learning rate 0,05 (40/40). En activación, el más frecuente fue ExtraTrees sobre R4 (21/40).

## 3. Archivos de predicciones

En las 10 combinaciones de tarea y partición:

- cada grupo contiene exactamente las personas de `folds_rep`;
- `strategy` vale `s3`, y `seed` y `fold` son correctos;
- no hay NaN y todas las probabilidades están entre 0 y 1;
- cada `source_row` aparece una sola vez;
- hay 22.176 filas por partición en atención y 11.796 en activación;
- las filas, la persona, la etiqueta y el grupo son idénticos a los de las predicciones del 14-12;
- las 41 personas tienen ambas clases en cada combinación.

## 4. Recálculo

El recálculo siguió el protocolo:

- AUC por persona en cada partición, promediada sobre las 5;
- bootstrap por persona (20.000 remuestreos, semilla 20261029);
- inversión de signos bilateral (200.000, semilla 20261116);
- Holm sobre las 2 pruebas principales.

La diferencia máxima con `contrastes.csv`, `descriptivos.csv` y `auc_por_persona_*.csv` es 0,0 en delta, IC95, IC90, p, p Holm, AUC, balanced accuracy y AUC por persona. Las 14 decisiones, `improved` y el número de personas coinciden.

| Tarea | Contraste principal | Delta | IC95 | p Holm | Mejoran | Decisión |
|---|---|---|---|---|---|---|
| atención | s3 − hgb_c32 | +0,0147 | [+0,0095; +0,0200] | < 0,0001 | 31/41 | respaldo |
| activación | s3 − hgb_c32 | +0,0255 | [+0,0037; +0,0480] | 0,030 | 29/41 | respaldo |

Ninguno de los dos llega a "efecto relevante", porque el IC95 inferior no supera 0,02.

## 5. Robustez

| Tarea | Delta por partición (1101 a 1105) | Negativas | Dejando fuera a una persona (mín a máx) |
|---|---|---|---|
| atención | +0,0148, +0,0127, +0,0162, +0,0157, +0,0142 | 0/5 | +0,0139 a +0,0155 |
| activación | +0,0104, +0,0279, +0,0303, +0,0225, +0,0365 | 0/5 | +0,0204 a +0,0296 |

## 6. Hallazgos, de mayor a menor severidad

### 1. (Moderado, interpretación) En atención, la ganancia no es posición, pero se concentra al inicio de cada página

Repetí el método de la auditoría de S1. Calculé la AUC por persona contando solo pares de filas en el mismo tramo de posición en el estímulo (`R.stimulus_position`). Usé los tramos de S1 (1, 2, 3, 4–5, 6–10, 11–20 y 21–32), la posición exacta (1 a 32) y los tramos de S1 cruzados con si R4 cruza un borde a 5 y a 10 s.

| Contraste (atención) | Global | Tramos de S1 | Posición exacta | Tramo × cruce |
|---|---|---|---|---|
| **s3 − hgb_c32** | **+0,0147** (31/41) | **+0,0192** [+0,013; +0,026] (34/41) | **+0,0368** [+0,027; +0,047] (38/41) | +0,0176 (31/41) |
| hgb_c32 − hgb_c1 | +0,0290 | +0,0097 | +0,0172 | +0,0093 |
| s3 − hgb_cont (S1) | +0,0288 | +0,0189 | +0,0296 | +0,0203 |
| hgb_cont − hgb_c32 (reproduce S1) | −0,0141 | +0,0002 | +0,0072 | −0,0027 |

Los IC son bootstrap por persona y descriptivos.

- **La ganancia no proviene de posición entre tramos.** Al controlar la posición, la AUC de hgb_c32 baja (0,712 global; 0,697 por tramos; 0,695 por posición exacta), porque parte de su ventaja era la posición. La de s3 casi no cambia (0,727; 0,716; 0,732). Por eso el contraste crece dentro de los tramos. La señal de posición sola da una AUC media por persona de 0,572 con esta definición.
- **Pero se concentra en el inicio de la página.** La ganancia por tramo de s3 − hgb_c32 es:

  | Posición | 1 | 2 | 3 | 4–5 | 6–10 | 11–20 | 21–32 |
  |---|---|---|---|---|---|---|---|
  | Ganancia | +0,078 | +0,025 | +0,012 | +0,003 | −0,001 | +0,009 | −0,003 |
  | Filas | 17 % | 11 % | 9 % | 16 % | 24 % | 12 % | 11 % |

  De la posición 4 en adelante, s3 y hgb_c32 quedan prácticamente iguales.
- **Por qué.** En la posición 1, el historial por segmento (R2 y R3) contiene solo la ventana actual, mientras que R4 contiene los últimos segundos de la página anterior. La etiqueta de atención es muy persistente: la etiqueta de la ventana previa la predice con AUC 0,72 en general y 0,63 en la posición 1. Además, en la posición 1 la tasa de positivos (0,51) se parece a la del final de página (0,66 en 21–32) y no a la de las posiciones 2 y 3 (0,37 a 0,38). Así, R4 aprovecha el estado arrastrado desde la página anterior.
- **¿Es legítimo?** Usa solo señales pasadas y permitidas, así que no es fuga. Sin embargo:
  - es un efecto del borde de la página y de la construcción de la etiqueta (ventanas solapadas, puntaje del profesor por ventana), no del contexto largo en general;
  - en la posición 1, variables de borde como el hueco entre estímulos o el número de ventanas en 10 s predicen la etiqueta con AUC de alrededor de 0,57. R4 puede codificarlas de forma indirecta. Es el riesgo que declaró el protocolo, aunque en una forma distinta de la posición.
- **Lectura correcta.** "La búsqueda mejora la atención en +0,015, y la mejora no es información de posición en la página. Casi toda ocurre en los primeros 1 a 3 s de cada página, donde el historial continuo ve el final de la página anterior. Fuera de ese tramo, s3 no supera a hgb_c32." No debe presentarse como una mejora uniforme del modelado temporal.

### 2. (Moderado, interpretación) En activación, la ganancia es la del historial continuo, no la de la búsqueda

- Las filas etiquetadas de activación empiezan en la posición 5, y R4 nunca cruza un borde a 5 s.
- Dentro de los tramos, s3 − hgb_c32 sube a +0,040 (26/41) y se reparte entre las posiciones 4 y 20. No es posición.
- Pero s3 − hgb_cont (S1) es +0,003, IC95 [−0,016; +0,022], en global y dentro de cualquier estratificación.
- Lectura: en activación, toda la ventaja de s3 sobre la referencia registrada es la que ya mostraba hgb_cont en S1 (+0,022 global, secundario inconcluso). La búsqueda de modelos, hiperparámetros y ensambles no agrega nada medible.

### 3. (Menor) Optimismo de la validación interna

| Tarea | Puntaje interno elegido | Mejor individual interno | Externo s3 | Externo hgb_c32 | Interno − externo |
|---|---|---|---|---|---|
| atención | 0,7194 | 0,7119 | 0,7267 | 0,7121 | −0,007 |
| activación | 0,6007 | 0,5950 | 0,5803 | 0,5538 | +0,020 |

Las cifras son medias por grupo externo.

- En atención no hay optimismo: el modelo externo se entrena con unas 36 personas y el interno con unas 24.
- En activación, el puntaje interno sobreestima en 0,02, lo esperable al elegir entre 50 opciones en una tarea ruidosa. El ensamble se puntúa con las mismas predicciones fuera de grupo que sirvieron para ordenar a los candidatos, lo que agrega un sesgo pequeño y declarado.
- s3 supera a hgb_c32 en 38/40 grupos externos en atención y en 28/40 en activación.
- La correlación entre el puntaje interno y el externo por grupo es negativa (−0,83 en atención y −0,36 en activación). Es un artefacto de los conjuntos complementarios: si las personas de prueba son "fáciles", el entrenamiento se queda sin ellas. No indica un problema de elección.

### 4. (Menor, lectura) Otros puntos

- **Secundarios.** Van sin ajustar. Los "efecto relevante" contra las redes en atención comparan una búsqueda amplia con redes de configuración fija; S2 cubre las redes con búsqueda.
- **AUC de la posición sola.** Con la definición de esta auditoría (posición en segundos, por persona, 5 particiones) da 0,572, no 0,598. La cifra 0,598 viene de otra definición, la del explicativo del 18-11. No cambia las conclusiones.
- **Alcance.** Es un seguimiento dirigido sobre 41 personas ya consultadas, como declara el protocolo. "Respaldo" no es confirmación independiente.

## Sin problemas

- Las personas de prueba externas nunca participan en la elección ni en el preprocesamiento interno.
- s3 y la referencia se evalúan en las mismas filas, etiquetas y grupos.
- La familia de Holm y las reglas de decisión se aplicaron como estaban registradas.
- El incidente de lanzamiento no produjo duplicados, sobrescrituras ni grupos faltantes.
