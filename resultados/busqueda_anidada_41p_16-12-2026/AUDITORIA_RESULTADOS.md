# Auditoría independiente de resultados: S2, búsqueda anidada de hiperparámetros (16-12-2026)

La hizo un agente independiente el 17-12-2026, con código propio. No usó `report()`, no reentrenó ningún modelo y no modificó archivos del repositorio, salvo este. Sus scripts quedaron fuera del repositorio, en `/tmp/audit_s2/`.

**Veredicto: resultados válidos, con reservas de interpretación.** El registro es anterior a la corrida y a los resultados de S1. El anidamiento es correcto y las cifras y decisiones se reproducen exactamente. La reserva principal es que el "inferior" del Transformer en atención se alcanza sin significancia ajustada (p Holm = 0,24). También pesa que en activación la selección interna es muy ruidosa.

| Punto | Resultado |
|---|---|
| 1. Registro y cronología | OK |
| 2. Integridad del anidamiento y regla de selección | OK. La regla de desempate solo se pudo verificar en el código (ver hallazgo 4) |
| 3. Archivos de predicción | OK |
| 4. Recálculo de AUC, contrastes, IC, p, Holm y decisiones | OK (diferencia 0,0) |
| 5. Robustez | Atención estable salvo el Transformer. Activación inestable |
| 6. Riesgos de interpretación | Reservas (hallazgos 1 a 3 y 5 a 7) |

## 1. Registro y cronología

- `8ea2c971` (16-12 14:56:38 −03) agrega solo `protocolo.json` y `scripts/busqueda_anidada_41p.py`. `created_utc` es 17:56:38 UTC, es decir, 14:56:38 −03.
- Las predicciones de S1 llegaron en `8d1e6e52` (16-12 21:45:42). S1 terminó a las 21:44 según su log. Las predicciones de S2 llegaron en `03d7de62` (17-12 00:43:03). Los tres commits están en `origin/main`.
- El protocolo y el script actuales son byte a byte iguales a los de `8ea2c97`. Los 17 sha256 de `inputs` coinciden con los archivos actuales, y `run()` aborta si alguno difiere.
- S2 empezó al terminar S1: el primer grupo se cerró a las 21:47 y el último a las 00:42. Hay 14 procesos con un log de 8 líneas cada uno, sin repeticiones, más un `FIN_S2`. `assert not dest.exists()` impide sobrescribir. Que S2 arrancara cuando ya existían los resultados de S1 no importa, porque el diseño estaba congelado por hash desde las 14:56.
- La bitácora declara una prueba de humo previa al registro. Se hizo en una carpeta temporal, con una configuración, una época, un grupo y la tarea de activación, sin calcular métricas, y después se borró. No se puede verificar porque se borró. Por su alcance declarado, no permite elegir el diseño mirando el desempeño. Es un hecho informativo y no invalida nada.

## 2. Integridad del anidamiento

- `folds` es idéntico a `folds_rep['1101']` de `resultados/reapertura_41p_22-11-2026/protocolo.json`.
- `inner_people` se reproduce exactamente con `default_rng(20261216 + k)` sobre las personas de entrenamiento. En los 8 grupos las 5 personas internas son disjuntas del grupo externo.
- Preprocesamiento interno: `R.fold_setup(T, test + inner)` ajusta la imputación y la escala solo con las filas etiquetadas de entrenamiento interno. Hay un assert que comprueba que no contengan personas internas ni externas. Los pesos `V3.weights` se calculan sobre esas mismas filas. Las secuencias y el historial de 32 ventanas son los mismos de la etapa del 14-12: misma persona, mismo registro, mismo segmento y mismo estímulo, y solo pasado.
- El grupo externo no interviene en la elección. En el código, `scores` se calcula solo con `val_in`. El reentrenamiento usa la configuración elegida con todas las personas de entrenamiento y predice el grupo externo una sola vez.
- La grilla coincide con el protocolo:
  - redes: dropout {0,1; 0,3} × lr {0,001; 0,0003} × épocas {4, …, 24}, con semilla 1 en la búsqueda y semillas 1, 2 y 3 promediadas en el reentrenamiento;
  - HGB: hojas {7, 15, 31} × learning rate {0,05; 0,1}.

  El dropout sí se aplica: `M.Net` lee `NET['dropout']` al construirse.
- Señales prohibidas: `V3.Task` tiene un assert que excluye mirada y pupila en atención y GSR en activación. Las tareas y las columnas son las mismas de la etapa del 14-12, que ya fueron auditadas.
- Las elecciones en `eleccion_*.jsonl` son 14 archivos × 8 grupos (0 a 7). Cada una pertenece a la grilla y coincide con la línea correspondiente del log.
- **Control de reproducción.** En 3 casos la búsqueda eligió exactamente la configuración fija de la etapa del 14-12:
  - atención, `hgb_c32`, grupo 2 (7 hojas, lr 0,05): diferencia máxima de probabilidad 0,0;
  - atención, `tcn`, grupo 6: 3e-8;
  - activación, `lstm`, grupo 7: 3e-8.

  Las predicciones coinciden con las de la etapa del 14-12 en esas filas, lo que confirma que la tubería es la misma.

Distribución de las configuraciones elegidas (8 grupos × 5 redes = 40 elecciones por tarea):

| Tarea | Épocas (4/8/12/16/20/24) | Dropout 0,1/0,3 | lr 0,001/0,0003 | Configuración fija (0,3; 0,001; 12) |
|---|---|---|---|---|
| atención | 20/15/3/1/0/1 | 21/19 | 21/19 | 1/40 |
| activación | 13/8/7/5/7/0 | 17/23 | 21/19 | 1/40 |

HGB (hojas, lr), número de grupos:

| Tarea | Modelo | Elecciones |
|---|---|---|
| atención | hgb_c32 | (31; 0,05) ×5, (7; 0,1) ×2, (7; 0,05) ×1 |
| atención | hgb_c1 | (15; 0,05) ×5, (31; 0,05) ×2, (7; 0,1) ×1 |
| activación | hgb_c32 | (31; 0,05) ×3, (7; 0,05) ×2, (7; 0,1) ×2, (31; 0,1) ×1 |
| activación | hgb_c1 | (7; 0,05) ×4, (15; 0,05) ×2, (31; 0,05) ×1, (31; 0,1) ×1 |

En atención las redes prefieren entrenamientos cortos: 35 de 40 elecciones son de 4 u 8 épocas. En cada modelo de red se eligieron entre 5 y 7 configuraciones distintas en 8 grupos, así que la elección cambia casi en cada grupo.

## 3. Archivos de predicción

En los 14 archivos se cumple lo siguiente:

- hay 41 personas, cada una en el grupo que indica el protocolo, y la columna `fold` coincide;
- hay 22.176 filas en atención y 11.796 en activación;
- `source_row` es único, y `source_row`, `participant` e `y` son idénticos fila a fila a los de `pred_*_1101.csv.gz` de la etapa del 14-12;
- no hay NaN y las probabilidades están entre 0 y 1;
- las 41 personas tienen ambas clases.

## 4. Recálculo

Recalculé todo con código propio:

- AUC por persona;
- IC bootstrap por persona: 20.000 remuestreos, semilla 20261029, percentiles 95 % y 90 %;
- inversión de signos bilateral: 200.000 permutaciones, semilla 20261116;
- Holm sobre las 8 pruebas principales;
- regla de decisión registrada, con "inferior" antes que "nulo" y secundarios con p sin ajustar.

La diferencia máxima con `contrastes.csv` (24 filas) y con `descriptivos.csv` (26 filas) es 0,0 en delta, IC95, IC90, p, p Holm y AUC. Las 24 decisiones, `improved` y `people` (41) coinciden.

| Tarea | Contraste principal | Delta | IC95 | p | p Holm | Mejoran | Decisión |
|---|---|---|---|---|---|---|---|
| atención | lstm_anid − hgb_c32_anid | −0,0372 | [−0,0578; −0,0208] | < 1e-4 | < 1e-4 | 9/41 | inferior |
| atención | bilstm_anid − hgb_c32_anid | −0,0339 | [−0,0552; −0,0165] | < 1e-4 | 0,0002 | 8/41 | inferior |
| atención | tcn_anid − hgb_c32_anid | −0,0258 | [−0,0382; −0,0148] | < 1e-4 | 0,0001 | 9/41 | inferior |
| atención | transformer_anid − hgb_c32_anid | −0,0114 | [−0,0228; −0,0010] | 0,048 | **0,24** | 16/41 | inferior* |
| activación | lstm_anid − hgb_c32_anid | +0,0042 | [−0,0509; +0,0605] | 0,89 | 1 | 24/41 | inconcluso |
| activación | bilstm_anid − hgb_c32_anid | +0,0137 | [−0,0330; +0,0598] | 0,57 | 1 | 23/41 | inconcluso |
| activación | tcn_anid − hgb_c32_anid | +0,0074 | [−0,0276; +0,0419] | 0,69 | 1 | 18/41 | inconcluso |
| activación | transformer_anid − hgb_c32_anid | +0,0114 | [−0,0314; +0,0551] | 0,61 | 1 | 22/41 | inconcluso |

\* Este "inferior" es correcto según la regla registrada: "inferior" exige solo IC95 superior < 0, sin p Holm. Pero se alcanza con p Holm = 0,24 y con un IC95 que excluye el 0 por apenas 0,001. Es la única fila principal en esa situación.

Secundarios (p sin ajustar, descriptivos):

- `hgb_c32_anid − hgb_c32 fijo`: −0,0007 en atención y −0,0022 en activación, ambos "nulo concluyente". La búsqueda no mueve al HGB.
- Redes con búsqueda frente a redes fijas, en atención:
  - GRU: +0,009, "respaldo";
  - Transformer: +0,012 [0,006; 0,018], p = 0,0003, 31/41 personas, "respaldo";
  - LSTM, BiLSTM y TCN: "nulo concluyente".
- Redes con búsqueda frente a redes fijas, en activación: los cinco deltas son negativos, de −0,003 a −0,023, todos "inconcluso". El IC90 de la BiLSTM es [−0,044; −0,003].
- `hgb_c32_anid − hgb_c1_anid`: +0,024 en atención ("respaldo") y +0,033 en activación ("inconcluso", p = 0,07).

## 5. Robustez

- **t pareada y Wilcoxon**:
  - en atención, para LSTM, BiLSTM y TCN, p ≤ 0,002;
  - en atención, para el Transformer, p = 0,052 con la t y p = 0,038 con Wilcoxon, ambos sin ajustar;
  - en activación, p entre 0,45 y 0,97.
- **Dejar fuera a una persona** (signo del delta principal):
  - atención: siempre negativo. LSTM entre −0,039 y −0,030, BiLSTM entre −0,036 y −0,027, TCN entre −0,027 y −0,023, Transformer entre −0,0135 y −0,0081;
  - activación: positivo en BiLSTM, TCN y Transformer (mínimos +0,004, +0,001 y +0,002). La LSTM cambia de signo (−0,010 a +0,013).
- **Ruido de la selección interna.** `eleccion_*.jsonl` guarda solo la configuración ganadora y su AUC interna, no las demás candidatas. No se puede comparar la AUC interna de la elegida con la de las otras sin reentrenar. Con lo disponible:
  - Atención: la AUC interna de la elegida supera a la AUC externa del mismo grupo en +0,001 a +0,012 en promedio, según el modelo (en el Transformer −0,004). El optimismo es pequeño.
  - Activación: el optimismo es de +0,030 a +0,034 en los HGB (6 candidatos) y de +0,054 a +0,091 en las redes (24 candidatos). Por ejemplo, la GRU tiene AUC interna media de 0,653 y externa de 0,562. Es la maldición del ganador de una grilla de 24 candidatos evaluada en 5 personas con poca señal.
  - La correlación de Spearman entre AUC interna y externa por grupo es casi nula o negativa en todos los modelos (−0,76 a +0,07). Las personas difieren, así que solo es indicativo.
  - Todo esto concuerda con el hecho de que, en activación, las redes con búsqueda quedaron por debajo de sus versiones fijas.

## 6. Hallazgos, de mayor a menor severidad

1. **(Moderado, interpretación) El "inferior" del Transformer en atención es frágil.** Cumple la regla registrada (IC95 superior = −0,0010 < 0), pero:
   - su p Holm es 0,24;
   - su p sin ajustar es 0,048;
   - solo 16 de 41 personas mejoran.

   La regla permite declarar "inferior" sin pasar Holm, a diferencia de "respaldo". Debe informarse como "inferior según la regla registrada, sin significancia ajustada". El IC90 [−0,021; −0,003] casi cae dentro del margen de ±0,02. En la práctica, el Transformer con búsqueda queda cerca del HGB y no claramente por debajo. En la partición 1101 con configuración fija la diferencia era −0,024. Las otras tres arquitecturas sí son inferiores con p Holm ≤ 0,0002.
2. **(Moderado) La selección interna es ruidosa, sobre todo en activación.**
   - Se eligieron 5 a 7 configuraciones distintas en 8 grupos.
   - El optimismo de la AUC interna llega a 0,09.
   - En activación las redes con búsqueda quedan por debajo de las fijas (BiLSTM −0,023).

   Los resultados "con búsqueda" de activación no deben leerse como el techo de las redes. Lo que muestran es que 5 personas internas no bastan para elegir bien con esta señal. El protocolo lo anticipa en `limits`.
3. **(Moderado, interpretación favorable a la conclusión) La búsqueda no explica la desventaja de las redes en atención.**
   - El HGB con búsqueda es igual al fijo (nulo concluyente).
   - LSTM, BiLSTM y TCN no cambian con la búsqueda (nulos) y siguen inferiores, con deltas de −0,026 a −0,037.

   Esto responde a la reserva 2 de la auditoría del 14-12 para esas tres arquitecturas. La excepción es el Transformer, que sí mejora con la búsqueda (+0,012, p = 0,0003 sin ajustar).
4. **(Menor, trazabilidad) Las elecciones no guardan la grilla completa.** `eleccion_*.jsonl` registra solo la ganadora y su AUC. La regla "AUC media máxima; empate → primera de la grilla" se verificó en el código: `max` sobre (AUC, −orden). No se pudo verificar con datos sin reentrenar. Los 3 casos que coinciden con la configuración fija reproducen exactamente la etapa del 14-12, lo que respalda la tubería, no la elección.
5. **(Menor) Hay una sola partición.** S2 usa solo la 1101, mientras que la etapa del 14-12 promedió 5 particiones. En activación, la auditoría del 14-12 mostró que el signo cambia entre particiones. Los "inconcluso" de activación, con IC95 de unos ±0,05, no permiten afirmar ventaja ni equivalencia.
6. **(Menor) Las decisiones de los secundarios usan p sin ajustar.** Hay 3 "respaldo (sin ajustar)" en atención: GRU con búsqueda frente a fija, Transformer con búsqueda frente a fijo y `hgb_c32_anid − hgb_c1_anid`. Son descriptivos. El del Transformer, con p = 0,0003, sobreviviría a Holm sobre los 16 secundarios.
7. **(Menor) Hay multiplicidad entre seguimientos.** S1, S2 y S3 son análisis dirigidos, cada uno con su propia familia de Holm. No hay corrección global entre etapas, así que conviene presentarlos como seguimientos y no como confirmaciones independientes.
8. **(Informativo) Hubo una prueba de humo previa al registro.** Está declarada, no se puede verificar porque se borró y, por su alcance, no permitió ver el desempeño.
9. **(Informativo) La búsqueda y el reentrenamiento difieren un poco.** La búsqueda usa una semilla y unas 31 personas. El reentrenamiento promedia 3 semillas con unas 36 personas y el mismo número de épocas, así que da más pasos de gradiente. Es habitual y no sesga a favor de ningún modelo en particular.

## Sin problemas

- El protocolo y el script se registraron antes de la corrida y antes de existir los resultados de S1, y no cambiaron después.
- Las personas de validación interna nunca están en el grupo externo. El preprocesamiento interno se ajusta solo con el entrenamiento interno. El grupo externo no interviene en la elección.
- Las filas, etiquetas, personas y grupos son idénticos a los de la partición 1101 de la etapa del 14-12, lo que permite los contrastes pareados con los modelos fijos.
- Las cifras, el Holm sobre 8 y las decisiones se reproducen exactamente.
