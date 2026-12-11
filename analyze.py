"""Analisa os resultados em results/: accuracy, intervalos, testes estatisticos,
grafico e casos errados (para a analise de erros do relatorio).

Uso:
  python analyze.py                      # le a pasta results/
  python analyze.py --dir results --chance 0.5 --sample 5

Gera dentro da pasta:
  analysis.md        tabelas (accuracy, comparacoes, casos dificeis)
  accuracy.png       grafico de barras com intervalos de confianca
  hard_cases.csv     quantas combinacoes modelo+estrategia falharam cada caso
  error_samples.md   exemplos de respostas erradas para classificar a mao
"""
import argparse
import csv
import glob
import json
import math
import os
import random
import statistics as st
from collections import defaultdict
from itertools import combinations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ORDER = ["direct", "cot", "detective"]
COLORS = {"direct": "#4C78A8", "cot": "#F58518", "detective": "#54A24B"}


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def binom_p(k, n, p0=0.5):
    """p-valor bilateral exato do teste binomial (acertos vs acaso)."""
    pmf = lambda x: math.comb(n, x) * p0 ** x * (1 - p0) ** (n - x)
    obs = pmf(k)
    return min(1.0, sum(pmf(x) for x in range(n + 1) if pmf(x) <= obs + 1e-12))


def mcnemar(a, b):
    """a, b: {id: correto}. Devolve (so_b_acerta, so_a_acerta, p exato)."""
    ids = set(a) & set(b)
    only_b = sum(1 for i in ids if not a[i] and b[i])
    only_a = sum(1 for i in ids if a[i] and not b[i])
    n = only_a + only_b
    if n == 0:
        return only_b, only_a, 1.0
    k = min(only_a, only_b)
    p = min(1.0, 2 * sum(math.comb(n, x) for x in range(k + 1)) / 2 ** n)
    return only_b, only_a, p


def load(folder):
    data = {}
    for path in glob.glob(os.path.join(folder, "*__*.jsonl")):
        base = os.path.basename(path)[:-len(".jsonl")]
        model, strat = base.rsplit("__", 1)
        if strat not in ORDER:
            continue
        recs = {}
        with open(path, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    r = json.loads(line)
                    recs[r["id"]] = r
        data[(model, strat)] = recs
    return data


def letter(i):
    return "?" if i is None else "ABCDEFGH"[i]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="results")
    ap.add_argument("--chance", type=float, default=0.5)
    ap.add_argument("--sample", type=int, default=8, help="erros a mostrar por modelo+estrategia (sorteados)")
    ap.add_argument("--seed", type=int, default=0, help="semente do sorteio de erros")
    args = ap.parse_args()

    data = load(args.dir)
    if not data:
        raise SystemExit(f"Sem ficheiros *__*.jsonl em {args.dir}/")
    models = sorted({m for m, _ in data})
    strats = [s for s in ORDER if any(s == k[1] for k in data)]
    out = []

    # 1. accuracy
    out.append("## Accuracy por modelo e estrategia\n")
    out.append(f"Acaso = {args.chance:.2f}. IC = intervalo de confianca a 95% (Wilson); "
               "p = teste binomial exato contra o acaso.\n")
    out.append("| Modelo | Estrategia | n | Acertos | Accuracy | IC 95% | p (vs acaso) | Sem resposta | Tempo mediano (s) |")
    out.append("|---|---|---|---|---|---|---|---|---|")
    stats = {}
    for m in models:
        for s in strats:
            recs = data.get((m, s))
            if not recs:
                continue
            n = len(recs)
            k = sum(1 for r in recs.values() if r["correct"])
            lo, hi = wilson(k, n)
            unparsed = sum(1 for r in recs.values() if r["pred"] is None)
            med = st.median(r.get("seconds", 0) for r in recs.values())
            stats[(m, s)] = (k / n, lo, hi)
            out.append(f"| {m} | {s} | {n} | {k} | {k / n:.2f} | [{lo:.2f}, {hi:.2f}] | "
                       f"{binom_p(k, n, args.chance):.3f} | {unparsed} | {med:.1f} |")

    # 1b. vies de posicao
    out.append("\n## Distribuicao das respostas (vies de posicao)\n")
    out.append("Se um modelo responde quase sempre A (ou quase sempre B), pode estar a adivinhar pela posicao. "
               "As duas ultimas colunas dao a taxa de acerto quando a resposta certa era A e quando era B.\n")
    out.append("| Modelo | Estrategia | Resp. A | Resp. B | Sem resposta | Certa=A | Certa=B | Acerto se certa=A | Acerto se certa=B |")
    out.append("|---|---|---|---|---|---|---|---|---|")
    for m in models:
        for s in strats:
            recs = data.get((m, s))
            if not recs:
                continue
            rs = list(recs.values())
            pa = sum(1 for r in rs if r["pred"] == 0)
            pb = sum(1 for r in rs if r["pred"] == 1)
            pn = sum(1 for r in rs if r["pred"] is None)
            ga = [r for r in rs if r["gold"] == 0]
            gb = [r for r in rs if r["gold"] == 1]
            ra = sum(1 for r in ga if r["correct"]) / len(ga) if ga else float("nan")
            rb = sum(1 for r in gb if r["correct"]) / len(gb) if gb else float("nan")
            out.append(f"| {m} | {s} | {pa} | {pb} | {pn} | {len(ga)} | {len(gb)} | {ra:.2f} | {rb:.2f} |")

    # 2. estrategias dentro de cada modelo
    out.append("\n## Comparacao de estrategias (mesmo modelo, mesmos casos; McNemar exato)\n")
    out.append("| Modelo | A -> B | So B acerta | So A acerta | p |")
    out.append("|---|---|---|---|---|")
    for m in models:
        for a, b in combinations(strats, 2):
            if (m, a) in data and (m, b) in data:
                ca = {i: r["correct"] for i, r in data[(m, a)].items()}
                cb = {i: r["correct"] for i, r in data[(m, b)].items()}
                ob, oa, p = mcnemar(ca, cb)
                out.append(f"| {m} | {a} -> {b} | {ob} | {oa} | {p:.3f} |")

    # 3. modelos entre si
    if len(models) > 1:
        out.append("\n## Comparacao de modelos (mesma estrategia; McNemar exato)\n")
        out.append("| Estrategia | Modelo A -> Modelo B | So B acerta | So A acerta | p |")
        out.append("|---|---|---|---|---|")
        for s in strats:
            for ma, mb in combinations(models, 2):
                if (ma, s) in data and (mb, s) in data:
                    ca = {i: r["correct"] for i, r in data[(ma, s)].items()}
                    cb = {i: r["correct"] for i, r in data[(mb, s)].items()}
                    ob, oa, p = mcnemar(ca, cb)
                    out.append(f"| {s} | {ma} -> {mb} | {ob} | {oa} | {p:.3f} |")

    out.append("\n> Nota: ha muitas comparacoes. Valores de p perto de 0.05 sao indicios, nao provas "
               "(comparacoes multiplas). Com 50 a 100 casos, diferencas abaixo de ~10 pontos "
               "percentuais costumam ser ruido.\n")

    # 4. casos dificeis
    wrong = defaultdict(int)
    total = defaultdict(int)
    for recs in data.values():
        for i, r in recs.items():
            total[i] += 1
            wrong[i] += 0 if r["correct"] else 1
    rows = sorted(((i, wrong[i], total[i]) for i in total), key=lambda x: (-x[1] / x[2], x[0]))
    with open(os.path.join(args.dir, "hard_cases.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "combinacoes_erradas", "combinacoes_totais"])
        w.writerows(rows)
    all_wrong = [i for i, w_, t in rows if w_ == t]
    all_right = [i for i, w_, t in rows if w_ == 0]
    out.append("## Casos dificeis\n")
    out.append(f"- Casos que **todas** as combinacoes modelo+estrategia erraram: {len(all_wrong)} "
               f"({', '.join(all_wrong[:15])}{'...' if len(all_wrong) > 15 else ''})")
    out.append(f"- Casos que todas acertaram: {len(all_right)}")
    out.append("- Lista completa em `hard_cases.csv`. O numero no id e o indice do caso no dataset MuSR.\n")

    with open(os.path.join(args.dir, "analysis.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")

    # 5. exemplos de erros
    with open(os.path.join(args.dir, "error_samples.md"), "w", encoding="utf-8") as f:
        f.write("# Exemplos de respostas erradas (para classificar a mao)\n\n"
                "Sugestao de categorias: ignora uma pista; confunde quem disse o que; "
                "inventa um facto; raciocinio certo mas conclusao errada; formato.\n\n")
        for (m, s), recs in sorted(data.items()):
            errs = sorted((r for r in recs.values() if not r["correct"]), key=lambda r: r["id"])
            errs = random.Random(args.seed).sample(errs, min(args.sample, len(errs)))
            f.write(f"## {m} | {s}\n\n")
            for r in errs:
                tail = (r.get("raw") or "").strip()[-600:]
                f.write(f"### {r['id']}  (certa: {letter(r['gold'])}, modelo: {letter(r['pred'])})\n\n"
                        f"```\n{tail}\n```\n\n")

    # 6. grafico
    fig, ax = plt.subplots(figsize=(8, 4.6))
    width = 0.8 / len(strats)
    for j, s in enumerate(strats):
        xs, ys, lo_err, hi_err = [], [], [], []
        for i, m in enumerate(models):
            if (m, s) in stats:
                acc, lo, hi = stats[(m, s)]
                xs.append(i + (j - (len(strats) - 1) / 2) * width)
                ys.append(acc)
                lo_err.append(acc - lo)
                hi_err.append(hi - acc)
        bars = ax.bar(xs, ys, width * 0.92, yerr=[lo_err, hi_err], capsize=3,
                      color=COLORS[s], label=s, error_kw={"elinewidth": 1, "ecolor": "#333"})
        for x, y in zip(xs, ys):
            ax.text(x, 0.03, f"{y:.0%}", ha="center", va="bottom", fontsize=9, color="white",
                    fontweight="bold")
    ax.axhline(args.chance, color="#555", linestyle="--", linewidth=1)
    ax.text(len(models) - 0.5, args.chance + 0.01, "acaso", ha="right", va="bottom",
            fontsize=9, color="#555")
    ax.set_xticks(range(len(models)))
    ax.set_xticklabels(models)
    ax.set_ylim(0, 1)
    ax.set_ylabel("Accuracy")
    ax.set_title("MuSR (murder mysteries): accuracy por modelo e estrategia (barras: IC 95%)")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(title="Estrategia", frameon=False, loc="upper center",
              bbox_to_anchor=(0.5, -0.1), ncol=len(strats))
    fig.tight_layout()
    fig.savefig(os.path.join(args.dir, "accuracy.png"), dpi=200)

    print("\n".join(out))
    print(f"\nFicheiros gerados em {args.dir}/: analysis.md, accuracy.png, hard_cases.csv, error_samples.md")


if __name__ == "__main__":
    main()