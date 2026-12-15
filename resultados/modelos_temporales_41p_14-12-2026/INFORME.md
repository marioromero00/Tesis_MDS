# Modelos temporales con 41 personas (14-12-2026)

Protocolo registrado antes de correr (`protocolo.json`, commit `71ce487`, 14-12-2026 18:46), aprobado por Mario con las recomendaciones del borrador (`documentacion/Borrador_Protocolo_Modelos_Temporales_14-12-2026.md`). Corrida única: 14-12 18:46 a 15-12 00:53. Predicciones en el commit `0c2fef3`. Auditoría independiente: `AUDITORIA_RESULTADOS.md` (resultados válidos, con reservas de interpretación; recálculo con diferencia 0,0 y las 26 decisiones coinciden).

## Pregunta

¿Un modelo temporal que recibe la secuencia ordenada del historial reciente (hasta 32 ventanas) detecta mejor que el modelo estático comparable, el HGB que recibe la ventana actual más la media y la desviación de ese mismo historial? Arquitecturas del objetivo específico: LSTM, BiLSTM, TCN y Transformer. Mismo diseño del cierre: 41 personas, etiquetas congeladas (atención con la etiqueta original del *Modelo Profesor* con PCA; activación con GSR V2), las 5 particiones de la reapertura y AUC por persona promediada sobre las 5.

## Control de reproducción

`hgb_c32 − hgb_c1` reproduce exactamente P1 de la reapertura: atención +0,0290 [+0,0212; +0,0368]; activación +0,0364 [+0,0103; +0,0647]. Las probabilidades del HGB son idénticas a las de la reapertura.

## Descriptivos (AUC media por persona, IC 95 %)

| Modelo | Atención | Activación |
|---|---|---|
| HGB sin historial (`hgb_c1`) | 0,683 [0,666; 0,699] | 0,518 [0,491; 0,545] |
| HGB con historial (`hgb_c32`) | 0,712 [0,695; 0,728] | 0,554 [0,523; 0,586] |
| GRU | 0,672 [0,651; 0,692] | 0,566 [0,526; 0,605] |
| LSTM | 0,672 [0,649; 0,692] | 0,571 [0,529; 0,613] |
| BiLSTM | 0,683 [0,663; 0,703] | 0,586 [0,545; 0,626] |
| TCN | 0,683 [0,664; 0,702] | 0,562 [0,525; 0,599] |
| Transformer | 0,685 [0,666; 0,703] | 0,582 [0,541; 0,622] |

## Contrastes principales (8 pruebas, Holm)

| Contraste | Atención | Mejoran | Decisión | Activación | Mejoran | Decisión |
|---|---|---|---|---|---|---|
| LSTM − HGB con historial | −0,040 [−0,057; −0,027] | 2/41 | inferior | +0,017 [−0,020; +0,057] | 21/41 | inconcluso |
| BiLSTM − HGB con historial | −0,029 [−0,042; −0,017] | 9/41 | inferior | +0,031 [−0,003; +0,068] | 28/41 | inconcluso |
| TCN − HGB con historial | −0,029 [−0,040; −0,019] | 8/41 | inferior | +0,008 [−0,026; +0,044] | 23/41 | inconcluso |
| Transformer − HGB con historial | −0,027 [−0,038; −0,018] | 6/41 | inferior | +0,028 [−0,003; +0,060] | 24/41 | inconcluso |

p Holm: atención < 0,0001 en las cuatro; activación entre 0,38 y 0,80. En atención el signo es negativo en las 5 particiones y se mantiene al quitar a cualquier persona; en activación el signo cambia entre particiones (auditoría).

## Contrastes secundarios (p sin ajustar; descriptivos, no confirmatorios)

| Contraste | Atención | Activación |
|---|---|---|
| LSTM − HGB sin historial | −0,011 [−0,028; +0,003] | +0,054 [+0,011; +0,097] |
| BiLSTM − HGB sin historial | +0,000 [−0,014; +0,013] | +0,068 [+0,026; +0,111] |
| TCN − HGB sin historial | +0,000 [−0,012; +0,012] | +0,045 [+0,006; +0,084] |
| Transformer − HGB sin historial | +0,002 [−0,010; +0,014] | +0,064 [+0,026; +0,103] |
| LSTM − GRU | −0,000 [−0,006; +0,005] | +0,005 [−0,007; +0,018] |
| BiLSTM − GRU | +0,011 [+0,005; +0,018] | +0,020 [+0,003; +0,037] |
| TCN − GRU | +0,011 [+0,004; +0,019] | −0,004 [−0,026; +0,020] |
| Transformer − GRU | +0,013 [+0,003; +0,023] | +0,016 [−0,012; +0,042] |

`contrastes.csv` rotula los secundarios con las mismas reglas aplicadas a la p sin ajustar; esas etiquetas ("respaldo", "efecto relevante", "nulo concluyente") no son decisiones confirmatorias.

## Lectura

- **Atención.** Las cuatro arquitecturas temporales son inferiores al HGB con historial, según la regla registrada. Quedan al nivel del HGB sin historial (diferencias de 0,000 a 0,002 en BiLSTM, TCN y Transformer). En esta configuración, las redes no aprovechan el historial que el HGB sí aprovecha cuando lo recibe resumido. Es el mismo patrón que la GRU del cierre.
- **Activación.** Inconcluso frente al HGB con historial: diferencias positivas, con intervalos que incluyen el cero y signo inestable entre particiones. Frente al HGB sin historial las redes quedan por encima (secundario sin ajustar). La señal es baja en todos los modelos (AUC de 0,52 a 0,59).
- **Hipótesis.** Con las cuatro arquitecturas del objetivo, los modelos temporales no superan al modelo estático comparable. En atención rinden peor; en activación no se puede afirmar ni ventaja ni equivalencia.

## Límites

- **Contexto efectivo corto (no declarado en el protocolo; señalado por la auditoría y verificado).** El historial se reinicia en cada cambio de segmento o hueco. En atención, solo el 0,8 % de las filas etiquetadas tiene 32 ventanas, el 53 % tiene 5 o menos (mediana 5, media 7,8). En activación: 1,6 % con 32, mediana 9, media 12,6. El HGB usa los mismos índices, así que la comparación es pareja, pero "32 ventanas" es el máximo y no el caso típico.
- Una configuración por arquitectura, sin búsqueda ni detención temprana; las hojas del HGB se eligieron con 25 personas (entre 7 y 15). El sesgo favorece al HGB. "Inferior" vale para esta configuración, no para las arquitecturas en general.
- Las redes reciben las mismas variables por ventana que el HGB, no la señal cruda.
- Las 41 personas ya se consultaron: no es una confirmación independiente.
- Los hashes del protocolo no cubren las dependencias importadas (p. ej. `temporales_core.py`); ninguna cambió después del 01-11-2026.
- En atención, parte de lo que detecta el EEG es conducta ocular (limpieza ocular, 23-11-2026); vale también aquí.
- Siguen abiertas las decisiones 2 (margen), 4 (etiqueta de atención) y 6 (normalización) de la minuta.
