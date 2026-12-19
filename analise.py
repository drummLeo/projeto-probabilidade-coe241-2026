"""
Projeto do Curso - COE241/COS868 - Probabilidade e Estatística (2026)
Análise do dataset M-Lab NDT: EDA, Máxima Verossimilhança, Inferência Bayesiana
e Testes de Razão de Verossimilhança.

Uso:
    python analise.py caminho/para/ndt_tests_corrigido.csv [pasta_de_saida]

Saídas (na pasta de saída, padrão ./saida):
    figuras/*.png        gráficos usados no relatório
    tabelas/*.csv        tabelas de estatísticas descritivas
    resultados.json      todos os números usados no relatório

Unidades usadas na análise (só para deixar os números legíveis):
    throughput em Mbps (bps / 1e6), RTT em milissegundos (s * 1e3),
    perda em percentual (como no arquivo).
"""

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import optimize, special, stats

# ---------------------------------------------------------------------------
# Escolhas do trabalho (mude aqui para refazer tudo com outras entidades)
# ---------------------------------------------------------------------------
ENTIDADES_MODELAGEM = [("client", "client13"), ("client", "client12")]  # Partes 3.1 a 3.3
PAR_LRT = ("server", "server01", "server04")       # Parte 2 (teste principal)
PAR_LRT_CONTROLE = ("server", "server04", "server05")  # par de controle (parecidos)
FRACAO_TREINO = 0.70      # divisão cronológica treino/teste
N_PACOTES = 1000          # n_t fixo para converter fração de perda em contagem
ALFA = 0.05
SEMENTE = 241

VARS = {
    "dl": "Throughput de download (Mbps)",
    "ul": "Throughput de upload (Mbps)",
    "rd": "RTT de download (ms)",
    "ru": "RTT de upload (ms)",
    "loss": "Perda de pacotes (%)",
}
MODELO = {"dl": "gamma", "ul": "gamma", "rd": "normal", "ru": "normal", "loss": "binomial"}
QUANTIS = [0.01, 0.10, 0.90, 0.99]


# ---------------------------------------------------------------------------
# 1. Leitura e pré-processamento
# ---------------------------------------------------------------------------
def carregar(caminho):
    df = pd.read_csv(caminho)
    bruto = len(df)
    df["timestamp"] = pd.to_datetime(df["timestamp"].str[:19])
    colunas = ["download_throughput_bps", "rtt_download_sec", "upload_throughput_bps",
               "rtt_upload_sec", "packet_loss_percent"]
    # O valor -1 (ou -0.001 no RTT) marca medição ausente: vira NaN só naquela variável
    ausentes = {}
    for c in colunas:
        mask = df[c] < 0
        ausentes[c] = int(mask.sum())
        df.loc[mask, c] = np.nan
    df["dl"] = df["download_throughput_bps"] / 1e6
    df["ul"] = df["upload_throughput_bps"] / 1e6
    df["rd"] = df["rtt_download_sec"] * 1e3
    df["ru"] = df["rtt_upload_sec"] * 1e3
    df["loss"] = df["packet_loss_percent"]
    df = df.sort_values("timestamp").reset_index(drop=True)
    info = {
        "linhas": bruto,
        "ausentes_por_coluna": ausentes,
        "inicio": str(df["timestamp"].min()),
        "fim": str(df["timestamp"].max()),
        "n_clientes": int(df["client"].nunique()),
        "n_servidores": int(df["server"].nunique()),
        "testes_por_servidor": df["server"].value_counts().sort_index().to_dict(),
        "testes_por_cliente": df["client"].value_counts().sort_index().to_dict(),
        "zeros_perda": int((df["loss"] == 0).sum()),
    }
    return df, info


# ---------------------------------------------------------------------------
# 2. Estatísticas descritivas
# ---------------------------------------------------------------------------
def descritivas(df, grupo, var):
    g = df.groupby(grupo)[var]
    t = pd.DataFrame({
        "n": g.count(),
        "media": g.mean(),
        "mediana": g.median(),
        "variancia": g.var(ddof=1),
        "desvio": g.std(ddof=1),
    })
    for q in QUANTIS:
        t[f"q{q:g}"] = g.quantile(q)
    return t


# ---------------------------------------------------------------------------
# 3. Estimadores de Máxima Verossimilhança
# ---------------------------------------------------------------------------
def mle_normal(y):
    """mu = média amostral; sigma^2 = (1/n) soma (y - média)^2 (divide por n, não n-1)."""
    mu = y.mean()
    return {"mu": mu, "sigma2": np.mean((y - mu) ** 2)}


def mle_gamma(y):
    """Gamma(k, beta) com beta = taxa. Derivando a log-verossimilhança:
    d/dbeta = 0  ->  beta = k / média
    d/dk    = 0  ->  log k - digamma(k) = log(média) - média(log y)
    A segunda equação não tem solução fechada: resolvemos numericamente (brentq)."""
    s = np.log(y.mean()) - np.mean(np.log(y))
    k = optimize.brentq(lambda k: np.log(k) - special.digamma(k) - s, 1e-6, 1e7)
    return {"k": k, "beta": k / y.mean()}


def perda_em_contagem(loss_percent, n=N_PACOTES):
    return np.round(loss_percent / 100 * n).astype(int)


def mle_binomial(x, n=N_PACOTES):
    """p = (total de perdas) / (total de pacotes) = média(x) / n."""
    return {"p": x.sum() / (n * len(x)), "n_t": n}


def loglik_gamma_comum(k, grupos):
    """log-verossimilhança com shape k comum e taxa própria em cada grupo (beta_g = k / média_g)."""
    total = 0.0
    for y in grupos:
        b = k / y.mean()
        total += np.sum(stats.gamma.logpdf(y, a=k, scale=1 / b))
    return total


# ---------------------------------------------------------------------------
# 4. Gráficos
# ---------------------------------------------------------------------------
def fig_hist_box_scatter(df, ents, pasta):
    nomes = [n for _, n in ents]
    sub = {n: df[df[g] == n] for g, n in ents}
    # Histogramas: uma figura por entidade, 5 painéis
    for n in nomes:
        fig, axs = plt.subplots(1, 5, figsize=(17, 3.2))
        for ax, v in zip(axs, VARS):
            ax.hist(sub[n][v].dropna(), bins=50, color="#3b6ea5", edgecolor="white", linewidth=0.3)
            ax.set_title(VARS[v], fontsize=9)
            ax.tick_params(labelsize=8)
        axs[0].set_ylabel("frequência")
        fig.suptitle(f"Histogramas - {n}", fontsize=11)
        fig.tight_layout()
        fig.savefig(pasta / f"hist_{n}.png", dpi=150)
        plt.close(fig)
    # Boxplots lado a lado
    fig, axs = plt.subplots(1, 5, figsize=(17, 3.4))
    for ax, v in zip(axs, VARS):
        ax.boxplot([sub[n][v].dropna() for n in nomes], tick_labels=nomes, showfliers=True,
                   flierprops={"markersize": 2, "alpha": 0.4})
        ax.set_title(VARS[v], fontsize=9)
        ax.tick_params(labelsize=8)
    fig.suptitle("Boxplots - " + " x ".join(nomes), fontsize=11)
    fig.tight_layout()
    fig.savefig(pasta / "boxplots.png", dpi=150)
    plt.close(fig)
    # Scatter: RTT de download x throughput de download, cor por servidor
    fig, axs = plt.subplots(1, len(nomes), figsize=(12, 4.2))
    servidores = sorted(df["server"].unique())
    cores = plt.cm.tab10(np.linspace(0, 1, 10))
    for ax, n in zip(axs, nomes):
        for i, s in enumerate(servidores):
            d = sub[n][sub[n]["server"] == s]
            ax.scatter(d["rd"], d["dl"], s=6, alpha=0.6, color=cores[i], label=s)
        ax.set_xlabel(VARS["rd"])
        ax.set_ylabel(VARS["dl"])
        ax.set_title(n)
    axs[-1].legend(fontsize=7, markerscale=2)
    fig.tight_layout()
    fig.savefig(pasta / "scatter_rtt_throughput.png", dpi=150)
    plt.close(fig)


def fig_ajuste(y, var, params, nome, pasta):
    """Histograma + densidade/massa ajustada e QQ plot."""
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.6))
    m = MODELO[var]
    if m == "binomial":
        x = y
        dist = stats.binom(params["n_t"], params["p"])
        ks = np.arange(0, x.max() + 1)
        a1.hist(x, bins=np.arange(-0.5, x.max() + 1.5, max(1, int(x.max() / 60))),
                density=True, color="#9bb7d4", edgecolor="white", linewidth=0.3, label="dados")
        a1.plot(ks, dist.pmf(ks), "r-", lw=1.5, label=f"Binomial(n={params['n_t']}, p={params['p']:.4f})")
        a1.set_xlabel(f"perdas em {params['n_t']} pacotes")
    else:
        if m == "gamma":
            dist = stats.gamma(a=params["k"], scale=1 / params["beta"])
            rot = f"Gamma(k={params['k']:.2f}, β={params['beta']:.4g})"
        else:
            dist = stats.norm(params["mu"], np.sqrt(params["sigma2"]))
            rot = f"Normal(μ={params['mu']:.2f}, σ²={params['sigma2']:.2f})"
        xs = np.linspace(min(y.min(), dist.ppf(0.001)), max(y.max(), dist.ppf(0.999)), 400)
        a1.hist(y, bins=50, density=True, color="#9bb7d4", edgecolor="white", linewidth=0.3, label="dados")
        a1.plot(xs, dist.pdf(xs), "r-", lw=1.5, label=rot)
        a1.set_xlabel(VARS[var])
    a1.set_title(f"{nome}: histograma e modelo (MLE)", fontsize=9)
    a1.legend(fontsize=7)
    # QQ plot: quantis amostrais x quantis teóricos do modelo ajustado
    ys = np.sort(y)
    probs = (np.arange(1, len(ys) + 1) - 0.5) / len(ys)
    teor = dist.ppf(probs)
    a2.scatter(teor, ys, s=5, alpha=0.6)
    lim = [min(teor.min(), ys.min()), max(teor.max(), ys.max())]
    a2.plot(lim, lim, "r--", lw=1)
    a2.set_xlabel("quantis teóricos (modelo MLE)")
    a2.set_ylabel("quantis observados")
    a2.set_title(f"{nome}: QQ plot", fontsize=9)
    fig.tight_layout()
    fig.savefig(pasta / f"ajuste_{nome}_{var}.png", dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------------------
# 5. Inferência Bayesiana (priors conjugadas)
# ---------------------------------------------------------------------------
def bayes_normal(treino, teste, sigma2, mu0, tau02):
    n, rbar = len(treino), treino.mean()
    tau2n = 1 / (1 / tau02 + n / sigma2)                 # eq. (4)
    mun = tau2n * (mu0 / tau02 + n * rbar / sigma2)        # eq. (5)
    pred = stats.norm(mun, np.sqrt(sigma2 + tau2n))       # eq. (6)
    return {
        "prior": {"mu0": mu0, "tau02": tau02},
        "posterior": {"mu_n": mun, "tau2_n": tau2n},
        "param_bayes": mun, "param_mle_treino": rbar, "nome_param": "mu",
        "pred_media": mun, "pred_var": sigma2 + tau2n,
        "teste_media": teste.mean(), "teste_var": teste.var(ddof=1),
        "cobertura95": float(np.mean((teste >= pred.ppf(0.025)) & (teste <= pred.ppf(0.975)))),
        "n_treino": n, "n_teste": len(teste),
    }


def bayes_gamma(treino, teste, k, a0, b0):
    n = len(treino)
    an = a0 + n * k                                         # eq. (20)
    bn = b0 + treino.sum()                                  # eq. (21)
    pred = stats.betaprime(a=k, b=an, scale=bn)            # eq. (23)
    return {
        "prior": {"a0": a0, "b0": b0},
        "posterior": {"a_n": an, "b_n": bn, "E_beta": an / bn, "Var_beta": an / bn ** 2},
        "param_bayes": an / bn, "param_mle_treino": k / treino.mean(), "nome_param": "beta",
        "pred_media": k * bn / (an - 1),                                   # eq. (24)
        "pred_var": k * (k + an - 1) * bn ** 2 / ((an - 1) ** 2 * (an - 2)),  # eq. (25)
        "teste_media": teste.mean(), "teste_var": teste.var(ddof=1),
        "cobertura95": float(np.mean((teste >= pred.ppf(0.025)) & (teste <= pred.ppf(0.975)))),
        "n_treino": n, "n_teste": len(teste),
    }


def bayes_binomial(xtreino, xteste, a0, b0, n_t=N_PACOTES):
    xtot, ntot = xtreino.sum(), n_t * len(xtreino)
    an, bn = a0 + xtot, b0 + (ntot - xtot)                  # eqs. (10) e (11)
    pred = stats.betabinom(n_t, an, bn)                     # eq. (12)
    return {
        "prior": {"a0": a0, "b0": b0},
        "posterior": {"a_n": an, "b_n": bn, "x_tot": int(xtot), "n_tot": int(ntot)},
        "param_bayes": an / (an + bn), "param_mle_treino": xtot / ntot, "nome_param": "p",
        "pred_media": n_t * an / (an + bn),                                        # eq. (13)
        "pred_var": n_t * an * bn * (an + bn + n_t) / ((an + bn) ** 2 * (an + bn + 1)),  # eq. (14)
        "teste_media": xteste.mean(), "teste_var": xteste.var(ddof=1),
        "cobertura95": float(np.mean((xteste >= pred.ppf(0.025)) & (xteste <= pred.ppf(0.975)))),
        "n_treino": len(xtreino), "n_teste": len(xteste),
    }


def fig_preditiva(treino, teste, var, res, params_mle, nome, pasta, n_t=N_PACOTES):
    fig, ax = plt.subplots(figsize=(6, 3.4))
    m = MODELO[var]
    post = res["fraca"]["posterior"]
    if m == "binomial":
        an, bn = post["a_n"], post["b_n"]
        pred = stats.betabinom(n_t, an, bn)
        ks = np.arange(0, max(teste.max(), pred.ppf(0.999)) + 1)
        ax.hist(teste, bins=np.arange(-0.5, ks.max() + 1.5, max(1, int(ks.max() / 60))), density=True,
                color="#c9d9a8", edgecolor="white", label="teste (observado)")
        ax.plot(ks, pred.pmf(ks), "k-", lw=1.5, label="preditiva Beta-Binomial")
        ax.set_xlabel(f"perdas em {n_t} pacotes")
    else:
        if m == "gamma":
            pred = stats.betaprime(a=params_mle["k"], b=post["a_n"], scale=post["b_n"])
        else:
            pred = stats.norm(post["mu_n"], np.sqrt(params_mle["sigma2"] + post["tau2_n"]))
        xs = np.linspace(min(teste.min(), pred.ppf(0.001)), max(teste.max(), pred.ppf(0.999)), 400)
        ax.hist(teste, bins=50, density=True, color="#c9d9a8", edgecolor="white", label="teste (observado)")
        ax.plot(xs, pred.pdf(xs), "k-", lw=1.5, label="preditiva a posteriori")
        ax.set_xlabel(VARS[var])
    ax.set_title(f"{nome}: preditiva (treino) x dados de teste", fontsize=9)
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(pasta / f"preditiva_{nome}_{var}.png", dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------------------
# 6. Testes de razão de verossimilhança
# ---------------------------------------------------------------------------
def lrt_gamma(yA, yB):
    """H0: beta_A = beta_B. k comum estimado por MLE no modelo com duas taxas
    (maximizando a verossimilhança perfilada em k)."""
    res = optimize.minimize_scalar(lambda lk: -loglik_gamma_comum(np.exp(lk), [yA, yB]),
                                   bounds=(-10, 12), method="bounded")
    k = float(np.exp(res.x))
    nA, nB = len(yA), len(yB)
    ybar, ya, yb = np.concatenate([yA, yB]).mean(), yA.mean(), yB.mean()
    W = 2 * k * (nA * np.log(ybar / ya) + nB * np.log(ybar / yb))
    # conferência: -2 log Lambda calculado direto pelas log-verossimilhanças
    l1 = loglik_gamma_comum(k, [yA, yB])
    b0 = k / ybar
    l0 = np.sum(stats.gamma.logpdf(np.concatenate([yA, yB]), a=k, scale=1 / b0))
    crit = stats.chi2.ppf(1 - ALFA, 1)
    return {"k": k, "nA": nA, "nB": nB, "media_A": ya, "media_B": yb, "media_conjunta": ybar,
            "beta_A": k / ya, "beta_B": k / yb, "beta_H0": b0,
            "W": W, "W_conferencia": 2 * (l1 - l0), "critico": crit,
            "p_valor": float(stats.chi2.sf(W, 1)), "rejeita_H0": bool(W > crit)}


def lrt_normal(yA, yB):
    """H0: mu_A = mu_B. sigma^2 = MLE da variância comum no modelo com duas médias
    (soma dos quadrados dentro dos grupos / n)."""
    nA, nB = len(yA), len(yB)
    sigma2 = (np.sum((yA - yA.mean()) ** 2) + np.sum((yB - yB.mean()) ** 2)) / (nA + nB)
    W = (nA * nB / (nA + nB)) * (yA.mean() - yB.mean()) ** 2 / sigma2
    crit = stats.chi2.ppf(1 - ALFA, 1)
    return {"sigma2": sigma2, "nA": nA, "nB": nB, "media_A": yA.mean(), "media_B": yB.mean(),
            "W": W, "critico": crit, "p_valor": float(stats.chi2.sf(W, 1)), "rejeita_H0": bool(W > crit)}


# ---------------------------------------------------------------------------
# Programa principal
# ---------------------------------------------------------------------------
def main(caminho_csv, pasta_saida="saida"):
    np.random.seed(SEMENTE)
    out = Path(pasta_saida)
    (out / "figuras").mkdir(parents=True, exist_ok=True)
    (out / "tabelas").mkdir(parents=True, exist_ok=True)
    figs = out / "figuras"

    df, info = carregar(caminho_csv)
    R = {"dataset": info, "config": {
        "entidades_modelagem": ENTIDADES_MODELAGEM, "par_lrt": PAR_LRT,
        "par_lrt_controle": PAR_LRT_CONTROLE, "fracao_treino": FRACAO_TREINO,
        "n_pacotes": N_PACOTES, "alfa": ALFA}}

    # --- EDA: tabelas por cliente e por servidor, para cada variável
    R["descritivas"] = {}
    for grupo in ["client", "server"]:
        R["descritivas"][grupo] = {}
        for v in VARS:
            t = descritivas(df, grupo, v)
            t.to_csv(out / "tabelas" / f"descritivas_{grupo}_{v}.csv", float_format="%.4f")
            R["descritivas"][grupo][v] = t.reset_index().to_dict(orient="records")
    R["descritivas_geral"] = {v: {"media": df[v].mean(), "mediana": df[v].median(),
                                  "desvio": df[v].std(), **{f"q{q:g}": df[v].quantile(q) for q in QUANTIS}}
                              for v in VARS}

    # Medianas por par cliente x servidor (mostra o efeito do caminho de rede)
    R["pares"] = {}
    for v in ["rd", "dl", "loss"]:
        piv = df.pivot_table(index="client", columns="server", values=v,
                             aggfunc="mean" if v == "loss" else "median")
        piv.to_csv(out / "tabelas" / f"pares_cliente_servidor_{v}.csv", float_format="%.2f")
        R["pares"][v] = {c: piv.loc[c].to_dict() for c in piv.index}

    fig_hist_box_scatter(df, ENTIDADES_MODELAGEM, figs)

    # --- MLE e Bayes para cada entidade escolhida
    R["mle"], R["bayes"] = {}, {}
    for grupo, nome in ENTIDADES_MODELAGEM:
        sub = df[df[grupo] == nome].sort_values("timestamp")
        R["mle"][nome], R["bayes"][nome] = {}, {}
        for v in VARS:
            y = sub[v].dropna().to_numpy()
            m = MODELO[v]
            if m == "gamma":
                p = mle_gamma(y)
            elif m == "normal":
                p = mle_normal(y)
            else:
                y = perda_em_contagem(y)
                p = mle_binomial(y)
            fig_ajuste(y, v, p, nome, figs)
            R["mle"][nome][v] = {**p, "n": len(y), "modelo": m}

            # divisão cronológica: primeiros 70% para treino, últimos 30% para teste
            corte = int(np.floor(FRACAO_TREINO * len(y)))
            tr, te = y[:corte], y[corte:]
            if m == "normal":
                s2 = p["sigma2"]  # sigma^2 = MLE da Seção 3.2 (como pede o enunciado)
                fraca = bayes_normal(tr, te, s2, mu0=100.0, tau02=100.0 ** 2)
                # prior informativa e "errada": centrada em 200 ms, com o mesmo peso dos dados
                forte = bayes_normal(tr, te, s2, mu0=200.0, tau02=s2 / len(tr))
            elif m == "gamma":
                k = p["k"]  # k = MLE da Seção 3.2
                # fraca: equivale a 1 observação fictícia de 500 Mbps
                fraca = bayes_gamma(tr, te, k, a0=1 * k, b0=1 * 500.0)
                # forte e "errada": tantas observações fictícias quanto o treino, todas de 100 Mbps
                forte = bayes_gamma(tr, te, k, a0=len(tr) * k, b0=len(tr) * 100.0)
            else:
                fraca = bayes_binomial(tr, te, a0=1.0, b0=1.0)  # Beta(1,1) = uniforme
                ntot = N_PACOTES * len(tr)
                forte = bayes_binomial(tr, te, a0=0.20 * ntot, b0=0.80 * ntot)  # média 20%, peso = dados
            R["bayes"][nome][v] = {"fraca": fraca, "forte": forte}
            fig_preditiva(tr, te, v, R["bayes"][nome][v], p, nome, figs)

    # --- LRT
    def par(cfg):
        grupo, a, b = cfg
        dA, dB = df[df[grupo] == a], df[df[grupo] == b]
        r = {}
        for v in ["dl", "ul"]:
            r[v] = lrt_gamma(dA[v].dropna().to_numpy(), dB[v].dropna().to_numpy())
        for v in ["rd", "ru"]:
            r[v] = lrt_normal(dA[v].dropna().to_numpy(), dB[v].dropna().to_numpy())
        return r
    R["lrt"] = par(PAR_LRT)
    R["lrt_controle"] = par(PAR_LRT_CONTROLE)

    # boxplot do par do LRT
    grupo, a, b = PAR_LRT
    _, c1, c2 = PAR_LRT_CONTROLE
    nomes = list(dict.fromkeys([a, b, c1, c2]))
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.4))
    for ax, v in zip(axs, ["dl", "rd"]):
        ax.boxplot([df[df[grupo] == n][v].dropna() for n in nomes], tick_labels=nomes,
                   flierprops={"markersize": 2, "alpha": 0.4})
        ax.set_title(VARS[v], fontsize=9)
    fig.tight_layout()
    fig.savefig(figs / "boxplot_lrt.png", dpi=150)
    plt.close(fig)

    # boxplots por servidor (EDA geral)
    fig, axs = plt.subplots(1, 3, figsize=(15, 3.4))
    servs = sorted(df["server"].unique())
    for ax, v in zip(axs, ["dl", "rd", "loss"]):
        ax.boxplot([df[df["server"] == s][v].dropna() for s in servs], tick_labels=servs,
                   flierprops={"markersize": 2, "alpha": 0.3})
        ax.set_title(VARS[v] + " por servidor", fontsize=9)
        ax.tick_params(labelsize=7)
    fig.tight_layout()
    fig.savefig(figs / "boxplot_servidores.png", dpi=150)
    plt.close(fig)
    fig, axs = plt.subplots(1, 3, figsize=(15, 3.4))
    clis = sorted(df["client"].unique())
    for ax, v in zip(axs, ["dl", "rd", "loss"]):
        ax.boxplot([df[df["client"] == c][v].dropna() for c in clis], tick_labels=[c[-2:] for c in clis],
                   flierprops={"markersize": 2, "alpha": 0.3})
        ax.set_title(VARS[v] + " por cliente", fontsize=9)
        ax.set_xlabel("cliente")
        ax.tick_params(labelsize=7)
    fig.tight_layout()
    fig.savefig(figs / "boxplot_clientes.png", dpi=150)
    plt.close(fig)

    with open(out / "resultados.json", "w") as f:
        json.dump(R, f, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    print("ok:", out.resolve())


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "saida")
