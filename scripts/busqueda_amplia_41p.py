"""Seguimiento S3: búsqueda amplia anidada (análisis dirigido, registrado antes de correr; 16-12-2026).

Motivo: Mario pide el 16-12-2026 intentar mejorar el desempeño. Para que la mejora sea creíble, toda la elección
(familia de modelo, hiperparámetros, representación del historial y ensamble) ocurre dentro del entrenamiento de cada
grupo externo; las personas evaluadas nunca participan en la elección. Se registra antes de conocer los resultados de
S1 y S2 y se ejecuta una vez.

Diseño externo: las 5 particiones de la reapertura (8 grupos por persona); AUC por persona promediada sobre las 5.
Diseño interno: en cada grupo externo, las personas de entrenamiento se dividen en 3 grupos internos (semilla
20261217 + 10·partición + grupo); cada candidato se evalúa por AUC media por persona en las predicciones fuera de
grupo interno (preprocesamiento reajustado en cada división interna).

Candidatos (48 individuales + 2 ensambles):
  Representaciones (mismas variables por ventana y mismas prohibiciones de señal que el cierre):
    R1 ventana actual;
    R2 ventana actual + media y desviación del historial de hasta 32 ventanas (el de la etapa principal);
    R3 ventana actual + media y desviación a 5, 8 y 32 ventanas (multiescala, historial de la etapa principal);
    R4 ventana actual + media y desviación del historial continuo de reloj a 5, 10 y 32 s (como S1, multiescala).
  Modelos: HGB hojas {7, 15, 31, 63} × learning rate {0,05; 0,1} (resto como V3.HGB); regresión logística L2,
    C {0,01; 0,1; 1}; ExtraTrees (300 árboles, hoja mínima 30, max_features sqrt).
  Ensambles: promedio de probabilidades de los 3 y de los 5 mejores candidatos internos (su puntaje interno se calcula
    con las mismas predicciones fuera de grupo interno).
  Se elige el de mayor puntaje interno (empate → el primero en el orden de la lista) y se reentrena con todas las
  personas de entrenamiento del grupo externo.

Familia confirmatoria (2 pruebas, Holm): s3 − hgb_c32 (referencia registrada de la etapa principal, mismas filas y
grupos), en atención y en activación. Secundarios (p sin ajustar, descriptivos): s3 − hgb_c1; s3 − cada red de la
etapa principal. Reglas de decisión del cierre, margen 0,02.

Límites declarados: dirigido; 41 personas ya consultadas (no es confirmación independiente); sin redes en la búsqueda
(cubiertas por S2); R4 cruza bordes de estímulo (puede codificar el cambio de página).

Fases: prepare · run --task --seed --fold (un grupo externo por proceso) · report.
"""
from __future__ import annotations
import argparse, itertools, json, time
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, ExtraTreesClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, balanced_accuracy_score
from threadpoolctl import threadpool_limits
from atencion_binaria import ROOT, digest, write
import cierre_experimental_v3 as V3
import cierre_final_41p as F
import reapertura_41p as R
import modelos_temporales_41p as M
import contexto_continuo_41p as C

OUT = ROOT / 'resultados/busqueda_amplia_41p_16-12-2026'
PREV = M.OUT
REP_SEEDS = M.REP_SEEDS
INNER_K = 3
INNER_SEED = 20261217
REPS = ['R1', 'R2', 'R3', 'R4']
LEARNERS = ([('hgb', dict(leaves=lv, learning_rate=lr)) for lv, lr in itertools.product([7, 15, 31, 63], [.05, .1])] +
            [('logreg', dict(C=c)) for c in [.01, .1, 1.]] + [('extratrees', dict(min_samples_leaf=30))])
CANDIDATES = [(r, name, cfg) for r in REPS for name, cfg in LEARNERS]
ENSEMBLES = [3, 5]
CONFIRMATORY = [('s3 − hgb_c32', 's3', 'hgb_c32')]
SECONDARY = [('s3 − hgb_c1', 's3', 'hgb_c1')] + [(f's3 − {a}_c32', 's3', f'{a}_c32') for a in M.NETS]


def add_histories(T):
    for ctx, span in [(5, 4.), (10, 9.), (32, 31.)]:
        T.hist[('cont', ctx)] = C.continuous_indices(T.all, ctx=ctx, span=span)


def matrix(T, Za, Zl, rows, rep):
    if rep == 'R1':
        return V3.hgb_matrix(T, Za, Zl, rows, 1)
    if rep == 'R2':
        return V3.hgb_matrix(T, Za, Zl, rows, 32)
    kinds = [5, 8, 32] if rep == 'R3' else [('cont', 5), ('cont', 10), ('cont', 32)]
    parts = [V3.hgb_matrix(T, Za, Zl, rows, k) for k in kinds]
    d = Zl.shape[1]
    return np.column_stack([parts[0][:, :d]] + [p[:, d:] for p in parts]).astype('float32')


def fit_predict(name, cfg, Xf, y, w, Xe):
    if name == 'hgb':
        m = HistGradientBoostingClassifier(**{**V3.HGB, 'learning_rate': cfg['learning_rate']},
                                           max_leaf_nodes=cfg['leaves'])
    elif name == 'logreg':
        m = LogisticRegression(C=cfg['C'], max_iter=2000)
    else:
        m = ExtraTreesClassifier(n_estimators=300, min_samples_leaf=cfg['min_samples_leaf'], max_features='sqrt',
                                 n_jobs=1, random_state=20261217)
    m.fit(Xf, y, sample_weight=w)
    return m.predict_proba(Xe)[:, 1]


def mean_person_auc(people, y, p):
    df = pd.DataFrame(dict(participant=people, y=y, p=p))
    return float(np.mean([roc_auc_score(g.y, g.p) for _, g in df.groupby('participant') if g.y.nunique() == 2]))


def plan():
    return json.loads((OUT / 'protocolo.json').read_text())


def inputs():
    paths = [Path(__file__), ROOT / 'scripts/modelos_temporales_41p.py', ROOT / 'scripts/contexto_continuo_41p.py',
             ROOT / 'scripts/cierre_experimental_v3.py', ROOT / 'scripts/cierre_final_41p.py',
             ROOT / 'scripts/reapertura_41p.py', ROOT / 'scripts/atencion_binaria.py', ROOT / 'scripts/temporales_core.py',
             PREV / 'protocolo.json', *[PREV / f'pred_{t}_{s}.csv.gz' for t in F.LEAVES for s in REP_SEEDS],
             V3.SOURCE, V3.PARTS, V3.LABELS_ACT, V3.TEACHER, *V3.SPATIAL]
    return {str(p.relative_to(ROOT)): digest(p) for p in paths}


def inner_groups(train_people, seed, k):
    rng = np.random.default_rng(INNER_SEED + 10 * (seed - 1100) + k)
    order = rng.permutation(sorted(train_people))
    return [sorted(order[i::INNER_K].tolist()) for i in range(INNER_K)]


def prepare():
    OUT.mkdir(exist_ok=False)
    folds = R.plan()['folds_rep']
    people = sorted(sum(folds[str(REP_SEEDS[0])], []))
    inner = {str(s): {str(k): inner_groups([p for p in people if p not in f], s, k) for k, f in enumerate(folds[str(s)])}
             for s in REP_SEEDS}
    write(OUT / 'protocolo.json', dict(
        created_utc=pd.Timestamp.now(tz='UTC').isoformat(),
        approval='Mario pide el 16-12-2026 registrar S3 (búsqueda amplia anidada) y seguir intentando mejorar. Registrado '
                 'antes de correr y antes de conocer los resultados de S1 y S2; se ejecuta una vez.',
        directed=True, inputs=inputs(), folds_rep=folds, inner_groups=inner, representations=REPS,
        candidates=[dict(rep=r, model=n, **c) for r, n, c in CANDIDATES], ensembles=ENSEMBLES, hgb_base=V3.HGB,
        selection='AUC media por persona sobre predicciones fuera de grupo interno (3 grupos); empate → primero en la '
                  'lista (candidatos individuales en orden, luego ensambles de 3 y de 5)',
        margin=F.MARGIN,
        confirmatory=dict(tests=[c[0] for c in CONFIRMATORY], tasks=list(F.LEAVES), holm='sobre las 2 pruebas',
                          unit='AUC por persona promediada sobre las 5 particiones; diferencia pareada por persona'),
        secondary=dict(tests=[c[0] for c in SECONDARY], p='sin ajustar, descriptivos'),
        inference='IC 95 % y 90 % bootstrap por persona (20000, semilla 20261029). Permutación de signos bilateral '
                  '(200000, semilla 20261116).',
        decision=dict(respaldo='p Holm < 0,05 e IC95 inferior > 0', relevante='además IC95 inferior > 0,02',
                      nulo='IC90 dentro de (−0,02; +0,02)', inferior='IC95 superior < 0 (precede a nulo)',
                      resto='inconcluso'),
        limits='Dirigido. 41 personas ya consultadas: no es confirmación independiente. Sin redes en la búsqueda (S2). '
               'R4 cruza bordes de estímulo y puede codificar el cambio de página; la etiqueta de atención tiene un '
               'patrón por posición en la página. Decisiones 2, 4 y 6 de la minuta abiertas.'))
    print('Protocolo registrado', OUT / 'protocolo.json', len(CANDIDATES), 'candidatos')


def verify():
    p = plan()
    for path, h in p['inputs'].items():
        assert digest(ROOT / path) == h, path
    return p


def run(task, seed, fold):
    p = verify()
    dest = OUT / f'pred_{task}_{seed}_{fold}.csv.gz'
    assert not dest.exists()
    T = V3.Task(V3.load_data(), task)
    add_histories(T)
    for k, test_people in enumerate(p['folds_rep'][str(seed)]):
        if k != fold:
            continue
        groups = p['inner_groups'][str(seed)][str(k)]
        train_rows = np.flatnonzero(~T.lab.participant.isin(test_people).to_numpy())
        oof = np.full((len(CANDIDATES), len(T.lab)), np.nan)
        for g in groups:
            fit_in, _, Za_in, Zl_in = R.fold_setup(T, list(test_people) + g)
            val = np.flatnonzero(T.lab.participant.isin(g).to_numpy())
            assert set(T.lab.participant.iloc[fit_in]).isdisjoint(set(g) | set(test_people))
            y_in, w_in = T.lab.y.to_numpy()[fit_in], V3.weights(T.lab.iloc[fit_in])
            for rep in REPS:
                Xf, Xv = matrix(T, Za_in, Zl_in, fit_in, rep), matrix(T, Za_in, Zl_in, val, rep)
                for i, (r, name, cfg) in enumerate(CANDIDATES):
                    if r == rep:
                        oof[i, val] = fit_predict(name, cfg, Xf, y_in, w_in, Xv)
        yt, pt = T.lab.y.to_numpy()[train_rows], T.lab.participant.to_numpy()[train_rows]
        scores = [mean_person_auc(pt, yt, oof[i, train_rows]) for i in range(len(CANDIDATES))]
        rank = sorted(range(len(CANDIDATES)), key=lambda i: (-scores[i], i))
        options = [(scores[i], ('single', i)) for i in range(len(CANDIDATES))]
        for n in ENSEMBLES:
            options.append((mean_person_auc(pt, yt, oof[rank[:n]][:, train_rows].mean(axis=0)), ('ens', n)))
        best_score = max(s for s, _ in options)
        choice = next(o for s, o in options if s == best_score)
        members = [choice[1]] if choice[0] == 'single' else rank[:choice[1]]
        fit, ev, Za, Zl = R.fold_setup(T, test_people)
        y, w = T.lab.y.to_numpy()[fit], V3.weights(T.lab.iloc[fit])
        mats = {}
        outs = []
        for i in members:
            r, name, cfg = CANDIDATES[i]
            if r not in mats:
                mats[r] = (matrix(T, Za, Zl, fit, r), matrix(T, Za, Zl, ev, r))
            outs.append(fit_predict(name, cfg, mats[r][0], y, w, mats[r][1]))
        base = T.lab.iloc[ev][['source_row', 'participant', 'y']]
        base.assign(prob=np.mean(outs, axis=0), strategy='s3', fold=k, seed=seed).to_csv(dest, index=False)
        rec = dict(seed=seed, fold=k, choice=list(choice), members=[dict(rep=CANDIDATES[i][0], model=CANDIDATES[i][1],
                   **CANDIDATES[i][2]) for i in members], inner_score=best_score,
                   inner_scores=dict(zip([f'{r}|{n}|{json.dumps(c)}' for r, n, c in CANDIDATES], scores)))
        write(OUT / f'eleccion_{task}_{seed}_{k}.json', rec)
        print(task, seed, 'grupo', k, choice, round(best_score, 4), time.strftime('%H:%M'), flush=True)


def report():
    verify()
    rows, desc = [], []
    for task in F.LEAVES:
        new = pd.concat([pd.read_csv(OUT / f'pred_{task}_{s}_{k}.csv.gz') for s in REP_SEEDS for k in range(F.N_FOLDS)])
        old = pd.concat([pd.read_csv(PREV / f'pred_{task}_{s}.csv.gz') for s in REP_SEEDS])
        key = ['seed', 'source_row']
        assert set(map(tuple, new[key].to_numpy())) == set(map(tuple, old[key].drop_duplicates().to_numpy()))
        pred = pd.concat([new, old])
        pa = []
        for (s, strat, person), g in pred.groupby(['seed', 'strategy', 'participant']):
            if g.y.nunique() == 2:
                pa.append(dict(seed=s, strategy=strat, participant=person, auc=roc_auc_score(g.y, g.prob),
                               ba=balanced_accuracy_score(g.y, g.prob >= .5)))
        per = pd.DataFrame(pa).groupby(['participant', 'strategy'])[['auc', 'ba']].mean().reset_index()
        per.assign(task=task).to_csv(OUT / f'auc_por_persona_{task}.csv', index=False)
        wide = per.pivot(index='participant', columns='strategy', values='auc')
        for strat in ['s3', 'hgb_c1', 'hgb_c32'] + [f'{a}_c32' for a in M.NETS]:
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
    ap.add_argument('--seed', type=int, choices=REP_SEEDS)
    ap.add_argument('--fold', type=int, choices=range(8))
    a = ap.parse_args()
    with threadpool_limits(limits=1):
        if a.phase == 'run':
            run(a.task, a.seed, a.fold)
        else:
            globals()[a.phase]()
