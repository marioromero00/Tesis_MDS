"""Seguimiento S1: contexto continuo (análisis dirigido, registrado antes de correr; 16-12-2026).

Motivo (posterior a ver resultados, por eso es dirigido): la auditoría de modelos_temporales_41p_14-12-2026 encontró
que el historial se reinicia en cada cambio de segmento, estímulo o hueco; en atención la mediana es de 5 ventanas y
solo el 0,8 % de las filas llega a 32. Las redes podrían no aprovechar el orden porque casi no lo reciben.

Cambio único respecto de la etapa anterior: el historial de cada ventana pasa a ser el de reloj de la sesión, todas las
ventanas de la misma persona y registro cuyo inicio cae en [t − 31 s, t], sin reiniciar por segmento, estímulo ni
hueco (máximo 32 ventanas, la actual incluida, en orden cronológico). Todo lo demás es idéntico a
modelos_temporales_41p (redes, hiperparámetros, semillas, particiones, etiquetas, entradas, HGB, inferencia y reglas).

Familia confirmatoria (8 pruebas, Holm): A_cont − hgb_cont, A en {lstm, bilstm, tcn, transformer} × 2 tareas.
Secundarios (p sin ajustar, descriptivos): hgb_cont − hgb_c32 y A_cont − A_c32 (contra las predicciones ya registradas
de la etapa anterior, mismas filas y grupos), hgb_cont − hgb_c1 y gru_cont − hgb_cont.

Advertencia declarada: al cruzar el borde del estímulo, el historial puede informar que la página acaba de cambiar; la
etiqueta de atención tiene un patrón por posición dentro de la página (la posición sola la predice con 0,598). Una
mejora con contexto continuo puede deberse en parte a eso.

Fases: prepare · run --task --seed · report.
"""
from __future__ import annotations
import argparse, json, time
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from sklearn.metrics import roc_auc_score, balanced_accuracy_score
from threadpoolctl import threadpool_limits
from atencion_binaria import ROOT, digest, write
import cierre_experimental_v3 as V3
import cierre_final_41p as F
import reapertura_41p as R
import modelos_temporales_41p as M

OUT = ROOT / 'resultados/contexto_continuo_41p_16-12-2026'
PREV = M.OUT
SPAN = 31.0  # s: ventanas con inicio en [t − 31, t] → hasta 32 ventanas de paso 1 s
NETS = M.NETS
NEW = M.NEW
MODELS = ['hgb_cont'] + [f'{a}_cont' for a in NETS]
CONFIRMATORY = [(f'{a}_cont − hgb_cont', f'{a}_cont', 'hgb_cont') for a in NEW]
SECONDARY = ([('hgb_cont − hgb_c32', 'hgb_cont', 'hgb_c32'), ('hgb_cont − hgb_c1', 'hgb_cont', 'hgb_c1'),
              ('gru_cont − hgb_cont', 'gru_cont', 'hgb_cont')] +
             [(f'{a}_cont − {a}_c32', f'{a}_cont', f'{a}_c32') for a in NETS])


def continuous_indices(frame, ctx=M.CTX, span=SPAN):
    """Índices cronológicos (antigua → actual) de las ventanas de la misma persona y registro con inicio en
    [t − span, t]; relleno −1 a la derecha. No reinicia por segmento, estímulo ni hueco."""
    t = pd.to_datetime(frame.window_start_utc, utc=True).dt.as_unit('ns').astype('int64').to_numpy() / 1e9
    index = np.full((len(frame), ctx), -1, dtype=np.int64)
    lengths = np.zeros(len(frame), dtype=np.int64)
    for ix in frame.groupby(['participant', 'recording'], sort=False).indices.values():
        ix = ix[np.argsort(t[ix], kind='stable')]
        tt = t[ix]
        assert (np.diff(tt) > 0).all()
        lo = np.searchsorted(tt, tt - span - 1e-6, side='left')
        for j in range(len(ix)):
            h = ix[max(lo[j], j - ctx + 1):j + 1]
            lengths[ix[j]] = len(h)
            index[ix[j], :len(h)] = h
    assert (lengths >= 1).all()
    return index, lengths


def plan():
    return json.loads((OUT / 'protocolo.json').read_text())


def inputs():
    paths = [Path(__file__), ROOT / 'scripts/modelos_temporales_41p.py', ROOT / 'scripts/cierre_experimental_v3.py',
             ROOT / 'scripts/cierre_final_41p.py', ROOT / 'scripts/reapertura_41p.py', ROOT / 'scripts/atencion_binaria.py',
             ROOT / 'scripts/temporales_core.py', PREV / 'protocolo.json',
             *[PREV / f'pred_{t}_{s}.csv.gz' for t in F.LEAVES for s in M.REP_SEEDS],
             V3.SOURCE, V3.PARTS, V3.LABELS_ACT, V3.TEACHER, *V3.SPATIAL]
    return {str(p.relative_to(ROOT)): digest(p) for p in paths}


def coverage():
    out = {}
    for task in F.LEAVES:
        T = V3.Task(V3.load_data(), task)
        lc = continuous_indices(T.all)[1][T.lab_pos]
        lo = T.hist[M.CTX][1][T.lab_pos]
        out[task] = dict(original=dict(median=float(np.median(lo)), mean=float(lo.mean()), full=float((lo == 32).mean())),
                         continuo=dict(median=float(np.median(lc)), mean=float(lc.mean()), full=float((lc == 32).mean())))
    return out


def prepare():
    OUT.mkdir(exist_ok=False)
    cov = coverage()  # solo longitudes de historial; no usa etiquetas ni predicciones
    write(OUT / 'protocolo.json', dict(
        created_utc=pd.Timestamp.now(tz='UTC').isoformat(),
        approval='Mario pide el 16-12-2026 seguir mejorando hasta resultados concluyentes. Se interpreta, según su regla '
                 '(concluyente = análisis registrado, no búsqueda de significancia), como un número fijo de seguimientos '
                 'dirigidos, cada uno registrado antes de correr y ejecutado una vez. Este es S1.',
        directed=True, inputs=inputs(), span_s=SPAN, context=M.CTX, net=M.NET, arch=M.ARCH, leaves=F.LEAVES,
        hgb=V3.HGB, folds_rep=R.plan()['folds_rep'], models=MODELS, margin=F.MARGIN, coverage=cov,
        confirmatory=dict(tests=[c[0] for c in CONFIRMATORY], tasks=list(F.LEAVES),
                          holm='sobre las 8 pruebas (4 arquitecturas × 2 tareas)',
                          unit='AUC por persona promediada sobre las 5 particiones; diferencia pareada por persona'),
        secondary=dict(tests=[c[0] for c in SECONDARY], p='sin ajustar, descriptivos'),
        inference='IC 95 % y 90 % bootstrap por persona (20000, semilla 20261029). Permutación de signos bilateral '
                  '(200000, semilla 20261116).',
        decision=dict(respaldo='p Holm < 0,05 e IC95 inferior > 0', relevante='además IC95 inferior > 0,02',
                      nulo='IC90 dentro de (−0,02; +0,02)', inferior='IC95 superior < 0 (precede a nulo)',
                      resto='inconcluso'),
        limits='Dirigido: propuesto después de ver la etapa anterior y su auditoría. El historial continuo cruza bordes '
               'de estímulo: puede codificar el cambio de página, y la etiqueta de atención tiene un patrón por posición '
               'en la página. Mismos límites que modelos_temporales_41p (una configuración, sin búsqueda; 41 personas ya '
               'consultadas; decisiones 2, 4 y 6 de la minuta abiertas).'))
    print(json.dumps(cov, indent=1))
    print('Protocolo registrado', OUT / 'protocolo.json')


def verify():
    p = plan()
    for path, h in p['inputs'].items():
        assert digest(ROOT / path) == h, path
    return p


def run(task, seed):
    p = verify()
    dest, part = OUT / f'pred_{task}_{seed}.csv.gz', OUT / f'parcial_{task}_{seed}.csv.gz'
    assert not dest.exists()
    torch.set_num_threads(M.THREADS)
    T = V3.Task(V3.load_data(), task)
    T.hist['cont'] = continuous_indices(T.all)
    leaves = p['leaves'][task]
    preds = [pd.read_csv(part)] if part.exists() else []
    done = set(preds[0].fold) if preds else set()
    for k, test_people in enumerate(p['folds_rep'][str(seed)]):
        if k in done:
            continue
        fit, ev, Za, Zl = R.fold_setup(T, test_people)
        y, w = T.lab.y.to_numpy()[fit], V3.weights(T.lab.iloc[fit])
        base = T.lab.iloc[ev][['source_row', 'participant', 'y']]
        out = {}
        m = V3.fit_hgb(V3.hgb_matrix(T, Za, Zl, fit, 'cont'), y, w, leaves)
        out['hgb_cont'] = m.predict_proba(V3.hgb_matrix(T, Za, Zl, ev, 'cont'))[:, 1]
        xf, lf = V3.sequences(T, Za, fit, 'cont')
        xe, le = V3.sequences(T, Za, ev, 'cont')
        for kind in NETS:
            out[f'{kind}_cont'] = np.mean([M.predict(M.fit_net(kind, xf, lf, y, w, s), xe, le)
                                           for s in M.NET['seeds']], axis=0)
        preds += [base.assign(prob=v, strategy=n, fold=k, seed=seed) for n, v in out.items()]
        pd.concat(preds).to_csv(part, index=False)
        print(task, seed, 'grupo', k, time.strftime('%H:%M'), flush=True)
    pd.concat(preds).to_csv(dest, index=False)
    part.unlink()


def report():
    verify()
    rows, desc = [], []
    for task in F.LEAVES:
        new = pd.concat([pd.read_csv(OUT / f'pred_{task}_{s}.csv.gz') for s in M.REP_SEEDS])
        old = pd.concat([pd.read_csv(PREV / f'pred_{task}_{s}.csv.gz') for s in M.REP_SEEDS])
        key = ['seed', 'source_row']
        assert set(map(tuple, new[key].drop_duplicates().to_numpy())) == set(map(tuple, old[key].drop_duplicates().to_numpy()))
        pred = pd.concat([new, old])
        pa = []
        for (s, strat, person), g in pred.groupby(['seed', 'strategy', 'participant']):
            if g.y.nunique() == 2:
                pa.append(dict(seed=s, strategy=strat, participant=person, auc=roc_auc_score(g.y, g.prob),
                               ba=balanced_accuracy_score(g.y, g.prob >= .5)))
        per = pd.DataFrame(pa).groupby(['participant', 'strategy'])[['auc', 'ba']].mean().reset_index()
        per.assign(task=task).to_csv(OUT / f'auc_por_persona_{task}.csv', index=False)
        wide = per.pivot(index='participant', columns='strategy', values='auc')
        for strat in MODELS:
            lo, hi = F.ci(wide[strat])
            desc.append(dict(task=task, strategy=strat, people=int(wide[strat].notna().sum()), auc=wide[strat].mean(),
                             low95=lo, high95=hi, ba=per[per.strategy.eq(strat)].ba.mean()))
        for role, fam in [('principal', CONFIRMATORY), ('secundario', SECONDARY)]:
            for name, a, b in fam:
                d = (wide[a] - wide[b]).dropna().to_numpy()
                lo95, hi95 = F.ci(d)
                lo90, hi90 = F.ci(d, (.05, .95))
                rows.append(dict(task=task, role=role, contrast=name, delta=float(d.mean()), low95=lo95, high95=hi95,
                                 low90=lo90, high90=hi90, p=F.sign_flip(d), improved=int((d > 0).sum()), people=len(d)))
    res = pd.DataFrame(rows)
    prim = res.role.eq('principal')
    res.loc[prim, 'p_holm'] = R.holm(res.loc[prim, 'p'].to_numpy())
    res['decision'] = [F.decide(r.delta, r.low95, r.high95, r.low90, r.high90,
                                r.p_holm if r.role == 'principal' else (r.p if r.p < .05 else 1)) for r in res.itertuples()]
    res.loc[~prim, 'decision'] = res.loc[~prim, 'decision'] + ' (sin ajustar)'
    res.to_csv(OUT / 'contrastes.csv', index=False)
    pd.DataFrame(desc).to_csv(OUT / 'descriptivos.csv', index=False)
    print(pd.DataFrame(desc).to_string(index=False))
    print(res.to_string(index=False))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('phase', choices=['prepare', 'run', 'report'])
    ap.add_argument('--task', choices=list(F.LEAVES))
    ap.add_argument('--seed', type=int, choices=M.REP_SEEDS)
    a = ap.parse_args()
    with threadpool_limits(limits=M.THREADS):
        if a.phase == 'run':
            run(a.task, a.seed)
        else:
            globals()[a.phase]()
