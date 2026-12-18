# S3: búsqueda amplia anidada (16-12-2026)

Seguimiento **dirigido**, a pedido de Mario. Protocolo registrado antes de correr y antes de los resultados de S1 y S2 (`24bcd8a`, 16-12 17:27); corrida única (17-12 00:45 a 18-12 15:50); predicciones en `ab2bbe2`. Auditoría independiente: `AUDITORIA_RESULTADOS.md` (válidos con reservas de interpretación; recálculo con diferencia 0,0; anidamiento correcto; el incidente de lanzamiento del 17-12 no dejó archivos duplicados).

## Diseño

5 particiones × 8 grupos externos. Dentro del entrenamiento de cada grupo, una validación interna de 3 grupos por persona elige entre 48 candidatos (4 representaciones del historial × HGB, regresión logística y ExtraTrees) y los ensambles de los 3 y 5 mejores. Las personas evaluadas nunca participan en la elección. Prueba principal: s3 − hgb_c32 (referencia registrada del 14-12), Holm sobre 2.

## Qué eligió la búsqueda

- Atención: siempre ensambles de HGB (33 de 5 miembros, 7 de 3); 166 de 186 miembros usan R4 (historial continuo de reloj a 5, 10 y 32 s).
- Activación: 10 candidatos individuales y 30 ensambles; 98 de 114 miembros usan R4 (HGB, ExtraTrees y regresión logística).

## Resultados

| | Atención | Activación |
|---|---|---|
| AUC s3 | 0,727 [0,711; 0,742] | 0,580 [0,543; 0,614] |
| AUC hgb_c32 | 0,712 [0,695; 0,728] | 0,554 [0,523; 0,586] |
| **s3 − hgb_c32** | **+0,015 [+0,010; +0,020]** | **+0,026 [+0,004; +0,048]** |
| Mejoran | 31/41 | 29/41 |
| p Holm | < 0,0001 | 0,030 |
| Decisión | **respaldo** | **respaldo** |

Ninguna llega a "efecto relevante" (IC 95 % inferior > 0,02). Positivo en las 5 particiones de ambas tareas; al dejar fuera a una persona va de +0,014 a +0,016 en atención y de +0,020 a +0,030 en activación.

Secundarios (sin ajustar): s3 − hgb_c1 +0,044 [+0,036; +0,053] en atención y +0,062 [+0,028; +0,095] en activación; s3 supera a las redes de configuración fija en atención por +0,042 a +0,055 (38 a 41 de 41 personas) y queda indistinguible de ellas en activación.

## Lectura (con los diagnósticos de la auditoría)

- **Atención: la ganancia no es información de posición, pero se concentra al inicio de cada página.** Dentro de tramos de posición la ganancia crece (+0,019 [+0,013; +0,026], 34/41). Por posición: +0,078 en la primera ventana de la página, +0,025 en la segunda, +0,012 en la tercera y entre −0,003 y +0,009 desde la cuarta. En esas primeras ventanas, el historial continuo ve el final de la página anterior y la etiqueta de atención es muy persistente (la etiqueta previa la predice con AUC 0,72). No es fuga, porque solo usa señales pasadas y permitidas, pero es un efecto del borde de página y de cómo se construye la etiqueta. No debe presentarse como una mejora uniforme del modelado.
- **Activación: la ventaja es la del historial continuo, no la de la búsqueda.** Dentro de tramos de posición sube a +0,040 (no es posición). Pero frente al HGB con historial continuo de S1 la diferencia es +0,003 [−0,016; +0,022]: la búsqueda no agrega nada medible sobre ese historial.
- **Optimismo interno:** ninguno en atención (interno 0,719, externo 0,727, porque el externo entrena con más personas); +0,020 en activación.

## Límites

- Dirigido; las 41 personas ya se consultaron: "respaldo" no es confirmación independiente.
- S1, S2 y S3 tienen cada uno su Holm; no hay corrección global entre seguimientos.
- No se guardó el puntaje del ensamble no elegido (3 frente a 5).
- La comparación con las redes es entre una búsqueda amplia y redes de configuración fija.
