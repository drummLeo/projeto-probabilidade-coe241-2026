"""
Gera o relatório em PDF a partir de saida/resultados.json e saida/figuras/.

Uso:
    python relatorio.py [pasta_de_saida] [arquivo_pdf]

Todos os números do texto vêm de resultados.json (gerado por analise.py),
para que relatório e código fiquem sempre consistentes.
"""

import io
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

PASTA = Path(sys.argv[1] if len(sys.argv) > 1 else "saida")
PDF = sys.argv[2] if len(sys.argv) > 2 else "LeonardoDrummond.pdf"
R = json.load(open(PASTA / "resultados.json"))
FIG = PASTA / "figuras"

# ---------------------------------------------------------------- campos a revisar
AUTORES = "Leonardo Peres Albertazzi Drummond"
LINK_CODIGO = "https://github.com/drummLeo/projeto-probabilidade-coe241-2026"

# ---------------------------------------------------------------- estilos
F = "/usr/share/fonts/truetype/dejavu/"
pdfmetrics.registerFont(TTFont("Sans", F + "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("Sans-B", F + "DejaVuSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("Serif", F + "DejaVuSerif.ttf"))
pdfmetrics.registerFont(TTFont("Serif-B", F + "DejaVuSerif-Bold.ttf"))
pdfmetrics.registerFontFamily("Serif", normal="Serif", bold="Serif-B", italic="Serif", boldItalic="Serif-B")
pdfmetrics.registerFontFamily("Sans", normal="Sans", bold="Sans-B", italic="Sans", boldItalic="Sans-B")

S = {
    "titulo": ParagraphStyle("t", fontName="Serif-B", fontSize=15, leading=19, alignment=TA_CENTER, spaceAfter=6),
    "sub": ParagraphStyle("s", fontName="Serif", fontSize=10, leading=13, alignment=TA_CENTER),
    "h1": ParagraphStyle("h1", fontName="Serif-B", fontSize=13, leading=16, spaceBefore=12, spaceAfter=6, keepWithNext=1),
    "h2": ParagraphStyle("h2", fontName="Serif-B", fontSize=11, leading=14, spaceBefore=8, spaceAfter=4, keepWithNext=1),
    "p": ParagraphStyle("p", fontName="Serif", fontSize=9.5, leading=13, alignment=TA_JUSTIFY, spaceAfter=5),
    "li": ParagraphStyle("li", fontName="Serif", fontSize=9.5, leading=13, leftIndent=14, bulletIndent=4, spaceAfter=2),
    "cap": ParagraphStyle("c", fontName="Serif", fontSize=8.3, leading=10.5, alignment=TA_CENTER, spaceAfter=8,
                          textColor=colors.HexColor("#333333")),
    "cel": ParagraphStyle("cel", fontName="Sans", fontSize=6.8, leading=8.2),
    "revisar": ParagraphStyle("r", fontName="Sans-B", fontSize=9, leading=12, backColor=colors.HexColor("#fff3b0"),
                              borderPadding=4, spaceAfter=8, spaceBefore=4),
}
story = []


def P(t, s="p"):
    story.append(Paragraph(t, S[s]))


def LI(itens):
    for t in itens:
        story.append(Paragraph(t, S["li"], bulletText="•"))


def H1(t):
    story.append(Paragraph(t, S["h1"]))


def H2(t):
    story.append(Paragraph(t, S["h2"]))


def FIGURA(nome, legenda, largura=17):
    from PIL import Image as PI
    w, h = PI.open(FIG / nome).size
    img = Image(str(FIG / nome), width=largura * cm, height=largura * cm * h / w)
    story.append(KeepTogether([img, Paragraph(legenda, S["cap"])]))


def EQ(tex, tamanho=13):
    """Renderiza uma equação (sintaxe mathtext do matplotlib) como imagem."""
    fig = plt.figure(figsize=(0.01, 0.01))
    fig.text(0, 0, f"${tex.replace(chr(92) + 'frac', chr(92) + 'dfrac')}$", fontsize=tamanho)
    buf = io.BytesIO()
    fig.savefig(buf, dpi=250, bbox_inches="tight", pad_inches=0.03, transparent=True)
    plt.close(fig)
    buf.seek(0)
    from PIL import Image as PI
    w, h = PI.open(buf).size
    buf.seek(0)
    img = Image(buf, width=w / 250 * 72 * 0.8, height=h / 250 * 72 * 0.8)
    img.hAlign = "CENTER"
    story.append(img)
    story.append(Spacer(1, 3))


PEND = []


def CAP(par):
    PEND.append(par)


def TABELA(cab, linhas, larguras=None, fonte=7.2, esq=2, legenda=None):
    dados = [cab] + linhas
    t = Table(dados, colWidths=larguras, repeatRows=1, hAlign="CENTER")
    t.setStyle(TableStyle([
        ("FONT", (0, 0), (-1, -1), "Sans", fonte),
        ("FONT", (0, 0), (-1, 0), "Sans-B", fonte),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dde6f0")),
        ("LINEBELOW", (0, 0), (-1, 0), 0.6, colors.black),
        ("LINEABOVE", (0, 0), (-1, 0), 0.6, colors.black),
        ("LINEBELOW", (0, -1), (-1, -1), 0.6, colors.black),
        ("ALIGN", (esq, 0), (-1, -1), "RIGHT"),
        ("ALIGN", (0, 0), (esq - 1, -1), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f5f7fa")]),
        ("TOPPADDING", (0, 0), (-1, -1), 1.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
    ]))
    if PEND:
        story.append(KeepTogether([PEND.pop(), t]))
    elif legenda:
        story.append(KeepTogether([Paragraph(legenda, S["cap"]), t]))
    else:
        story.append(t)


def f(x, d=2):
    """Formata número no padrão brasileiro (vírgula decimal, ponto de milhar)."""
    if x is None:
        return "-"
    if abs(x) >= 1e7:
        s = f"{x:.{max(d, 2)}e}"
        m, e = s.split("e")
        return m.replace(".", ",") + f"×10^{int(e)}"
    s = f"{x:,.{d}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def pct(x, d=1):
    return f(100 * x, d) + "%"


VN = {"dl": "Throughput download (Mbps)", "ul": "Throughput upload (Mbps)", "rd": "RTT download (ms)",
      "ru": "RTT upload (ms)", "loss": "Perda (%)"}
VC = {"dl": "throughput de download", "ul": "throughput de upload", "rd": "RTT de download",
      "ru": "RTT de upload", "loss": "fração de perda"}
D = R["dataset"]
(E1g, E1), (E2g, E2) = R["config"]["entidades_modelagem"]
LG, LA, LB = R["config"]["par_lrt"]
_, CA, CB = R["config"]["par_lrt_controle"]
M, B = R["mle"], R["bayes"]
desc = R["descritivas"]


def linha_desc(grupo, v, nome):
    for r in desc[grupo][v]:
        if r[grupo] == nome:
            return r


# =====================================================================================
# Capa
# =====================================================================================
P("COE241/COS868 – Probabilidade e Estatística – 2026", "sub")
P("Professora: Rosa Maria Meri Leão", "sub")
story.append(Spacer(1, 10))
P("Projeto do Curso: Análise Estatística, Máxima Verossimilhança e Inferência Bayesiana "
  "em Medições de Desempenho de Rede (M-Lab NDT)", "titulo")
P(f"Aluno: {AUTORES}", "sub")
P("Dezembro de 2026", "sub")
story.append(Spacer(1, 6))
P("RASCUNHO PARA REVISÃO – trechos marcados em amarelo precisam ser conferidos ou completados antes da entrega.",
  "revisar")

# =====================================================================================
H1("1. Introdução")
P("O objetivo deste trabalho é aplicar ferramentas de Estatística Descritiva, Máxima Verossimilhança (MLE), "
  "Inferência Bayesiana com priors conjugadas e Testes de Razão de Verossimilhança (LRT) a um conjunto real de "
  "medições de desempenho de conexões de Internet (M-Lab NDT). As análises realizadas são: (i) estatísticas "
  "descritivas e gráficos exploratórios por cliente e por servidor; (ii) escolha de modelos paramétricos "
  "candidatos e estimação de seus parâmetros por MLE, com diagnóstico do ajuste; (iii) inferência Bayesiana com "
  "priors conjugadas, cálculo das posteriors e das distribuições preditivas, comparadas com um conjunto de teste; "
  "(iv) comparação entre as estimativas MLE e Bayesianas; e (v) dois testes de razão de verossimilhança "
  "comparando servidores.")
P("Hipóteses iniciais, formuladas antes da análise:")
LI(["<b>H1:</b> o RTT depende principalmente do par cliente–servidor (distância/caminho na rede), e não só do "
    "cliente ou só do servidor.",
    "<b>H2:</b> o throughput é positivo e assimétrico, e tende a cair quando o RTT aumenta (comportamento típico do "
    "TCP, cuja vazão é limitada pela janela dividida pelo RTT).",
    "<b>H3:</b> a perda de pacotes é baixa na maior parte dos testes, com alguns clientes com perda sistematicamente "
    "alta."])

# =====================================================================================
H1("2. Descrição do Dataset")
P(f"Foi usado o arquivo fornecido pela professora (recebido como <i>ndt_tests_corrigido.csv</i>), com "
  f"{f(D['linhas'], 0)} testes NDT coletados entre {D['inicio'][:10].split('-')[2]}/08/2025 e "
  f"{D['fim'][:10].split('-')[2]}/08/2025, envolvendo {D['n_clientes']} clientes e {D['n_servidores']} servidores. "
  "Cada linha é um teste, com as colunas:")
LI(["<b>timestamp</b>: data e hora (UTC) da coleta;",
    "<b>download_throughput_bps</b> e <b>upload_throughput_bps</b>: vazão em bits por segundo;",
    "<b>rtt_download_sec</b> e <b>rtt_upload_sec</b>: tempo de ida e volta em segundos;",
    "<b>packet_loss_percent</b>: fração de pacotes perdidos, em percentual;",
    "<b>client</b> e <b>server</b>: identificadores do cliente (client01 a client13) e do servidor (server01 a server07)."])
ts = D["testes_por_servidor"]
P(f"Os clientes têm entre {min(D['testes_por_cliente'].values())} e {max(D['testes_por_cliente'].values())} testes "
  f"cada. Entre os servidores, o server07 concentra {f(ts['server07'], 0)} testes "
  f"({pct(ts['server07'] / D['linhas'])} do total), e os demais têm entre {min(v for k, v in ts.items() if k != 'server07')} "
  f"e {max(v for k, v in ts.items() if k != 'server07')} testes.")
au = D["ausentes_por_coluna"]
P("<b>Pré-processamento.</b> Algumas medições aparecem com o valor −1 (ou −0,001 s no RTT), que indica medição "
  f"ausente: {au['download_throughput_bps']} testes sem os dados de download (throughput, RTT e perda) e "
  f"{au['upload_throughput_bps']} sem os dados de upload. Esses valores foram tratados como ausentes apenas na "
  "variável afetada (o restante do teste foi mantido). Para facilitar a leitura, o throughput foi convertido para "
  "Mbps (divisão por 10<super>6</super>) e o RTT para milissegundos (multiplicação por 10<super>3</super>); "
  "essas mudanças de escala não alteram a forma das distribuições. Para o modelo Binomial, a fração de perda foi "
  f"convertida em contagem supondo n<sub>t</sub> = {R['config']['n_pacotes']} pacotes por teste "
  f"(x<sub>t</sub> = arredondamento de n<sub>t</sub>·perda/100). Há {f(D['zeros_perda'], 0)} testes "
  f"({pct(D['zeros_perda'] / D['linhas'])}) com perda exatamente zero.")

# =====================================================================================
H1("3. Análise Exploratória de Dados (EDA)")
H2("3.1 Escolha dos quantis")
P("Além de média, mediana, variância e desvio padrão, foram calculados os quantis 0,01, 0,10, 0,90 e 0,99. "
  "A escolha segue o que importa para desempenho de rede: para <b>RTT e perda</b>, o que prejudica o usuário é a "
  "<b>cauda superior</b> (os piores casos de latência e perda afetam chamadas de vídeo, jogos e o tempo de "
  "carregamento), por isso os quantis 0,90 e 0,99 são os mais relevantes. Para o <b>throughput</b>, o pior caso "
  "está na <b>cauda inferior</b>, por isso os quantis 0,01 e 0,10 indicam a vazão mínima que o usuário "
  "experimenta na prática. A mediana é reportada junto com a média porque várias distribuições são "
  "multimodais ou têm valores extremos, situação em que a média sozinha engana.")

H2("3.2 Tabelas de resumo por cliente e por servidor")
cab = ["", "n", "média", "mediana", "desvio", "variância", "q0,01", "q0,10", "q0,90", "q0,99"]
larg = [1.6 * cm, 0.9 * cm] + [1.55 * cm] * 8
num = 1
for grupo, rot in [("client", "cliente"), ("server", "servidor")]:
    for v in ["dl", "ul", "rd", "ru", "loss"]:
        d = 1 if v in ("dl", "ul") else 2
        linhas = [[r[grupo], f(r["n"], 0), f(r["media"], d), f(r["mediana"], d), f(r["desvio"], d),
                   f(r["variancia"], 1 if v in ("dl", "ul", "rd", "ru") else 2),
                   f(r["q0.01"], d), f(r["q0.1"], d), f(r["q0.9"], d), f(r["q0.99"], d)]
                  for r in desc[grupo][v]]
        CAP(Paragraph(f"Tabela {num}: {VN[v]} por {rot}.", S["cap"]))
        TABELA(cab, linhas, larg, esq=1)
        story.append(Spacer(1, 8))
        num += 1

FIGURA("boxplot_clientes.png", f"Figura 1: Throughput de download, RTT de download e perda por cliente.")
FIGURA("boxplot_servidores.png", f"Figura 2: Throughput de download, RTT de download e perda por servidor.")


def cell(v, c, s, d=0):
    return R["pares"][v][c][s]


H2("3.3 Diferenças entre clientes e entre servidores")
dl13 = linha_desc("client", "dl", "client13")
rd13 = linha_desc("client", "rd", "client13")
l13 = linha_desc("client", "loss", "client13")
P("<b>Servidores.</b> Os servidores formam dois grupos bem separados. server01, server02 e server03 têm RTT de "
  f"download mediano de cerca de {f(linha_desc('server', 'rd', 'server01')['mediana'], 0)} ms e throughput médio "
  f"acima de {f(min(linha_desc('server', 'dl', s)['media'] for s in ['server01', 'server02', 'server03']), 0)} Mbps. "
  f"server04, server05 e server06 têm RTT mediano em torno de {f(linha_desc('server', 'rd', 'server04')['mediana'], 0)} ms "
  f"(q0,99 acima de {f(min(linha_desc('server', 'rd', s)['q0.99'] for s in ['server04', 'server05', 'server06']), 0)} ms) "
  f"e throughput médio de apenas cerca de {f(linha_desc('server', 'dl', 'server04')['media'], 0)} Mbps, o que indica "
  "servidores mais distantes da maioria dos clientes. O server07, que concentra metade dos testes, tem a menor "
  f"mediana de RTT ({f(linha_desc('server', 'rd', 'server07')['mediana'], 1)} ms), mas uma cauda longa no RTT de "
  f"download (q0,99 = {f(linha_desc('server', 'rd', 'server07')['q0.99'], 0)} ms), herdada de alguns clientes. A perda "
  "é parecida entre servidores em média, mas os servidores distantes têm cauda maior "
  f"(q0,99 de cerca de {f(linha_desc('server', 'loss', 'server05')['q0.99'], 0)}% no server05).")
BONS = ["client01", "client02", "client03", "client04", "client06", "client07", "client09"]
P("<b>Clientes.</b> Os clientes também são bem diferentes entre si:")
LI([f"client01, client02, client03, client04, client06, client07 e client09 têm medianas de download entre "
    f"{f(min(linha_desc('client', 'dl', c)['mediana'] for c in BONS), 0)} e "
    f"{f(max(linha_desc('client', 'dl', c)['mediana'] for c in BONS), 0)} Mbps e perda média abaixo de 1%;",
    f"client05 e client08 têm throughput limitado a cerca de 100 Mbps (mediana de "
    f"{f(linha_desc('client', 'dl', 'client05')['mediana'], 0)} e {f(linha_desc('client', 'dl', 'client08')['mediana'], 0)} Mbps) "
    f"e as maiores perdas médias ({f(linha_desc('client', 'loss', 'client05')['media'], 1)}% e "
    f"{f(linha_desc('client', 'loss', 'client08')['media'], 1)}%), sugerindo um enlace de acesso mais lento e congestionado;",
    f"client10 e client12 têm os maiores RTTs (q0,99 acima de {f(min(linha_desc('client', 'rd', c)['q0.99'] for c in ['client10', 'client12']), 0)} ms) "
    f"e upload muito baixo (médias de {f(linha_desc('client', 'ul', 'client10')['media'], 0)} e "
    f"{f(linha_desc('client', 'ul', 'client12')['media'], 0)} Mbps), indicando acesso assimétrico;",
    f"client13 é o mais estável: download com média {f(dl13['media'], 0)} Mbps e desvio de só {f(dl13['desvio'], 0)} Mbps, "
    f"RTT baixo (q0,99 = {f(rd13['q0.99'], 0)} ms) com qualquer servidor, mas perda alta e constante "
    f"(mediana {f(l13['mediana'], 1)}%)."])
srv = ["server01", "server04", "server07"]
cl_tab = ["client01", "client05", "client10", "client12", "client13"]
linhas = [[c] + [f(cell("rd", c, s), 0) for s in srv] + [f(cell("dl", c, s), 0) for s in srv] for c in cl_tab]
CAP(Paragraph(f"Tabela {num}: Medianas de RTT de download (ms) e de throughput de download (Mbps) por par "
                       "cliente–servidor (recorte; a tabela completa é gerada pelo código).", S["cap"]))
num += 1
TABELA(["", "RTT s01", "RTT s04", "RTT s07", "Thr. s01", "Thr. s04", "Thr. s07"], linhas, [1.8 * cm] + [1.7 * cm] * 6, esq=1)
story.append(Spacer(1, 6))
P("A Tabela acima confirma a hipótese H1: o RTT é determinado pelo <b>par</b> cliente–servidor. Para a maioria dos "
  f"clientes, o server04 está a cerca de 120 ms, mas para client10 e client12 ele está a mais de 220 ms, e para "
  f"client11 e client13 está a cerca de 10 ms. Ela também confirma H2: para o client01 o download cai de "
  f"{f(cell('dl', 'client01', 'server01'), 0)} Mbps (server01, RTT {f(cell('rd', 'client01', 'server01'), 0)} ms) para "
  f"{f(cell('dl', 'client01', 'server04'), 0)} Mbps (server04, RTT {f(cell('rd', 'client01', 'server04'), 0)} ms). "
  "Já o client13 mantém cerca de 597 Mbps com todos os servidores, compatível com um plano de acesso limitado em "
  "cerca de 600/300 Mbps, e o client05 fica preso em cerca de 100 Mbps.")

H2("3.4 Clientes selecionados para gráficos e modelagem")
P(f"Foram escolhidos o <b>{E1}</b> e o <b>{E2}</b>, por terem comportamentos opostos. O {E1} é homogêneo: tem "
  "praticamente o mesmo desempenho com todos os servidores, com throughput estável, RTT baixo e perda alta e "
  f"constante. O {E2} é heterogêneo: seus testes se dividem entre servidores próximos (RTT ~10 ms, download ~650 Mbps) "
  f"e distantes (RTT ~225 ms, download ~85 Mbps), e quase não tem perda. Essa escolha permite ver em que situação "
  "os modelos sugeridos funcionam bem e em que situação eles falham.")
FIGURA(f"hist_{E1}.png", f"Figura 3: Histogramas das cinco variáveis para o {E1}.")
FIGURA(f"hist_{E2}.png", f"Figura 4: Histogramas das cinco variáveis para o {E2}.")
FIGURA("boxplots.png", f"Figura 5: Boxplots comparando {E1} e {E2}.")
FIGURA("scatter_rtt_throughput.png", "Figura 6: RTT de download × throughput de download, colorido por servidor.", 15)
P(f"<b>Comentários.</b> No {E1}, o throughput de download fica concentrado logo abaixo de 600 Mbps, com poucos "
  "valores atípicos muito menores (assimetria à esquerda, efeito de um teto de velocidade). O RTT fica entre 7 e "
  "20 ms com poucos picos, e a perda tem uma forma de sino entre 3% e 8%. No "
  f"{E2}, todas as variáveis são <b>bimodais</b>: o histograma de RTT tem um grupo perto de 10 ms e outro perto de "
  "225 ms, e o download tem um grupo perto de 85 Mbps e outro perto de 650 Mbps. O gráfico de dispersão (Figura 6) "
  f"mostra que esses grupos correspondem exatamente aos servidores distantes (server04 a 06) e próximos. No {E1}, "
  "todos os servidores se sobrepõem no mesmo ponto. O boxplot mostra também a grande diferença de upload entre os dois "
  f"clientes e que a perda do {E2} é quase sempre zero.")

H2("3.5 Modelos paramétricos candidatos")
P("Com base nos gráficos e nas sugestões do enunciado, foram adotados os seguintes modelos:")
TABELA(["Variável", "Modelo", "Justificativa"], [
    ["Throughput download", "Gamma(k, β)", Paragraph("variável contínua e estritamente positiva, em geral assimétrica", S["cel"])],
    ["Throughput upload", "Gamma(k, β)", Paragraph("mesma justificativa do download", S["cel"])],
    ["RTT download", "Normal(μ, σ²)", Paragraph("modelo sugerido (TLC para médias); fácil de usar com prior conjugada", S["cel"])],
    ["RTT upload", "Normal(μ, σ²)", Paragraph("idem", S["cel"])],
    ["Perda", "Binomial(n_t = 1000, p)", Paragraph("proporção em [0, 1]; contagem de perdas em n_t pacotes", S["cel"])],
], [3.2 * cm, 3.4 * cm, 9.5 * cm], esq=3)
story.append(Spacer(1, 4))
P(f"Os gráficos já indicam limitações: no {E2} a bimodalidade não é bem descrita por nenhuma dessas distribuições "
  f"unimodais, e no {E1} o throughput é assimétrico à esquerda, enquanto a Gamma é assimétrica à direita. Essas "
  "limitações são avaliadas na próxima seção.")

# =====================================================================================
H1("4. Modelagem e Inferência")
H2("4.1 Estimadores de Máxima Verossimilhança")
P("Para observações IID y<sub>1</sub>, …, y<sub>n</sub>, os estimadores são obtidos maximizando a "
  "log-verossimilhança l(θ) = Σ log f(y<sub>i</sub> | θ).")
P("<b>Normal(μ, σ²).</b> Derivando l(θ) em relação a μ e σ² e igualando a zero:")
EQ(r"\hat{\mu}_{MLE}=\bar{y}=\frac{1}{n}\sum_{i=1}^{n}y_i,\qquad \hat{\sigma}^2_{MLE}=\frac{1}{n}\sum_{i=1}^{n}(y_i-\bar{y})^2")
P("<b>Gamma(k, β)</b>, com β = taxa. A log-verossimilhança é l(k, β) = nk log β − n log Γ(k) + (k−1) Σ log y<sub>i</sub> "
  "− β Σ y<sub>i</sub>. A condição ∂l/∂β = 0 dá β = k/ȳ. Substituindo em ∂l/∂k = 0, obtém-se uma equação sem "
  "solução fechada, resolvida numericamente (método de Brent), em que ψ é a função digamma:")
EQ(r"\log\hat{k}-\psi(\hat{k})=\log\bar{y}-\frac{1}{n}\sum_{i=1}^{n}\log y_i,\qquad \hat{\beta}_{MLE}=\frac{\hat{k}}{\bar{y}}")
P("<b>Binomial(n<sub>t</sub>, p)</b>, com x<sub>t</sub> perdas em n<sub>t</sub> pacotes:")
EQ(r"\hat{p}_{MLE}=\frac{\sum_{t=1}^{n}x_t}{n\,n_t}")

linhas = []
for nome in [E1, E2]:
    for v in ["dl", "ul", "rd", "ru", "loss"]:
        p = M[nome][v]
        if p["modelo"] == "gamma":
            par = f"k = {f(p['k'], 3)};  β = {f(p['beta'], 5)} Mbps⁻¹"
            med = f"média k/β = {f(p['k'] / p['beta'], 1)} Mbps"
        elif p["modelo"] == "normal":
            par = f"μ = {f(p['mu'], 3)} ms;  σ² = {f(p['sigma2'], 2)} ms²"
            med = f"σ = {f(p['sigma2'] ** 0.5, 2)} ms"
        else:
            par = f"p = {f(p['p'], 5)}  (n_t = {p['n_t']})"
            med = f"perda esperada = {f(100 * p['p'], 3)}%"
        linhas.append([nome, VN[v], p["modelo"].capitalize(), par, med])
CAP(Paragraph(f"Tabela {num}: Estimativas de máxima verossimilhança (amostra completa de cada cliente).", S["cap"]))
num += 1
TABELA(["Cliente", "Variável", "Modelo", "θ̂ MLE", "Interpretação"], linhas,
       [1.5 * cm, 3.9 * cm, 1.6 * cm, 5.2 * cm, 4.0 * cm], esq=3)

H2("4.2 Avaliação do ajuste")
fn = 7
for nome in [E1, E2]:
    for v in ["dl", "ul", "rd", "ru", "loss"]:
        FIGURA(f"ajuste_{nome}_{v}.png", f"Figura {fn}: {nome}, {VC[v]}: histograma com o modelo ajustado por MLE "
               "(esquerda) e QQ plot (direita).", 14.5)
        fn += 1
P(f"<b>{E1}.</b> Para o RTT e o throughput, a parte central dos dados é razoavelmente descrita, mas os QQ plots "
  f"se afastam da reta nas caudas. O throughput de download tem k̂ = {f(M[E1]['dl']['k'], 0)}: uma Gamma com shape "
  "tão grande é quase simétrica (parecida com uma Normal), e não captura nem o teto próximo de 600 Mbps nem os poucos "
  "testes muito lentos (pontos isolados no canto inferior do QQ plot). Para o RTT, a Normal atribui probabilidade "
  "a valores negativos e não descreve os picos isolados acima de 80 ms. Para a perda, o QQ plot em forma de S mostra "
  "que os dados variam mais que a Binomial prevê (<b>superdispersão</b>): a variância observada das contagens é "
  f"cerca de {f(B[E1]['loss']['fraca']['teste_var'] / B[E1]['loss']['fraca']['pred_var'], 1)} vezes a do modelo, "
  "porque p muda de um teste para outro.")
P(f"<b>{E2}.</b> O ajuste é ruim em todas as variáveis contínuas, como já indicavam os histogramas. Como os dados "
  "são uma mistura de dois grupos (servidores próximos e distantes), o modelo unimodal coloca sua massa entre os "
  "dois grupos, justamente onde quase não há dados; o QQ plot do RTT mostra dois patamares bem visíveis. Para a "
  f"perda, com p̂ = {f(M[E2]['loss']['p'], 5)}, a Binomial concentra a massa em 0 ou 1 perda, o que concorda com a "
  "grande maioria dos testes, exceto alguns poucos testes com perda alta.")
P("Conclusão desta etapa: os modelos sugeridos funcionam melhor para um cliente homogêneo. Para clientes como o "
  f"{E2}, um modelo mais adequado seria ajustado por par cliente–servidor (ou uma mistura de duas distribuições).")

# =====================================================================================
H2("4.3 Inferência Bayesiana")
fr = R["config"]["fracao_treino"]
P(f"Para cada cliente e variável, os testes foram ordenados no tempo e divididos em <b>{int(fr * 100)}% iniciais "
  f"para treino</b> (cálculo da posterior) e <b>{int(round((1 - fr) * 100))}% finais para teste</b>. A divisão "
  "cronológica simula uma previsão real: usamos o passado para prever o período seguinte. Conforme pedido, a "
  "variância da Normal e o shape da Gamma foram fixados nos valores MLE da Seção 4.1.")

P("<b>Modelo Normal–Normal (RTT).</b> Likelihood r<sub>i</sub> | μ ~ N(μ, σ²) com σ² = σ̂²<sub>MLE</sub>; prior "
  "μ ~ N(μ<sub>0</sub>, τ<sub>0</sub>²). Posterior e preditiva:")
EQ(r"\tau_n^2=\left(\frac{1}{\tau_0^2}+\frac{n}{\sigma^2}\right)^{-1},\quad \mu_n=\tau_n^2\left(\frac{\mu_0}{\tau_0^2}+\frac{n\bar{r}}{\sigma^2}\right),\quad R_{novo}\,|\,\mathbf{r}\sim N(\mu_n,\ \sigma^2+\tau_n^2)")
P("Logo, E[R<sub>novo</sub> | r] = μ<sub>n</sub> e Var[R<sub>novo</sub> | r] = σ² + τ<sub>n</sub>². "
  "<b>Prior fracamente informativa:</b> μ<sub>0</sub> = 100 ms e τ<sub>0</sub> = 100 ms, que cobre de forma "
  "ampla a faixa usual de RTT na Internet (de poucos ms a algumas centenas de ms) sem favorecer nenhum valor.")

P("<b>Modelo Gamma–Gamma (throughput).</b> Likelihood y<sub>i</sub> | β ~ Gamma(k, β) com k = k̂<sub>MLE</sub>; "
  "prior β ~ Gamma(a<sub>0</sub>, b<sub>0</sub>). Posterior e preditiva (Beta-prime escalada):")
EQ(r"a_n=a_0+nk,\quad b_n=b_0+\sum_{i=1}^n y_i,\quad E[Y_{novo}|\mathbf{y}]=\frac{k\,b_n}{a_n-1},\quad Var[Y_{novo}|\mathbf{y}]=\frac{k(k+a_n-1)b_n^2}{(a_n-1)^2(a_n-2)}")
EQ(r"p(y_{novo}|\mathbf{y})=\frac{\Gamma(k+a_n)}{\Gamma(k)\Gamma(a_n)}\frac{1}{b_n}\left(\frac{y_{novo}}{b_n}\right)^{k-1}\left(1+\frac{y_{novo}}{b_n}\right)^{-(k+a_n)}")
P("<b>Prior fracamente informativa:</b> a<sub>0</sub> = k e b<sub>0</sub> = 500 Mbps. Pela forma das equações de "
  "atualização, cada observação soma k em a<sub>n</sub> e y<sub>i</sub> em b<sub>n</sub>; então essa prior equivale "
  "a <b>uma única observação fictícia de 500 Mbps</b>, um peso desprezível perto das centenas de testes reais.")

P("<b>Modelo Beta–Binomial (perda).</b> Likelihood X<sub>t</sub> | p ~ Binomial(n<sub>t</sub>, p), com "
  f"n<sub>t</sub> = {R['config']['n_pacotes']}; prior p ~ Beta(a<sub>0</sub>, b<sub>0</sub>). Com "
  "x<sub>tot</sub> perdas em n<sub>tot</sub> pacotes de treino:")
EQ(r"a_n=a_0+x_{tot},\quad b_n=b_0+(n_{tot}-x_{tot}),\quad E[X_{novo}|D]=n_\star\frac{a_n}{a_n+b_n},\quad Var[X_{novo}|D]=n_\star\frac{a_nb_n(a_n+b_n+n_\star)}{(a_n+b_n)^2(a_n+b_n+1)}")
P("com n<sub>*</sub> = 1000 pacotes no novo teste. <b>Prior não informativa:</b> Beta(1, 1), uniforme em [0, 1].")

linhas = []
for nome in [E1, E2]:
    for v in ["dl", "ul", "rd", "ru", "loss"]:
        r = B[nome][v]["fraca"]
        po = r["posterior"]
        if M[nome][v]["modelo"] == "gamma":
            ps = f"a_n = {f(po['a_n'], 1)};  b_n = {f(po['b_n'], 1)}"
        elif M[nome][v]["modelo"] == "normal":
            ps = f"μ_n = {f(po['mu_n'], 3)};  τ²_n = {f(po['tau2_n'], 4)}"
        else:
            ps = f"a_n = {f(po['a_n'], 0)};  b_n = {f(po['b_n'], 0)}  (n_tot = {f(po['n_tot'], 0)})"
        linhas.append([nome, VN[v], str(r["n_treino"]), ps])
CAP(Paragraph(f"Tabela {num}: Parâmetros da posterior (priors fracas, dados de treino).", S["cap"]))
num += 1
TABELA(["Cliente", "Variável", "n treino", "Parâmetros da posterior"], linhas,
       [1.5 * cm, 4.0 * cm, 1.4 * cm, 9.1 * cm])
story.append(Spacer(1, 6))

linhas = []
for nome in [E1, E2]:
    for v in ["dl", "ul", "rd", "ru", "loss"]:
        r = B[nome][v]["fraca"]
        unid = "perdas/1000" if v == "loss" else VN[v].split("(")[1][:-1]
        linhas.append([nome, VN[v], f(r["pred_media"], 2), f(r["teste_media"], 2), f(r["pred_var"], 2),
                       f(r["teste_var"], 2), pct(r["cobertura95"])])
CAP(Paragraph(f"Tabela {num}: Preditiva a posteriori (treino) × dados de teste. Para a perda, valores em "
                       "número de perdas em 1000 pacotes. A última coluna é a fração dos testes que caiu dentro do "
                       "intervalo preditivo de 95%.", S["cap"]))
num += 1
TABELA(["Cliente", "Variável", "E[pred.]", "média teste", "Var[pred.]", "var. teste", "cob. 95%"], linhas,
       [1.5 * cm, 4.0 * cm, 1.9 * cm, 1.9 * cm, 2.3 * cm, 2.3 * cm, 1.8 * cm])
story.append(Spacer(1, 6))
for nome in [E1, E2]:
    for v in ["dl", "rd", "loss"]:
        FIGURA(f"preditiva_{nome}_{v}.png", f"Figura {fn}: {nome}, {VC[v]}: distribuição preditiva calculada com o "
               "treino, sobreposta ao histograma dos dados de teste.", 10)
        fn += 1
r1 = B[E1]
r2 = B[E2]
P(f"<b>Comentários.</b> Para o {E1}, o valor esperado da preditiva ficou muito próximo da média de teste em todas "
  f"as variáveis (por exemplo, {f(r1['rd']['fraca']['pred_media'], 2)} ms previstos contra "
  f"{f(r1['rd']['fraca']['teste_media'], 2)} ms observados no RTT de download). As variâncias mostram onde os modelos "
  f"falham. No download do {E1}, a variância preditiva ({f(r1['dl']['fraca']['pred_var'], 0)} Mbps²) é cerca do dobro "
  f"da observada no teste ({f(r1['dl']['fraca']['teste_var'], 0)} Mbps²). Isso vem do próprio MLE da Gamma: ele "
  "depende da média de log y, que é muito sensível aos poucos testes com vazão muito baixa, o que reduz k̂ e aumenta "
  f"a variância do modelo (k/β²). Na perda, a variância preditiva é cerca de um terço da observada, por causa da "
  f"superdispersão: só {pct(r1['loss']['fraca']['cobertura95'], 0)} dos testes caem no intervalo de 95%.")
P(f"Para o {E2}, a previsão do download e do RTT de download ficou próxima ({f(r2['dl']['fraca']['pred_media'], 0)} "
  f"contra {f(r2['dl']['fraca']['teste_media'], 0)} Mbps; {f(r2['rd']['fraca']['pred_media'], 1)} contra "
  f"{f(r2['rd']['fraca']['teste_media'], 1)} ms), mas no RTT de upload a média prevista "
  f"({f(r2['ru']['fraca']['pred_media'], 1)} ms) ficou acima da observada ({f(r2['ru']['fraca']['teste_media'], 1)} ms). "
  f"O motivo é a mistura de servidores: a fração de testes do {E2} com servidores distantes (server04 a 06) caiu de "
  "29% no treino para 22% no teste, e o modelo trata os dados como uma única população IID. A preditiva unimodal "
  "também não representa os dois grupos de dados, embora cubra quase todos os testes por ter variância enorme.")
P("Em todos os casos, a variância de estimação τ<sub>n</sub>² é muito pequena perto de σ²: com centenas de "
  "observações, quase toda a incerteza da previsão vem da variabilidade natural dos dados, e não da incerteza "
  "sobre o parâmetro.")

H2("4.4 Comparação das estimativas MLE × Bayes e efeito da prior")
P("Para comparar em igualdade de condições, a estimativa MLE abaixo foi calculada com os mesmos dados de treino. "
  "Para mostrar o efeito da prior, foi repetida a análise com uma <b>prior informativa propositalmente errada</b> e "
  "com o <b>mesmo peso dos dados</b>: RTT com μ<sub>0</sub> = 200 ms e τ<sub>0</sub>² = σ²/n; throughput com n "
  "observações fictícias de 100 Mbps (a<sub>0</sub> = nk, b<sub>0</sub> = 100n); perda com Beta de média 20% e "
  "a<sub>0</sub> + b<sub>0</sub> = n<sub>tot</sub>.")
linhas = []
for nome in [E1, E2]:
    for v in ["dl", "ul", "rd", "ru", "loss"]:
        fa, fo = B[nome][v]["fraca"], B[nome][v]["forte"]
        dd = 6 if v != "rd" and v != "ru" else 3
        linhas.append([nome, VN[v], fa["nome_param"], f(fa["param_mle_treino"], dd), f(fa["param_bayes"], dd),
                       f(fo["param_bayes"], dd)])
CAP(Paragraph(f"Tabela {num}: Estimativa pontual MLE (treino) × média da posterior E[θ | dados].", S["cap"]))
num += 1
TABELA(["Cliente", "Variável", "θ", "MLE (treino)", "Bayes (prior fraca)", "Bayes (prior forte errada)"], linhas,
       [1.5 * cm, 4.0 * cm, 0.9 * cm, 2.6 * cm, 3.0 * cm, 3.7 * cm], esq=3)
story.append(Spacer(1, 6))
P("Com as priors fracas, as médias das posteriors praticamente coincidem com as estimativas MLE (diferenças na "
  "terceira ou quarta casa significativa). Isso é esperado: a média da posterior é uma média ponderada entre a "
  "informação da prior e a dos dados, e com centenas de observações o peso dos dados domina. Por exemplo, no "
  "modelo Normal, μ<sub>n</sub> é a média ponderada de μ<sub>0</sub> e r̄ com pesos 1/τ<sub>0</sub>² e "
  "n/σ²; no Beta–Binomial, a prior Beta(1, 1) equivale a apenas duas observações fictícias em meio a centenas de "
  "milhares de pacotes. Com a prior informativa errada e de mesmo peso que os dados, a estimativa Bayesiana fica "
  f"aproximadamente no meio do caminho entre a prior e os dados (RTT do {E1}: "
  f"{f(B[E1]['rd']['forte']['param_bayes'], 1)} ms, entre os 200 ms da prior e os "
  f"{f(B[E1]['rd']['fraca']['param_mle_treino'], 1)} ms dos dados), e as previsões pioram muito (cobertura de "
  f"{pct(B[E1]['rd']['forte']['cobertura95'], 0)} no teste). A lição é que a prior só faz diferença quando seu peso é "
  "comparável ao dos dados; nesse caso, uma prior errada distorce a inferência, e uma prior correta ajudaria quando há "
  "poucos dados.")

# =====================================================================================
H1("5. Discussão e Conclusão (primeira parte)")
P("A análise exploratória confirmou as três hipóteses iniciais. O RTT é determinado pelo par cliente–servidor; os "
  "servidores formam um grupo próximo (01 a 03) e um distante (04 a 06) para a maioria dos clientes. O throughput "
  "cai quando o RTT aumenta, e é limitado pelo plano de acesso em alguns clientes (client05, client08, client13). "
  "A perda é baixa para a maioria, mas alta e constante para client05, client08 e client13.")
P("Os modelos sugeridos (Gamma, Normal e Binomial) resumem bem a tendência central: as estimativas MLE e Bayesianas "
  "praticamente coincidem com priors fracas, e o valor esperado das preditivas ficou próximo das médias do período "
  "de teste, exceto quando a mistura de servidores mudou entre treino e teste. As principais limitações são:")
LI(["<b>Hipótese IID violada:</b> os testes de um cliente misturam servidores diferentes, o que gera distribuições "
    f"multimodais ({E2}); modelar por par cliente–servidor, ou com misturas, seria mais adequado;",
    "<b>Normal para RTT:</b> o RTT é positivo e assimétrico, com picos ocasionais; a Normal dá probabilidade a "
    "valores negativos e subestima a cauda (q0,99), que é justamente o que mais importa para a qualidade;",
    "<b>Gamma para throughput:</b> não representa o teto imposto pelo plano de acesso (assimetria à esquerda);",
    "<b>Binomial para perda:</b> supõe p fixo e n<sub>t</sub> = 1000 arbitrário; os dados mostram superdispersão "
    "(p varia entre testes), que um modelo Beta–Binomial com dispersão estimada descreveria melhor;",
    "<b>Parâmetros fixados:</b> fixar σ² e k nos valores MLE ignora a incerteza sobre eles, o que tende a "
    "subestimar a variância preditiva."])

# =====================================================================================
story.append(PageBreak())
H1("6. Segunda Parte: Testes de Razão de Verossimilhança")
lr, lc = R["lrt"], R["lrt_controle"]
P(f"Foram escolhidos os servidores <b>{LA}</b> e <b>{LB}</b>. Pela EDA (Tabelas e Figura 2), eles representam os "
  f"dois grupos de servidores: o {LA} tem RTT de download médio de {f(lr['rd']['media_A'], 1)} ms e throughput médio "
  f"de {f(lr['dl']['media_A'], 0)} Mbps, enquanto o {LB} tem {f(lr['rd']['media_B'], 1)} ms e "
  f"{f(lr['dl']['media_B'], 0)} Mbps. Ambos atendem todos os clientes com número parecido de testes, o que torna "
  "a comparação justa. Como verificação adicional (\"controle\"), o mesmo teste foi aplicado aos servidores "
  f"{CA} e {CB}, que a EDA indica serem muito parecidos.")
FIGURA("boxplot_lrt.png", f"Figura {fn}: Throughput e RTT de download nos servidores comparados.", 13)
fn += 1

H2("6.1 LRT para o throughput (modelo Gamma com shape k conhecido)")
P("Seja Y<sub>gi</sub> | β<sub>g</sub> ~ Gamma(k, β<sub>g</sub>), g ∈ {A, B}, i = 1, …, n<sub>g</sub>, "
  "n = n<sub>A</sub> + n<sub>B</sub>. Testamos H<sub>0</sub>: β<sub>A</sub> = β<sub>B</sub> = β contra "
  "H<sub>1</sub>: β<sub>A</sub> ≠ β<sub>B</sub>. Seja C = −n log Γ(k) + (k − 1) Σ<sub>g,i</sub> log y<sub>gi</sub>, "
  "termo que não depende de β e aparece nas duas hipóteses.")
P("<b>1. Verossimilhança sob H<sub>0</sub>.</b> Todos os dados têm a mesma taxa β:")
EQ(r"L_0(\beta)=\prod_{g,i}\frac{\beta^k}{\Gamma(k)}y_{gi}^{k-1}e^{-\beta y_{gi}},\qquad \log L_0(\beta)=nk\log\beta-\beta\sum_{g,i}y_{gi}+C")
P("Derivando e igualando a zero: nk/β − Σ y<sub>gi</sub> = 0, logo β̂ = k/Ȳ, onde Ȳ é a média conjunta. Então")
EQ(r"\log L_0(\hat{\beta})=nk\log\frac{k}{\bar{Y}}-nk+C")
P("<b>2. Verossimilhança sob H<sub>1</sub>.</b> Cada grupo tem sua taxa; a verossimilhança fatora por grupo e "
  "cada β<sub>g</sub> é maximizado separadamente, dando β̂<sub>g</sub> = k/Ȳ<sub>g</sub>:")
EQ(r"\log L_1(\hat{\beta}_A,\hat{\beta}_B)=\sum_{g\in\{A,B\}}\left[n_gk\log\frac{k}{\bar{Y}_g}-n_gk\right]+C=n_Ak\log\frac{k}{\bar{Y}_A}+n_Bk\log\frac{k}{\bar{Y}_B}-nk+C")
P("<b>3. Estatística do teste.</b> Subtraindo, os termos −nk e C se cancelam, e usando n = n<sub>A</sub> + n<sub>B</sub> "
  "para escrever nk log(k/Ȳ) = n<sub>A</sub>k log(k/Ȳ) + n<sub>B</sub>k log(k/Ȳ):")
EQ(r"-2\log\Lambda=2\left[\log L_1-\log L_0\right]=2k\left[n_A\log\frac{k/\bar{Y}_A}{k/\bar{Y}}+n_B\log\frac{k/\bar{Y}_B}{k/\bar{Y}}\right]=2k\left[n_A\log\frac{\bar{Y}}{\bar{Y}_A}+n_B\log\frac{\bar{Y}}{\bar{Y}_B}\right]")
P("<b>Estimação de k.</b> O shape k foi estimado por máxima verossimilhança no modelo com shape comum e taxas "
  "diferentes por servidor (maximizando a verossimilhança perfilada log L<sub>1</sub>(k) numericamente). "
  "Ajustar uma única Gamma aos dados juntos daria um k artificialmente pequeno, porque a diferença entre os grupos "
  "seria tratada como variabilidade. O código também confere W calculando 2(log L<sub>1</sub> − log L<sub>0</sub>) "
  "diretamente; os dois valores coincidem.")


def tabela_lrt_gamma(res, a, b):
    linhas = []
    for v in ["dl", "ul"]:
        r = res[v]
        linhas.append([VN[v].replace("Throughput ", "Thr. "), f(r["k"], 3), f"{r['nA']} / {r['nB']}", f(r["media_A"], 1), f(r["media_B"], 1),
                       f(r["media_conjunta"], 1), f(r["W"], 2), f(r["critico"], 3), f(r["p_valor"], 4) if r["p_valor"] > 1e-4 else "< 0,0001",
                       "rejeita" if r["rejeita_H0"] else "não rejeita"])
    TABELA(["Variável", "k̂", "nA / nB", "ȲA", "ȲB", "Ȳ", "W obs", "χ² crítico", "p-valor", "H₀"],
           linhas, [3.6 * cm, 1.1 * cm, 1.7 * cm, 1.4 * cm, 1.4 * cm, 1.4 * cm, 1.4 * cm, 1.5 * cm, 1.5 * cm, 1.6 * cm], esq=1)


P("<b>4. Resultados (α = 0,05).</b> O teste pedido é o do throughput de download; o de upload foi incluído como "
  "complemento.")
CAP(Paragraph(f"Tabela {num}: LRT Gamma, A = {LA}, B = {LB}. χ² crítico = χ²<sub>1; 0,95</sub>.", S["cap"]))
num += 1
tabela_lrt_gamma(lr, LA, LB)
story.append(Spacer(1, 4))
CAP(Paragraph(f"Tabela {num}: LRT Gamma, par de controle: A = {CA}, B = {CB}.", S["cap"]))
num += 1
tabela_lrt_gamma(lc, CA, CB)
story.append(Spacer(1, 4))
P(f"Para {LA} × {LB}, W<sub>obs</sub> = {f(lr['dl']['W'], 1)} é muito maior que o valor crítico "
  f"χ²<sub>1;0,95</sub> = {f(lr['dl']['critico'], 3)}, então <b>rejeitamos H<sub>0</sub></b>: os servidores têm taxas "
  f"(e portanto médias de throughput k/β) diferentes, com β̂<sub>A</sub> = {f(lr['dl']['beta_A'], 5)} e "
  f"β̂<sub>B</sub> = {f(lr['dl']['beta_B'], 5)} Mbps⁻¹. Para o par de controle, W<sub>obs</sub> = "
  f"{f(lc['dl']['W'], 2)} (p-valor = {f(lc['dl']['p_valor'], 3)}) e <b>não rejeitamos H<sub>0</sub></b>, "
  "como esperado pela EDA.")

H2("6.2 LRT para o RTT (modelo Normal com σ² conhecida)")
P("Seja Y<sub>gi</sub> | μ<sub>g</sub> ~ N(μ<sub>g</sub>, σ²), com σ² conhecida. Testamos H<sub>0</sub>: "
  "μ<sub>A</sub> = μ<sub>B</sub> = μ contra H<sub>1</sub>: μ<sub>A</sub> ≠ μ<sub>B</sub>.")
P("<b>1. Verossimilhança sob H<sub>0</sub>.</b>")
EQ(r"L_0(\mu)=\prod_{g,i}\frac{1}{\sqrt{2\pi\sigma^2}}e^{-\frac{(y_{gi}-\mu)^2}{2\sigma^2}},\qquad \log L_0(\mu)=-\frac{n}{2}\log(2\pi\sigma^2)-\frac{1}{2\sigma^2}\sum_{g,i}(y_{gi}-\mu)^2")
P("maximizada em μ̂ = Ȳ (média conjunta).")
P("<b>2. Verossimilhança sob H<sub>1</sub>.</b>")
EQ(r"\log L_1(\mu_A,\mu_B)=-\frac{n}{2}\log(2\pi\sigma^2)-\frac{1}{2\sigma^2}\left[\sum_{i}(y_{Ai}-\mu_A)^2+\sum_{i}(y_{Bi}-\mu_B)^2\right]")
P("maximizada em μ̂<sub>A</sub> = Ȳ<sub>A</sub> e μ̂<sub>B</sub> = Ȳ<sub>B</sub>.")
P("<b>3. Estatística do teste.</b> O termo com log(2πσ²) se cancela:")
EQ(r"W=-2\log\Lambda=\frac{1}{\sigma^2}\left[\sum_{g,i}(y_{gi}-\bar{Y})^2-\sum_{g,i}(y_{gi}-\bar{Y}_g)^2\right]")
P("Pela decomposição da soma de quadrados, Σ<sub>i</sub>(y<sub>gi</sub> − Ȳ)² = Σ<sub>i</sub>(y<sub>gi</sub> − "
  "Ȳ<sub>g</sub>)² + n<sub>g</sub>(Ȳ<sub>g</sub> − Ȳ)², pois o termo cruzado é zero (Σ<sub>i</sub>(y<sub>gi</sub> − "
  "Ȳ<sub>g</sub>) = 0). Logo W = [n<sub>A</sub>(Ȳ<sub>A</sub> − Ȳ)² + n<sub>B</sub>(Ȳ<sub>B</sub> − Ȳ)²]/σ². Como "
  "Ȳ = (n<sub>A</sub>Ȳ<sub>A</sub> + n<sub>B</sub>Ȳ<sub>B</sub>)/n, temos Ȳ<sub>A</sub> − Ȳ = "
  "n<sub>B</sub>(Ȳ<sub>A</sub> − Ȳ<sub>B</sub>)/n e Ȳ<sub>B</sub> − Ȳ = −n<sub>A</sub>(Ȳ<sub>A</sub> − Ȳ<sub>B</sub>)/n. "
  "Substituindo:")
EQ(r"W=\frac{(\bar{Y}_A-\bar{Y}_B)^2}{\sigma^2}\cdot\frac{n_An_B^2+n_Bn_A^2}{n^2}=\frac{1}{\sigma^2}\,\frac{n_An_B}{n_A+n_B}\,(\bar{Y}_A-\bar{Y}_B)^2")
P("<b>Estimação de σ².</b> Usamos o MLE da variância comum no modelo com duas médias: "
  "σ̂² = [Σ<sub>i</sub>(y<sub>Ai</sub> − Ȳ<sub>A</sub>)² + Σ<sub>i</sub>(y<sub>Bi</sub> − Ȳ<sub>B</sub>)²]/n. "
  "Assim como no caso de k, usar a variância dos dados juntos misturaria a diferença entre as médias com a variabilidade.")


def tabela_lrt_normal(res, a, b):
    linhas = []
    for v in ["rd", "ru"]:
        r = res[v]
        linhas.append([VN[v], f(r["sigma2"], 1), f"{r['nA']} / {r['nB']}", f(r["media_A"], 2), f(r["media_B"], 2),
                       f(r["W"], 2), f(r["critico"], 3), f(r["p_valor"], 4) if r["p_valor"] > 1e-4 else "< 0,0001",
                       "rejeita" if r["rejeita_H0"] else "não rejeita"])
    TABELA(["Variável", "σ̂² (ms²)", "nA / nB", "ȲA", "ȲB", "W obs", "χ² crítico", "p-valor", "H₀"],
           linhas, [3.2 * cm, 1.6 * cm, 1.7 * cm, 1.5 * cm, 1.5 * cm, 1.6 * cm, 1.5 * cm, 1.6 * cm, 1.7 * cm], esq=1)


P("<b>4. Resultados (α = 0,05).</b>")
CAP(Paragraph(f"Tabela {num}: LRT Normal, A = {LA}, B = {LB}.", S["cap"]))
num += 1
tabela_lrt_normal(lr, LA, LB)
story.append(Spacer(1, 4))
CAP(Paragraph(f"Tabela {num}: LRT Normal, par de controle: A = {CA}, B = {CB}.", S["cap"]))
num += 1
tabela_lrt_normal(lc, CA, CB)
story.append(Spacer(1, 4))
P(f"Para {LA} × {LB}, W<sub>obs</sub> = {f(lr['rd']['W'], 1)}, muito maior que {f(lr['rd']['critico'], 3)}: <b>rejeitamos "
  f"H<sub>0</sub></b>, os servidores têm RTT médio diferente ({f(lr['rd']['media_A'], 1)} ms contra "
  f"{f(lr['rd']['media_B'], 1)} ms). Para o par de controle, W<sub>obs</sub> = {f(lc['rd']['W'], 2)} "
  f"(p-valor = {f(lc['rd']['p_valor'], 3)}): <b>não rejeitamos H<sub>0</sub></b>; a diferença de "
  f"{f(abs(lc['rd']['media_A'] - lc['rd']['media_B']), 1)} ms é pequena perto da variabilidade dos dados.")

H2("6.3 Discussão e Conclusão (segunda parte)")
P(f"Os dois testes confirmam formalmente o que a EDA mostrou: o {LA} (próximo) e o {LB} (distante) diferem tanto no "
  "throughput quanto no RTT, com estatísticas centenas de vezes maiores que o valor crítico. O par de controle "
  f"({CA} × {CB}) não mostra diferença significativa, o que indica que o teste não rejeita H<sub>0</sub> "
  "automaticamente e é coerente com a interpretação de que esses dois servidores estão em situação parecida "
  "em relação aos clientes.")
P("Limitações: (i) os testes supõem observações IID dentro de cada servidor, mas cada servidor recebe testes de "
  "13 clientes muito diferentes, então os dados são uma mistura (as distribuições são multimodais e a variância "
  "comum é uma aproximação); (ii) a aproximação −2 log Λ ~ χ²<sub>1</sub> é assintótica, mas com mais de 500 "
  "observações por grupo ela é razoável; (iii) com amostras grandes, o teste detecta até diferenças pequenas, "
  "por isso é importante olhar também o tamanho da diferença, e não só o p-valor; (iv) tratar k e σ² como "
  "conhecidos (estimados por MLE) ignora a incerteza sobre eles. Uma análise mais robusta poderia comparar "
  "os servidores dentro de cada cliente (pareando os testes), ou usar um teste não paramétrico como o de "
  "Mann–Whitney como confirmação.")

# =====================================================================================
H1("7. Uso de Ferramentas de IA e Link para o Código")
P("[REVISAR: descreva com suas palavras como você usou a IA; o texto abaixo é um ponto de partida.] "
  "Foi usado o assistente de IA Claude (Anthropic) como apoio na elaboração do projeto: para organizar o código "
  "em Python (pandas, NumPy, SciPy e Matplotlib) que calcula as estatísticas, os estimadores, as posteriors e os "
  "testes; para gerar os gráficos e a estrutura do relatório; e para revisar as deduções das estatísticas dos "
  "testes de razão de verossimilhança. Todas as escolhas (clientes e servidores analisados, priors e divisão "
  "treino/teste), os resultados numéricos e as interpretações foram conferidos pelo aluno, e todos os números do "
  "relatório são gerados diretamente pelo código a partir do arquivo de dados.", "revisar")
P(f"<b>Código:</b> {LINK_CODIGO}", "revisar")
P("O repositório contém <i>analise.py</i> (todas as análises; uso: <i>python analise.py ndt_tests_corrigido.csv "
  "saida</i>), que gera as figuras, as tabelas completas em CSV e o arquivo resultados.json, e <i>relatorio.py</i>, "
  "que gera este PDF a partir desses resultados.")


def rodape(canvas, doc):
    canvas.saveState()
    canvas.setFont("Sans", 7.5)
    canvas.drawCentredString(A4[0] / 2, 1.1 * cm, f"{doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(PDF, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm,
                        bottomMargin=1.8 * cm, title="Projeto do Curso - COE241/COS868 2026", author=AUTORES)
doc.build(story, onFirstPage=rodape, onLaterPages=rodape)
print("PDF:", PDF)
