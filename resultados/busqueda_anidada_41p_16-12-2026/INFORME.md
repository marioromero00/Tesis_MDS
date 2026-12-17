# S2: búsqueda anidada de hiperparámetros (16-12-2026)

Seguimiento **dirigido** de `modelos_temporales_41p_14-12-2026`. Protocolo registrado antes de correr y antes de los resultados de S1 (`8ea2c97`, 16-12 14:56); corrida única (21:47 a 00:42); predicciones en `03d7de6`. Auditoría independiente: `AUDITORIA_RESULTADOS.md` (válidos con reservas; recálculo con diferencia 0,0; anidamiento correcto).

## Diseño

Partición 1101 (8 grupos por persona). En cada grupo externo, 5 personas de entrenamiento forman la validación interna. Las redes eligen dropout {0,1; 0,3} × lr {0,001; 0,0003} × épocas {4, …, 24}; los HGB eligen hojas {7, 15, 31} × learning rate {0,05; 0,1}. Luego se reentrena con todas las personas de entrenamiento del grupo. Las personas evaluadas nunca participan en la elección.

## Descriptivos (AUC media por persona, partición 1101)

| Modelo | Atención, con búsqueda | Atención, fijo | Activación, con búsqueda | Activación, fijo |
|---|---|---|---|---|
| HGB sin historial | 0,687 | — | 0,521 | — |
| HGB con historial | 0,711 | 0,712 | 0,554 | 0,556 |
| GRU | 0,680 | 0,671 | 0,562 | 0,564 |
| LSTM | 0,674 | 0,672 | 0,558 | 0,571 |
| BiLSTM | 0,677 | 0,682 | 0,567 | 0,590 |
| TCN | 0,685 | 0,681 | 0,561 | 0,571 |
| Transformer | 0,699 | 0,687 | 0,565 | 0,577 |

## Contrastes principales (8 pruebas, Holm): red con búsqueda − HGB con historial con búsqueda

| Arquitectura | Atención | Mejoran | p Holm | Decisión | Activación | p Holm | Decisión |
|---|---|---|---|---|---|---|---|
| LSTM | −0,037 [−0,058; −0,021] | 9/41 | 0,0000 | inferior | +0,004 [−0,051; +0,060] | 1 | inconcluso |
| BiLSTM | −0,034 [−0,055; −0,017] | 8/41 | 0,0002 | inferior | +0,014 [−0,033; +0,060] | 1 | inconcluso |
| TCN | −0,026 [−0,038; −0,015] | 9/41 | 0,0001 | inferior | +0,007 [−0,028; +0,042] | 1 | inconcluso |
| Transformer | −0,011 [−0,023; −0,001] | 16/41 | 0,24 | inferior* | +0,011 [−0,031; +0,055] | 1 | inconcluso |

\* "Inferior según la regla registrada, sin significancia ajustada": la regla de inferioridad solo exige IC 95 % superior < 0 y no exige Holm (particularidad ya documentada de las reglas del cierre). Debe informarse así.

## Secundarios (p sin ajustar; descriptivos)

- HGB con historial, búsqueda − fijo: atención −0,001 [−0,004; +0,003]; activación −0,002 [−0,019; +0,013].
- Transformer, búsqueda − fijo: atención +0,012 [+0,006; +0,018] (31/41); GRU +0,009 [+0,002; +0,015]; LSTM, BiLSTM y TCN entre −0,005 y +0,004.
- En activación todas las redes con búsqueda quedan por debajo de su versión fija (−0,003 a −0,023), con intervalos que incluyen el cero.

## Lectura

- **La búsqueda no explica la ventaja del HGB en atención.** El HGB con búsqueda rinde lo mismo que el fijo; LSTM, BiLSTM y TCN no cambian y siguen inferiores. Esto responde, para esas tres arquitecturas, a la reserva de la auditoría del 14-12 sobre la falta de búsqueda.
- **El Transformer sí mejora con búsqueda** y queda cerca del HGB (−0,011, sin significancia ajustada). Es la única arquitectura cuya distancia al HGB depende de la configuración.
- **En activación la selección interna es ruidosa**: el optimismo interno de las redes es de 0,054 a 0,091 y las versiones con búsqueda rinden algo menos que las fijas. Estos números no son el techo de las redes en activación.

## Límites

- Dirigido; las 41 personas ya se consultaron; una sola partición.
- Validación interna de 5 personas y una semilla en la búsqueda (unas 31 personas), reentrenamiento con 3 semillas (unas 36 personas).
- No se guardó la AUC interna de las candidatas no elegidas.
- Prueba de humo previa al registro, declarada en la bitácora (sin métricas).
- S1, S2 y S3 tienen cada uno su Holm; no hay corrección global entre seguimientos.
