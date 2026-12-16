"""Seguimiento S2: búsqueda anidada de hiperparámetros (análisis dirigido, registrado antes de correr; 16-12-2026).

Motivo (posterior a ver resultados, por eso es dirigido): en modelos_temporales_41p_14-12-2026 las redes usaron una
configuración fija y el HGB usó hojas elegidas con 25 personas; la auditoría señaló que el sesgo favorece al HGB y que
"inferior" vale solo para esa configuración. El objetivo específico 4 pide seleccionar hiperparámetros dentro del
entrenamiento. S2 registra su diseño antes de conocer los resultados de S1 y usa el historial de la etapa principal.

Diseño: partición 1101 (la primera de las 5 de la reapertura; 8 grupos por persona). En cada grupo externo:
  - Se apartan 5 de las personas de entrenamiento como validación interna (semilla 20261216 + grupo).
  - Cada modelo elige su configuración por AUC media por persona en esa validación interna:
      redes (gru, lstm, bilstm, tcn, transformer): dropout {0,1; 0,3} × lr {0,001; 0,0003}, oculta 64, entrenando 24
      épocas y evaluando en las épocas {4, 8, 12, 16, 20, 24} (24 combinaciones); una semilla (1) en la búsqueda.
      HGB con historial (hgb_c32) y sin historial (hgb_c1): hojas {7, 15, 31} × learning rate {0,05; 0,1}.
  - Con la configuración elegida se reentrena con todas las personas de entrenamiento del grupo (redes: semillas 1, 2
    y 3 promediadas) y se predice el grupo externo, que nunca participa en la elección.
Todo lo demás es idéntico a modelos_temporales_41p (etiquetas, entradas, preprocesamiento, pesos, historial c32).

Familia confirmatoria (8 pruebas, Holm): A_anid − hgb_c32_anid, A en {lstm, bilstm, tcn, transformer} × 2 tareas.
Secundarios (p sin ajustar, descriptivos): gru_anid − hgb_c32_anid; hgb_c32_anid − hgb_c1_anid; A_anid − A_c32 fijo
y hgb_c32_anid − hgb_c32 fijo (partición 1101 de la etapa anterior, mismas filas y grupos).
Unidad: AUC por persona en la partición 1101 (una partición: menos precisión que el promedio de 5).

Fases: prepare · run --task --model · report.
"""
from __future__ import annotations
import argparse, itertools, json, time
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from torch import nn
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score, balanced_accuracy_score
from threadpoolctl import threadpool_limits
from atencion_binaria import ROOT, digest, write
import cierre_experimental_v3 as V3
import cierre_final_41p as F
import reapertura_41p as R
import modelos_temporales_41p as M

OUT = ROOT / 'resultados/busqueda_anidada_41p_16-12-2026'
PREV = M.OUT
SEED = 1101
INNER_PEOPLE = 5
INNER_SEED = 20261216
NET_GRID = [dict(dropout=d, lr=lr) for d, lr in itertools.product([.1, .3], [1e-3, 3e-4])]
CHECKPOINTS = [4, 8, 12, 16, 20, 24]
HGB_GRID = [dict(leaves=lv, learning_rate=lr) for lv, lr in itertools.product([7, 15, 31], [.05, .1])]
NETS = M.NETS
NEW = M.NEW
MODELS = ['hgb_c1_anid', 'hgb_c32_anid'] + [f'{a}_anid' for a in NETS]
CONFIRMATORY = [(f'{a}_anid − hgb_c32_anid', f'{a}_anid', 'hgb_c32_anid') for a in NEW]
SECONDARY = ([('gru_anid − hgb_c32_anid', 'gru_anid', 'hgb_c32_anid'),
              ('hgb_c32_anid − hgb_c1_anid', 'hgb_c32_anid', 'hgb_c1_anid'),
              ('hgb_c32_anid − hgb_c32 fijo', 'hgb_c32_anid', 'hgb_c32')] +
             [(f'{a}_anid − {a}_c32 fijo', f'{a}_anid', f'{a}_c32') for a in NETS])
THREADS = 1


def mean_person_auc(people, y, p):
    df = pd.DataFrame(dict(participant=people, y=y, p=p))
    v = [roc_auc_score(g.y, g.p) for _, g in df.groupby('participant') if g.y.nunique() == 2]
    return float(np.mean(v))


def train_net(kind, cfg, x, l, y, w, seed, checkpoints, evaluate):
    """Entrena con la configuración `cfg`; llama evaluate(net, época) en cada punto de control."""
    old = dict(M.NET)
    M.NET.update(dropout=cfg['dropout'], lr=cfg['lr'])
    try:
        torch.manual_seed(seed)
        np.random.seed(seed)
        net = M.Net(kind, x.shape[2])
        opt = torch.optim.AdamW(net.parameters(), lr=cfg['lr'], weight_decay=M.NET['weight_decay'])
        X, L, Y, W = map(torch.from_numpy, [x, l, y.astype('float32'), w.astype('float32')])
        loss = nn.BCEWithLogitsLoss(reduction='none')
        gen = torch.Generator().manual_seed(seed)
        for ep in range(1, max(checkpoints) + 1):
            net.train()
            for b in torch.randperm(len(X), generator=gen).split(M.NET['batch']):
                opt.zero_grad()
                v = (loss(net(X[b], L[b]), Y[b]) * W[b]).mean()
                v.backward()
                opt.step()
            if ep in checkpoints:
                evaluate(net, ep)
    finally:
        M.NET.clear()
        M.NET.update(old)


def fit_hgb(X, y, w, cfg):
    m = HistGradientBoostingClassifier(**{**V3.HGB, 'learning_rate': cfg['learning_rate']},
                                       max_leaf_nodes=cfg['leaves'])
    return m.fit(X, y, sample_weight=w)


def plan():
    return json.loads((OUT / 'protocolo.json').read_text())


def inputs():
    paths = [Path(__file__), ROOT / 'scripts/modelos_temporales_41p.py', ROOT / 'scripts/cierre_experimental_v3.py',
             ROOT / 'scripts/cierre_final_41p.py', ROOT / 'scripts/reapertura_41p.py', ROOT / 'scripts/atencion_binaria.py',
             ROOT / 'scripts/temporales_core.py', PREV / 'protocolo.json',
             *[PREV / f'pred_{t}_{SEED}.csv.gz' for t in F.LEAVES],
             V3.SOURCE, V3.PARTS, V3.LABELS_ACT, V3.TEACHER, *V3.SPATIAL]
    return {str(p.relative_to(ROOT)): digest(p) for p in paths}


def inner_split(train_people, k):
    rng = np.random.default_rng(INNER_SEED + k)
    inner = sorted(rng.choice(sorted(train_people), INNER_PEOPLE, replace=False).tolist())
    return inner


def prepare():
    OUT.mkdir(exist_ok=False)
    folds = R.plan()['folds_rep'][str(SEED)]
    people = sorted(sum(folds, []))
    inner = {k: inner_split([p for p in people if p not in f], k) for k, f in enumerate(folds)}
    write(OUT / 'protocolo.json', dict(
        created_utc=pd.Timestamp.now(tz='UTC').isoformat(),
        approval='Mario pide el 16-12-2026 seguir mejorando hasta resultados concluyentes. Se interpreta, según su regla '
                 '(concluyente = análisis registrado, no búsqueda de significancia), como un número fijo de seguimientos '
                 'dirigidos, cada uno registrado antes de correr y ejecutado una vez. Este es S2; se registra antes de '
                 'conocer los resultados de S1.',
        directed=True, inputs=inputs(), partition=SEED, folds=folds, inner_people=inner, net_grid=NET_GRID,
        checkpoints=CHECKPOINTS, hgb_grid=HGB_GRID, net_fixed=M.NET, arch=M.ARCH, hgb_base=V3.HGB, context=M.CTX,
        selection='AUC media por persona en la validación interna; empate → primera en el orden de la grilla',
        models=MODELS, margin=F.MARGIN,
        confirmatory=dict(tests=[c[0] for c in CONFIRMATORY], tasks=list(F.LEAVES),
                          holm='sobre las 8 pruebas (4 arquitecturas × 2 tareas)',
                          unit='AUC por persona en la partición 1101; diferencia pareada por persona'),
        secondary=dict(tests=[c[0] for c in SECONDARY], p='sin ajustar, descriptivos'),
        inference='IC 95 % y 90 % bootstrap por persona (20000, semilla 20261029). Permutación de signos bilateral '
                  '(200000, semilla 20261116).',
        decision=dict(respaldo='p Holm < 0,05 e IC95 inferior > 0', relevante='además IC95 inferior > 0,02',
                      nulo='IC90 dentro de (−0,02; +0,02)', inferior='IC95 superior < 0 (precede a nulo)',
                      resto='inconcluso'),
        limits='Dirigido: propuesto después de ver la etapa anterior y su auditoría. Una sola partición y una sola '
               'validación interna de 5 personas por grupo: la elección es ruidosa. Grilla pequeña. 41 personas ya '
               'consultadas; decisiones 2, 4 y 6 de la minuta abiertas.'))
    print('Protocolo registrado', OUT / 'protocolo.json')


def verify():
    p = plan()
    for path, h in p['inputs'].items():
        assert digest(ROOT / path) == h, path
    return p


def run(task, model):
    p = verify()
    dest = OUT / f'pred_{task}_{model}.csv.gz'
    part = OUT / f'parcial_{task}_{model}.csv.gz'
    assert not dest.exists()
    torch.set_num_threads(THREADS)
    T = V3.Task(V3.load_data(), task)
    preds = [pd.read_csv(part)] if part.exists() else []
    done = set(preds[0].fold) if preds else set()
    choices = []
    for k, test_people in enumerate(p['folds']):
        if k in done:
            continue
        inner = p['inner_people'][str(k)]
        fit, ev, Za, Zl = R.fold_setup(T, test_people)
        # validación interna: preprocesamiento ajustado solo con las personas de entrenamiento interno
        fit_in, val_in, Za_in, Zl_in = R.fold_setup(T, list(test_people) + inner)
        val_in = np.flatnonzero(T.lab.participant.isin(inner).to_numpy())
        assert set(T.lab.participant.iloc[fit_in]).isdisjoint(set(inner) | set(test_people))
        y_in, w_in = T.lab.y.to_numpy()[fit_in], V3.weights(T.lab.iloc[fit_in])
        yv, pv = T.lab.y.to_numpy()[val_in], T.lab.participant.to_numpy()[val_in]
        y, w = T.lab.y.to_numpy()[fit], V3.weights(T.lab.iloc[fit])
        base = T.lab.iloc[ev][['source_row', 'participant', 'y']]
        scores = []
        if model.startswith('hgb'):
            kind = 1 if model == 'hgb_c1' else M.CTX
            Xi, Xv = V3.hgb_matrix(T, Za_in, Zl_in, fit_in, kind), V3.hgb_matrix(T, Za_in, Zl_in, val_in, kind)
            for i, cfg in enumerate(HGB_GRID):
                scores.append((mean_person_auc(pv, yv, fit_hgb(Xi, y_in, w_in, cfg).predict_proba(Xv)[:, 1]), -i, cfg))
            best = max(scores, key=lambda s: (s[0], s[1]))[2]
            m = fit_hgb(V3.hgb_matrix(T, Za, Zl, fit, kind), y, w, best)
            prob = m.predict_proba(V3.hgb_matrix(T, Za, Zl, ev, kind))[:, 1]
        else:
            xi, li = V3.sequences(T, Za_in, fit_in, M.CTX)
            xv, lv = V3.sequences(T, Za_in, val_in, M.CTX)
            order = 0
            for cfg in NET_GRID:
                def evaluate(net, ep, cfg=cfg):
                    nonlocal order
                    scores.append((mean_person_auc(pv, yv, M.predict(net, xv, lv)), -order, dict(cfg, epochs=ep)))
                    order += 1
                train_net(model, cfg, xi, li, y_in, w_in, 1, CHECKPOINTS, evaluate)
            best = max(scores, key=lambda s: (s[0], s[1]))[2]
            xf, lf = V3.sequences(T, Za, fit, M.CTX)
            xe, le = V3.sequences(T, Za, ev, M.CTX)
            outs = []
            for s in M.NET['seeds']:
                def keep(net, ep):
                    outs.append(M.predict(net, xe, le))
                train_net(model, best, xf, lf, y, w, s, [best['epochs']], keep)
            prob = np.mean(outs, axis=0)
        choices.append(dict(fold=k, best=best, inner_auc=max(s[0] for s in scores)))
        preds.append(base.assign(prob=prob, strategy=f'{model}_anid', fold=k, seed=SEED))
        pd.concat(preds).to_csv(part, index=False)
        with open(OUT / f'eleccion_{task}_{model}.jsonl', 'a') as f:
            f.write(json.dumps(choices[-1]) + '\n')
        print(task, model, 'grupo', k, best, time.strftime('%H:%M'), flush=True)
    pd.concat(preds).to_csv(dest, index=False)
    part.unlink()


def report():
    verify()
    rows, desc = [], []
    for task in F.LEAVES:
        new = pd.concat([pd.read_csv(OUT / f'pred_{task}_{m}.csv.gz') for m in ['hgb_c1', 'hgb_c32'] + NETS])
        old = pd.read_csv(PREV / f'pred_{task}_{SEED}.csv.gz')
        assert set(new.source_row) == set(old.source_row)
        pred = pd.concat([new, old])
        pa = []
        for (strat, person), g in pred.groupby(['strategy', 'participant']):
            if g.y.nunique() == 2:
                pa.append(dict(strategy=strat, participant=person, auc=roc_auc_score(g.y, g.prob),
                               ba=balanced_accuracy_score(g.y, g.prob >= .5)))
        per = pd.DataFrame(pa)
        per.assign(task=task).to_csv(OUT / f'auc_por_persona_{task}.csv', index=False)
        wide = per.pivot(index='participant', columns='strategy', values='auc')
        for strat in MODELS + ['hgb_c32'] + [f'{a}_c32' for a in NETS]:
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
    ap.add_argument('--model', choices=['hgb_c1', 'hgb_c32'] + NETS)
    a = ap.parse_args()
    with threadpool_limits(limits=THREADS):
        if a.phase == 'run':
            run(a.task, a.model)
        else:
            globals()[a.phase]()
