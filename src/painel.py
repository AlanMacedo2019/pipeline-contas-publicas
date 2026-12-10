"""Painel executivo (4:5) a partir das tabelas gold."""
from pathlib import Path
from statistics import median

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

NAVY, BLUE, LIGHT, RED, AMBER, GRAY = "#25316b", "#3f93d2", "#8fcdf0", "#c8402f", "#a86400", "#6b7280"
W, H = 1080, 1350
plt.rcParams["font.family"] = ["Segoe UI", "DejaVu Sans"]


def fs(px):
    return px * 0.36


def br(v, casas=2):
    return f"{v:.{casas}f}".replace(".", ",")


con = duckdb.connect("data/portfolio.duckdb", read_only=True)
ano = con.execute("SELECT max(exercicio) FROM gold_liquidez").fetchone()[0]
dados = con.execute("""SELECT exercicio, uf, liquidez_total, liquidez_financeira FROM gold_liquidez
    WHERE detalhe_confere AND liquidez_total > 0 AND liquidez_financeira > 0""").fetchall()
n_ufs = con.execute("SELECT count(*) FROM gold_liquidez WHERE exercicio = ?", [ano]).fetchone()[0]
fecha = con.execute("""SELECT count(*) FROM gold_indicadores
    WHERE exercicio = ? AND abs(diferenca_balanco) <= 1""", [ano]).fetchone()[0]
con.close()

atual = sorted((r for r in dados if r[0] == ano), key=lambda r: r[3])
ufs = [r[1] for r in atual]
tot = [r[2] for r in atual]
fin = [r[3] for r in atual]
abaixo = sum(v < 1 for v in fin)
menor = sum(f < t for t, f in zip(tot, fin))

fig = plt.figure(figsize=(5.4, 6.75), facecolor="#eef2f8")
bg = fig.add_axes([0, 0, 1, 1])
bg.set(xlim=(0, W), ylim=(H, 0))
bg.axis("off")


def texto(x, y, s, px, cor=NAVY, **kw):
    bg.text(x, y, s, fontsize=fs(px), color=cor, va="center", **kw)


def card(x, y, w, h, topo=None, fundo="white"):
    bg.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=12",
                                fc=fundo, ec="#d5ddea", lw=0.6))
    if topo:
        bg.add_patch(Rectangle((x + 10, y), w - 20, 5, fc=topo, ec="none"))


def secao(y, s):
    bg.add_patch(Rectangle((40, y - 2), 18, 4, fc=BLUE, ec="none"))
    texto(68, y, s, 16, GRAY, fontweight="bold")


def eixo(x, y, w, h):
    ax = fig.add_axes([x / W, 1 - (y + h) / H, w / W, h / H], facecolor="none")
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color("#d5ddea")
    ax.tick_params(length=0, labelsize=fs(15), colors=GRAY)
    return ax


bg.add_patch(Rectangle((0, 0), W, 128, fc=NAVY, ec="none"))
texto(40, 48, "Contas Públicas  ·  Liquidez dos Estados", 34, "white", fontweight="bold")
texto(40, 94, f"Exercício {ano}  ·  Siconfi / Tesouro Nacional  ·  Projeto pessoal", 19, LIGHT)

secao(164, "INDICADORES")
kpis = [("UFs com dados", str(n_ufs), f"{len(ufs)} no comparativo", NAVY),
        ("Liquidez total", br(median(tot)), "mediana", BLUE),
        ("Liquidez financeira", br(median(fin)), "mediana", NAVY),
        ("Financeira abaixo de 1", str(abaixo), "UFs", RED)]
for i, (rot, val, nota, cor) in enumerate(kpis):
    x = 40 + i * 254
    card(x, 184, 238, 130, cor)
    texto(x + 18, 214, rot, 17, GRAY)
    texto(x + 18, 255, val, 40, cor, fontweight="bold")
    texto(x + 18, 294, nota, 15, GRAY)

secao(350, "LEITURA E QUALIDADE")
alertas = [(str(menor), "UFs com índice financeiro", "menor que o total", "#fdf0ef", RED),
           (str(n_ufs - len(ufs)), "UF(s) fora: detalhamento", "não soma o total", "#fdf8e6", AMBER),
           (f"{fecha}/{n_ufs}", "balanços em que ativo =", "passivo + PL", "#eef5fd", NAVY)]
for i, (val, l1, l2, fundo, cor) in enumerate(alertas):
    x = 40 + i * 338
    card(x, 370, 324, 92, fundo=fundo)
    texto(x + 16, 416, val, 32, cor, fontweight="bold")
    desl = 36 + 20 * len(val)
    texto(x + desl, 402, l1, 15, GRAY)
    texto(x + desl, 430, l2, 15, GRAY)

secao(498, "COMPARATIVO POR UF")
card(40, 518, 1000, 442)
texto(62, 550, "Liquidez corrente: total x financeira (escala log)", 20, fontweight="bold")
texto(62, 582, "●  Total", 16, BLUE)
texto(160, 582, "●  Financeira", 16, NAVY)
ax = eixo(100, 605, 920, 305)
pos = range(len(ufs))
ax.vlines(pos, tot, fin, color="#cbd5e6", lw=2)
ax.scatter(pos, tot, s=22, color=BLUE, zorder=3)
ax.scatter(pos, fin, s=22, color=NAVY, zorder=3)
ax.set_yscale("log")
ticks = [t for t in (0.25, 0.5, 1, 2, 4, 8, 16, 32) if min(tot + fin) / 1.3 <= t <= max(tot + fin) * 1.3]
ax.set_yticks(ticks, [f"{t:g}".replace(".", ",") for t in ticks])
ax.minorticks_off()
ax.axhline(1, color=RED, ls="--", lw=0.8)
ax.set_xticks(list(pos), ufs)
ax.set_xlim(-0.7, len(ufs) - 0.3)
for lab in ax.get_xticklabels():
    if lab.get_text() == "DF":
        lab.set(color=RED, fontweight="bold")

card(40, 980, 490, 320)
texto(62, 1012, "Faixas de liquidez financeira", 20, fontweight="bold")
faixas = [("Abaixo de 1", abaixo, RED),
          ("De 1 a 2", sum(1 <= v < 2 for v in fin), LIGHT),
          ("De 2 a 4", sum(2 <= v < 4 for v in fin), BLUE),
          ("4 ou mais", sum(v >= 4 for v in fin), NAVY)]
ax = fig.add_axes([55 / W, 1 - 1285 / H, 245 / W, 245 / H])
ax.pie([f[1] for f in faixas], colors=[f[2] for f in faixas], startangle=90,
       counterclock=False, wedgeprops={"width": 0.3, "edgecolor": "white"})
ax.text(0, 0, f"{len(ufs)}\nUFs", ha="center", va="center", fontsize=fs(24), color=NAVY, fontweight="bold")
for i, (nome, qtd, cor) in enumerate(faixas):
    y = 1100 + i * 40
    bg.add_patch(Rectangle((318, y - 7), 14, 14, fc=cor, ec="none"))
    texto(342, y, f"{nome}: {qtd}", 17, GRAY)

card(550, 980, 490, 320)
texto(572, 1012, "Liquidez financeira mediana", 20, fontweight="bold")
anos = sorted({r[0] for r in dados})
meds = [median(r[3] for r in dados if r[0] == a) for a in anos]
ax = eixo(580, 1055, 430, 200)
barras = ax.bar([str(a) for a in anos], meds, color=NAVY, width=0.55)
ax.bar_label(barras, labels=[br(v) for v in meds], fontsize=fs(18), color=NAVY, padding=3)
ax.set_yticks([])
ax.set_ylim(0, max(meds) * 1.2)

texto(W / 2, 1328, "github.com/AlanMacedo2019/pipeline-contas-publicas", 16, GRAY, ha="center")
Path("docs").mkdir(exist_ok=True)
fig.savefig("docs/painel.png", dpi=400)
print("docs/painel.png")
