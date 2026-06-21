"""Generación de gráficas (PNG) a partir de los resultados de auditoría.

Las mismas funciones se usan en la vista web (incrustadas como base64 en el
HTML) y en el bot de Telegram (enviadas como foto), para que ambos canales
muestren exactamente la misma información visual.
"""

import base64
import io
from collections import Counter

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

RISK_LABELS = {
    "CONFIABLE": "Confiable",
    "REQUIERE_REVISION_HUMANA": "Requiere revisión",
    "NO_APTO_PARA_IA_O_B2B": "No apto IA/B2B",
    "ERROR_PROCESAMIENTO": "Error de formato",
}

RISK_COLORS = {
    "CONFIABLE": "#4f9d69",
    "REQUIERE_REVISION_HUMANA": "#e0a23d",
    "NO_APTO_PARA_IA_O_B2B": "#c1473a",
    "ERROR_PROCESAMIENTO": "#6b7280",
}

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9,
    "axes.edgecolor": "#e4e4e7",
    "axes.linewidth": 0.8,
    "axes.titleweight": "600",
    "axes.titlesize": 10,
    "axes.labelcolor": "#52525b",
    "axes.labelsize": 8.5,
    "xtick.color": "#71717a",
    "ytick.color": "#71717a",
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "figure.facecolor": "#ffffff",
    "axes.facecolor": "#ffffff",
    "axes.spines.top": False,
    "axes.spines.right": False,
})

PROFESSIONAL_PALETTE = {
    "blue": "#1f6feb",
    "teal": "#1faea4",
    "orange": "#f59e0b",
    "red": "#dc2626",
    "slate": "#64748b",
    "violet": "#6366f1",
}


def _fig_to_base64(fig) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=140)
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode("ascii")


def _fig_to_bytes(fig) -> bytes:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=140)
    plt.close(fig)
    buf.seek(0)
    return buf.read()


def risk_distribution_chart(summary: dict, as_bytes: bool = False):
    items = [(k, v) for k, v in summary.items() if v or k in ("CONFIABLE", "REQUIERE_REVISION_HUMANA", "NO_APTO_PARA_IA_O_B2B")]
    labels = [RISK_LABELS.get(k, k) for k, _ in items]
    values = [v for _, v in items]
    colors = [RISK_COLORS.get(k, "#999999") for k, _ in items]

    fig, ax = plt.subplots(figsize=(5.2, 4))
    bars = ax.bar(labels, values, color=colors, edgecolor="none", width=0.6)
    ax.set_title("Distribución por clasificación")
    ax.set_ylabel("Registros")
    ax.tick_params(axis="x", rotation=12)
    for bar, value in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height(), str(value), ha="center", va="bottom", fontsize=9)
    fig.tight_layout()
    return _fig_to_bytes(fig) if as_bytes else _fig_to_base64(fig)


def top_rules_chart(results: list[dict], top_n: int = 8, as_bytes: bool = False):
    counter: Counter = Counter()
    for r in results:
        for hit in r.get("rule_hits", []):
            counter[hit["rule_id"]] += 1
    most_common = counter.most_common(top_n)
    if not most_common:
        most_common = [("sin alertas", 0)]
    labels, values = zip(*most_common)

    fig, ax = plt.subplots(figsize=(5.8, 4))
    ax.barh(labels, values, color="#52525b", edgecolor="none", height=0.6)
    ax.invert_yaxis()
    ax.set_title("Reglas más activadas")
    ax.set_xlabel("Activaciones")
    fig.tight_layout()
    return _fig_to_bytes(fig) if as_bytes else _fig_to_base64(fig)


def risk_score_histogram_chart(results: list[dict], as_bytes: bool = False):
    scores = [r.get("risk_score", 0) for r in results]
    if not scores:
        scores = [0]

    fig, ax = plt.subplots(figsize=(6, 4))
    ax.hist(scores, bins=[0, 15, 30, 45, 60, 75, 90, 101], color="#71717a", edgecolor="#ffffff", linewidth=0.8)
    ax.set_title("Distribución de scores")
    ax.set_xlabel("Score")
    ax.set_ylabel("Registros")
    fig.tight_layout()
    return _fig_to_bytes(fig) if as_bytes else _fig_to_base64(fig)


def risk_score_timeline_chart(results: list[dict], as_bytes: bool = False):
    scores = [r.get("risk_score", 0) for r in results]
    if not scores:
        scores = [0]

    x_axis = list(range(1, len(scores) + 1))
    rolling_avg = []
    acc = 0
    for idx, score in enumerate(scores, start=1):
        acc += score
        rolling_avg.append(round(acc / idx, 2))

    fig, ax = plt.subplots(figsize=(6.2, 4))
    ax.plot(x_axis, scores, color="#a1a1aa", linewidth=1.2, alpha=0.9, label="Por registro")
    ax.plot(x_axis, rolling_avg, color="#18181b", linewidth=1.8, label="Promedio acumulado")
    ax.set_title("Tendencia del análisis")
    ax.set_xlabel("Registro")
    ax.set_ylabel("Score")
    ax.set_ylim(0, 100)
    ax.grid(axis="y", alpha=0.2)
    ax.legend(loc="upper right", fontsize=8)
    fig.tight_layout()
    return _fig_to_bytes(fig) if as_bytes else _fig_to_base64(fig)


def risk_class_share_chart(summary: dict, as_bytes: bool = False):
    ordered = [
        ("CONFIABLE", summary.get("CONFIABLE", 0)),
        ("REQUIERE_REVISION_HUMANA", summary.get("REQUIERE_REVISION_HUMANA", 0)),
        ("NO_APTO_PARA_IA_O_B2B", summary.get("NO_APTO_PARA_IA_O_B2B", 0)),
    ]
    labels = [RISK_LABELS[k] for k, _ in ordered]
    values = [v for _, v in ordered]
    total = sum(values)
    if total == 0:
        values = [1, 0, 0]

    fig, ax = plt.subplots(figsize=(5.2, 4))
    colors = [RISK_COLORS[k] for k, _ in ordered]
    wedges, texts, autotexts = ax.pie(
        values,
        labels=labels,
        colors=colors,
        startangle=120,
        autopct="%1.1f%%",
        pctdistance=0.75,
        wedgeprops={"linewidth": 1, "edgecolor": "#ffffff"},
    )
    for t in autotexts:
        t.set_color("#1f2937")
        t.set_fontsize(8)
    centre = plt.Circle((0, 0), 0.45, fc="white")
    ax.add_artist(centre)
    ax.set_title("Participación porcentual")
    fig.tight_layout()
    return _fig_to_bytes(fig) if as_bytes else _fig_to_base64(fig)


def rule_dimension_chart(results: list[dict], as_bytes: bool = False):
    counter: Counter = Counter()
    for r in results:
        for hit in r.get("rule_hits", []):
            counter[hit.get("dimension", "otra")] += 1

    if not counter:
        counter["sin_alertas"] = 0

    labels = list(counter.keys())
    values = list(counter.values())
    colors = [
        PROFESSIONAL_PALETTE["blue"],
        PROFESSIONAL_PALETTE["teal"],
        PROFESSIONAL_PALETTE["orange"],
        PROFESSIONAL_PALETTE["red"],
        PROFESSIONAL_PALETTE["violet"],
    ]

    fig, ax = plt.subplots(figsize=(6, 4))
    bars = ax.bar(labels, values, color=colors[: len(labels)], edgecolor="none", width=0.6)
    for bar, value in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width() / 2, value, str(value), ha="center", va="bottom", fontsize=8)
    ax.set_title("Alertas por dimensión")
    ax.set_ylabel("Activaciones")
    ax.tick_params(axis="x", rotation=18)
    fig.tight_layout()
    return _fig_to_bytes(fig) if as_bytes else _fig_to_base64(fig)
