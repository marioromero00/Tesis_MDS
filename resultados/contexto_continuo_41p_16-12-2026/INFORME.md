# S1: contexto continuo (16-12-2026)

Seguimiento **dirigido** de `modelos_temporales_41p_14-12-2026`, propuesto después de ver esa etapa y su auditoría. Protocolo registrado antes de correr (`e7f1987`, 16-12 14:52); corrida única (14:52 a 21:44); predicciones en `8d1e6e5`. Auditoría independiente: `AUDITORIA_RESULTADOS.md` (válidos con reservas de interpretación; recálculo con diferencia 0,0, las 24 decisiones coinciden).

## Qué cambia

Solo el historial: todas las ventanas de la misma persona y registro con inicio en [t − 31 s, t], sin reiniciar por segmento, estímulo ni hueco. La mediana de ventanas pasa de 5 a 24 en atención y de 9 a 27 en activación. El historial cruza un borde de estímulo en el 95 % de las filas de atención y en el 92 % de las de activación. Todo lo demás es idéntico a la etapa del 14-12.

## Descriptivos (AUC media por persona, IC 95 %)

| Modelo | Atención | Activación |
|---|---|---|
| HGB con historial continuo | 0,698 [0,681; 0,714] | 0,576 [0,535; 0,617] |
| GRU | 0,662 [0,643; 0,681] | 0,552 [0,509; 0,595] |
| LSTM | 0,661 [0,639; 0,682] | 0,558 [0,515; 0,600] |
| BiLSTM | 0,656 [0,635; 0,677] | 0,556 [0,513; 0,598] |
| TCN | 0,670 [0,651; 0,688] | 0,586 [0,540; 0,632] |
| Transformer | 0,671 [0,654; 0,688] | 0,577 [0,535; 0,617] |

## Contrastes principales (8 pruebas, Holm)

| Contraste | Atención | Mejoran | Decisión | Activación | Mejoran | Decisión |
|---|---|---|---|---|---|---|
| LSTM − HGB continuo | −0,037 [−0,052; −0,024] | 4/41 | inferior | −0,019 [−0,057; +0,022] | 18/41 | inconcluso |
| BiLSTM − HGB continuo | −0,042 [−0,058; −0,027] | 5/41 | inferior | −0,021 [−0,057; +0,016] | 19/41 | inconcluso |
| TCN − HGB continuo | −0,028 [−0,041; −0,016] | 10/41 | inferior | +0,010 [−0,034; +0,056] | 19/41 | inconcluso |
| Transformer − HGB continuo | −0,027 [−0,039; −0,015] | 8/41 | inferior | +0,001 [−0,033; +0,034] | 21/41 | inconcluso |

p Holm ≤ 0,0001 en atención y 1 en activación. En atención el signo es negativo en las 5 particiones y al quitar a cualquier persona.

## Secundarios (p sin ajustar; descriptivos)

| Contraste | Atención | Activación |
|---|---|---|
| HGB continuo − HGB con historial por segmento | −0,014 [−0,021; −0,007] | +0,022 [−0,008; +0,052] |
| HGB continuo − HGB sin historial | +0,015 [+0,008; +0,022] | +0,059 [+0,022; +0,095] |
| GRU continuo − HGB continuo | −0,036 [−0,049; −0,024] | −0,025 [−0,065; +0,018] |
| Cada red continua − la misma red por segmento | entre −0,010 y −0,027 | entre −0,030 y +0,023 |

## Lectura

- **Las redes no mejoran con más historial.** Con historiales de unas 24 ventanas siguen siendo inferiores al HGB en atención e inconclusas en activación. La desventaja en atención ya no se puede atribuir a secuencias cortas.
- **En atención, el historial continuo empeora a todos los modelos porque borra la posición en la página.** Con el historial que se reiniciaba en cada estímulo, su longitud codificaba cuánto tiempo llevaba la página. La auditoría lo muestra: HGB continuo − HGB por segmento es −0,014 en global, pero +0,0002 si la AUC se calcula solo entre filas del mismo tramo de posición. Coincide con el explicativo del 18-11 y con la fase 3 de la reapertura: en atención, lo que aporta el historial es el tiempo transcurrido en el estímulo.
- **La desventaja de las redes frente al HGB no se explica por la posición.** Dentro de cada tramo de posición sigue entre −0,031 y −0,044 (auditoría).
- **En activación**, el historial continuo deja al HGB algo por encima del historial por segmento (+0,022, positivo en las 5 particiones), pero es un secundario sin ajustar con intervalo que incluye el cero.

## Límites

- Dirigido; las 41 personas ya se consultaron.
- Una configuración por red, sin búsqueda (se aborda en S2).
- Las redes no reciben el salto de unos 3 s entre estímulos ni la hora; la posición del Transformer cuenta ventanas, no segundos.
- Los secundarios se deciden con p sin ajustar.
