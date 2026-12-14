"""Modelos temporales con 41 personas (registrado antes de correr; Mario lo aprueba el 14-12-2026).

Pregunta: ¿un modelo temporal que recibe la secuencia ordenada de las últimas 32 ventanas detecta mejor la atención
y la activación que el modelo estático comparable, el HGB que recibe la ventana actual más la media y la desviación
de esas mismas 32 ventanas? Arquitecturas del objetivo específico: LSTM, BiLSTM, TCN y Transformer. Se reentrena
la GRU del cierre para comparar sobre las mismas filas.

Diseño idéntico al cierre: 41 personas, etiquetas congeladas (atención: Modelo Profesor con PCA, etiqueta original;
activación: GSR V2), señales prohibidas por tarea, preprocesamiento ajustado solo con las personas de entrenamiento,
pesos V3, las 5 particiones repetidas de la reapertura (semillas 1101-1105). AUC por persona promediada sobre las 5.

Hiperparámetros fijos, sin búsqueda, iguales a la GRU del cierre en todo lo común (entrada Linear(d,64)+ReLU,
salida Dropout(0,3)+Linear(64,1) en la última ventana válida, AdamW lr 0,001 wd 0,01, 12 épocas, batch 256,
semillas 1-3 promediadas).

Familia confirmatoria (8 pruebas, Holm): A_c32 − hgb_c32 para A en {lstm, bilstm, tcn, transformer} × 2 tareas.
Secundarios (p sin ajustar, como en el análisis final): A_c32 − hgb_c1; A_c32 − gru_c32; hgb_c32 − hgb_c1 (control de reproducción).
Reglas de decisión del cierre, margen 0,02.

Expectativa declarada: en septiembre (diseño anterior) estas arquitecturas no superaron a la referencia estática y
en el cierre la GRU tampoco superó al HGB con historial; un nulo es un resultado esperable. Las 41 personas ya se
consultaron: no es una confirmación independiente.

Fases: timing (datos sintéticos, sin métricas) · prepare (registra el protocolo) · run --task --seed · report.
"""
from __future__ import annotations
import argparse, json, time
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from torch import nn
from torch.nn import functional as Fn
from sklearn.metrics import roc_auc_score, balanced_accuracy_score
from threadpoolctl import threadpool_limits
from atencion_binaria import ROOT, digest, write
import cierre_experimental_v3 as V3
import cierre_final_41p as F
import reapertura_41p as R

OUT = ROOT / 'resultados/modelos_temporales_41p_14-12-2026'
REP_SEEDS = R.REP_SEEDS
CTX = 32
NET = dict(hidden=64, dropout=.3, epochs=12, batch=256, lr=1e-3, weight_decay=1e-2, seeds=[1, 2, 3])
assert all(NET[k] == V3.GRU[k] for k in V3.GRU)  # mismos valores que la GRU del cierre
ARCH = dict(lstm=dict(layers=1), bilstm=dict(layers=1, per_direction=32),
            tcn=dict(blocks=4, kernel=3, dilations=[1, 2, 4, 8]),
            transformer=dict(layers=2, heads=4, d_model=64, feedforward=128, attention_dropout=.1))
NETS = ['gru', 'lstm', 'bilstm', 'tcn', 'transformer']
NEW = ['lstm', 'bilstm', 'tcn', 'transformer']
MODELS = ['hgb_c1', 'hgb_c32'] + [f'{a}_c{CTX}' for a in NETS]
CONFIRMATORY = [(f'{a}_c32 − hgb_c32', f'{a}_c32', 'hgb_c32') for a in NEW]
SECONDARY = ([(f'{a}_c32 − hgb_c1', f'{a}_c32', 'hgb_c1') for a in NEW] +
             [(f'{a}_c32 − gru_c32', f'{a}_c32', 'gru_c32') for a in NEW] +
             [('hgb_c32 − hgb_c1 (control de reproducción)', 'hgb_c32', 'hgb_c1')])
THREADS = 5


# ---------------------------------------------------------------- redes
class Body(nn.Module):
    """Cuerpo temporal. Entrada (batch, 32, 64) cronológica, relleno a la derecha; salida (batch, 64) en la
    última ventana válida. Ninguna arquitectura ve ventanas posteriores a la actual."""

    def __init__(self, kind, h):
        super().__init__()
        self.kind = kind
        if kind == 'gru':
            self.rnn = nn.GRU(h, h, batch_first=True)
        elif kind == 'lstm':
            self.rnn = nn.LSTM(h, h, num_layers=ARCH['lstm']['layers'], batch_first=True)
        elif kind == 'bilstm':
            self.rnn = nn.LSTM(h, ARCH['bilstm']['per_direction'], num_layers=ARCH['bilstm']['layers'],
                               batch_first=True, bidirectional=True)
        elif kind == 'tcn':
            c = ARCH['tcn']
            self.blocks = nn.ModuleList()
            for d in c['dilations']:
                self.blocks.append(nn.ModuleList([nn.Conv1d(h, h, c['kernel'], dilation=d),
                                                  nn.Conv1d(h, h, c['kernel'], dilation=d)]))
            self.pad = [(c['kernel'] - 1) * d for d in c['dilations']]
            self.drop = nn.Dropout(NET['dropout'])
        elif kind == 'transformer':
            c = ARCH['transformer']
            assert c['d_model'] == h
            self.pos = nn.Parameter(torch.zeros(1, CTX, h))
            nn.init.normal_(self.pos, std=.02)
            layer = nn.TransformerEncoderLayer(h, c['heads'], c['feedforward'], c['attention_dropout'],
                                               batch_first=True)
            self.enc = nn.TransformerEncoder(layer, c['layers'], enable_nested_tensor=False)
            self.register_buffer('causal', torch.triu(torch.ones(CTX, CTX, dtype=torch.bool), 1))
        else:
            raise ValueError(kind)

    def forward(self, z, lengths):
        n, t, _ = z.shape
        last = lengths - 1
        if self.kind in ('gru', 'lstm', 'bilstm'):
            packed = nn.utils.rnn.pack_padded_sequence(z, lengths.cpu(), batch_first=True, enforce_sorted=False)
            _, h = self.rnn(packed)
            h = h[0] if isinstance(h, tuple) else h
            # bidireccional: estado final hacia adelante (llega a la ventana actual) y hacia atrás (recorre
            # desde la ventana actual a la más antigua); ambos solo usan pasado y presente
            return torch.cat([h[-2], h[-1]], dim=1) if self.kind == 'bilstm' else h[-1]
        if self.kind == 'tcn':
            x = z.transpose(1, 2)
            for (c1, c2), p in zip(self.blocks, self.pad):
                y = self.drop(Fn.relu(c1(Fn.pad(x, (p, 0)))))
                y = self.drop(Fn.relu(c2(Fn.pad(y, (p, 0)))))
                x = Fn.relu(x + y)
            return x.transpose(1, 2)[torch.arange(n), last]
        pad = torch.arange(t)[None, :] >= lengths[:, None]
        y = self.enc(z + self.pos[:, :t], mask=self.causal[:t, :t], src_key_padding_mask=pad)
        return y[torch.arange(n), last]


class Net(nn.Module):
    def __init__(self, kind, d):
        super().__init__()
        h = NET['hidden']
        self.inp = nn.Sequential(nn.Linear(d, h), nn.ReLU())
        self.body = Body(kind, h)
        self.out = nn.Sequential(nn.Dropout(NET['dropout']), nn.Linear(h, 1))

    def forward(self, x, lengths):
        return self.out(self.body(self.inp(x), lengths)).squeeze(-1)


def fit_net(kind, x, l, y, w, seed):
    torch.manual_seed(seed)
    np.random.seed(seed)
    net = Net(kind, x.shape[2])
    opt = torch.optim.AdamW(net.parameters(), lr=NET['lr'], weight_decay=NET['weight_decay'])
    X, L, Y, W = map(torch.from_numpy, [x, l, y.astype('float32'), w.astype('float32')])
    loss = nn.BCEWithLogitsLoss(reduction='none')
    gen = torch.Generator().manual_seed(seed)
    for _ in range(NET['epochs']):
        net.train()
        for b in torch.randperm(len(X), generator=gen).split(NET['batch']):
            opt.zero_grad()
            v = (loss(net(X[b], L[b]), Y[b]) * W[b]).mean()
            v.backward()
            opt.step()
    return net


@torch.no_grad()
def predict(net, x, l):
    net.eval()
    X, L = torch.from_numpy(x), torch.from_numpy(l)
    return np.concatenate([torch.sigmoid(net(X[b], L[b])).numpy() for b in torch.arange(len(X)).split(2048)])


# ---------------------------------------------------------------- fases
def plan():
    return json.loads((OUT / 'protocolo.json').read_text())


def inputs():
    paths = [Path(__file__), ROOT / 'scripts/cierre_experimental_v3.py', ROOT / 'scripts/cierre_final_41p.py',
             ROOT / 'scripts/reapertura_41p.py', ROOT / 'scripts/atencion_binaria.py', R.OUT / 'protocolo.json',
             V3.SOURCE, V3.PARTS, V3.LABELS_ACT, V3.TEACHER, *V3.SPATIAL]
    return {str(p.relative_to(ROOT)): digest(p) for p in paths}


def timing():
    """Mide el tiempo de un grupo con datos sintéticos del mismo tamaño. No usa etiquetas ni calcula métricas."""
    torch.set_num_threads(THREADS)
    rng = np.random.default_rng(0)
    for task in F.LEAVES:
        T = V3.Task(V3.load_data(), task)
        n, d = int(len(T.lab) * 7 / 8), len(T.cols)
        x = rng.standard_normal((n, CTX, d)).astype('float32')
        l = rng.integers(1, CTX + 1, n).astype(np.int64)
        y, w = rng.integers(0, 2, n), np.ones(n)
        for kind in NETS:
            t0 = time.time()
            NET_ep = NET['epochs']
            NET['epochs'] = 1
            fit_net(kind, x, l, y, w, 1)
            NET['epochs'] = NET_ep
            s = time.time() - t0
            print(f'{task:10s} {kind:12s} {n} filas, d={d}: {s:6.1f} s/época → '
                  f'{s * NET_ep * len(NET["seeds"]) * 8 * len(REP_SEEDS) / 3600:5.1f} h para 5 particiones', flush=True)


def prepare():
    OUT.mkdir(exist_ok=False)
    rp = R.plan()
    people = sorted(pd.read_csv(V3.PARTS).query("split in ['train','validation','test']").participant)
    assert len(people) == 41 and all(sorted(sum(rp['folds_rep'][str(s)], [])) == people for s in REP_SEEDS)
    write(OUT / 'protocolo.json', dict(
        created_utc=pd.Timestamp.now(tz='UTC').isoformat(),
        approval='Mario aprueba el 14-12-2026 el borrador documentacion/Borrador_Protocolo_Modelos_Temporales_'
                 '14-12-2026.md con las recomendaciones (4 arquitecturas, hiperparámetros fijos, 5 particiones, '
                 'ambas tareas). Registrado antes de correr; se ejecuta una vez.',
        inputs=inputs(), leaves=F.LEAVES, hgb=V3.HGB, net=NET, arch=ARCH, context=CTX, models=MODELS,
        folds_rep=rp['folds_rep'], margin=F.MARGIN, init_seed='semillas 1, 2 y 3 por grupo, promedio de probabilidades',
        confirmatory=dict(tests=[c[0] for c in CONFIRMATORY], tasks=list(F.LEAVES),
                          holm='sobre las 8 pruebas (4 arquitecturas × 2 tareas)',
                          unit='AUC por persona promediada sobre las 5 particiones; diferencia pareada por persona'),
        secondary=dict(tests=[c[0] for c in SECONDARY], p='sin ajustar, descriptivos'),
        descriptive=['AUC media con IC 95 % por modelo y tarea', 'exactitud balanceada con umbral 0,5'],
        inference='IC 95 % y 90 % bootstrap por persona (20000, semilla 20261029). Permutación de signos bilateral '
                  '(200000, semilla 20261116).',
        decision=dict(respaldo='p Holm < 0,05 e IC95 inferior > 0', relevante='además IC95 inferior > 0,02',
                      nulo='IC90 dentro de (−0,02; +0,02)', inferior='IC95 superior < 0 (precede a nulo)',
                      resto='inconcluso'),
        expectation='En septiembre (diseño anterior, otras etiquetas, 25 personas) LSTM, BiLSTM, TCN y Transformer no '
                    'superaron a la referencia estática; en el cierre la GRU no superó al HGB con historial. Un nulo '
                    'es un resultado esperable.',
        limits='Una configuración por arquitectura, sin búsqueda: un nulo no descarta otra configuración. Las redes '
               'reciben las mismas variables por ventana que el HGB, no la señal cruda. Las 41 personas ya se '
               'consultaron: no es confirmación independiente. Escala por persona con la sesión completa (decisión 6 '
               'abierta). Etiqueta de atención original (decisión 4 abierta). En atención parte de lo que detecta el '
               'EEG es conducta ocular (limpieza ocular, 23-11).'))
    print('Protocolo registrado', OUT / 'protocolo.json')


def verify():
    p = plan()
    for path, h in p['inputs'].items():
        assert digest(ROOT / path) == h, path
    return p


def run(task, seed):
    p = verify()
    dest = OUT / f'pred_{task}_{seed}.csv.gz'
    part = OUT / f'parcial_{task}_{seed}.csv.gz'
    assert not dest.exists()
    torch.set_num_threads(THREADS)
    T = V3.Task(V3.load_data(), task)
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
        for name, kind in [('hgb_c1', 1), ('hgb_c32', CTX)]:
            m = V3.fit_hgb(V3.hgb_matrix(T, Za, Zl, fit, kind), y, w, leaves)
            out[name] = m.predict_proba(V3.hgb_matrix(T, Za, Zl, ev, kind))[:, 1]
        xf, lf = V3.sequences(T, Za, fit, CTX)
        xe, le = V3.sequences(T, Za, ev, CTX)
        for kind in NETS:
            out[f'{kind}_c{CTX}'] = np.mean([predict(fit_net(kind, xf, lf, y, w, s), xe, le) for s in NET['seeds']],
                                            axis=0)
        preds += [base.assign(prob=v, strategy=n, fold=k, seed=seed) for n, v in out.items()]
        pd.concat(preds).to_csv(part, index=False)
        print(task, seed, 'grupo', k, time.strftime('%H:%M'), flush=True)
    pd.concat(preds).to_csv(dest, index=False)
    part.unlink()


def report():
    p = verify()
    rows, desc = [], []
    for task in F.LEAVES:
        pred = pd.concat([pd.read_csv(OUT / f'pred_{task}_{s}.csv.gz') for s in REP_SEEDS])
        assert set(pred.strategy) == set(MODELS)
        pa, ba = [], []
        for (s, strat, person), g in pred.groupby(['seed', 'strategy', 'participant']):
            if g.y.nunique() == 2:
                pa.append(dict(seed=s, strategy=strat, participant=person, auc=roc_auc_score(g.y, g.prob),
                               ba=balanced_accuracy_score(g.y, g.prob >= .5)))
        pa = pd.DataFrame(pa)
        per = pa.groupby(['participant', 'strategy'])[['auc', 'ba']].mean().reset_index()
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
                                 low90=lo90, high90=hi90, p=F.sign_flip(d), improved=int((d > 0).sum()),
                                 people=len(d)))
    res = pd.DataFrame(rows)
    prim = res.role.eq('principal')
    res.loc[prim, 'p_holm'] = R.holm(res.loc[prim, 'p'].to_numpy())
    res['decision'] = [F.decide(r.delta, r.low95, r.high95, r.low90, r.high90,
                                r.p_holm if r.role == 'principal' else
                                (r.p if r.p < .05 else 1)) for r in res.itertuples()]
    res.to_csv(OUT / 'contrastes.csv', index=False)
    pd.DataFrame(desc).to_csv(OUT / 'descriptivos.csv', index=False)
    print(pd.DataFrame(desc).to_string(index=False))
    print(res.to_string(index=False))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('phase', choices=['timing', 'prepare', 'run', 'report'])
    ap.add_argument('--task', choices=list(F.LEAVES))
    ap.add_argument('--seed', type=int, choices=REP_SEEDS)
    a = ap.parse_args()
    with threadpool_limits(limits=THREADS):
        if a.phase == 'run':
            run(a.task, a.seed)
        else:
            globals()[a.phase]()
