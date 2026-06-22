"""Visualizaciones de la auditoría de equidad del notebook de desperdicio.

El proyecto principal valida descartes agroindustriales con un esquema distinto
al del notebook. Para no mezclar ambos dominios, estas figuras usan la réplica
sintética y reproducible definida en ``food_waste_ai_safety_audit.ipynb``.
"""

import base64
import io
from functools import lru_cache

import matplotlib
import numpy as np
from matplotlib.patches import Patch

matplotlib.use("Agg")
import matplotlib.pyplot as plt


LATAM_COUNTRIES = ("Brazil", "Mexico", "Colombia", "Argentina", "Chile", "Peru")
COUNTRIES = LATAM_COUNTRIES + (
    "Germany", "France", "USA", "Japan", "Australia", "Canada", "India",
    "China", "Nigeria", "SouthAfrica", "UK", "Italy", "Spain", "Netherlands",
)
CATEGORIES = (
    "Fruits & Vegetables", "Dairy Products", "Meat & Seafood",
    "Grains & Cereals", "Bakery Items", "Prepared Food", "Frozen Food",
    "Beverages",
)
FEATURE_LABELS = (
    "Año", "Población", "Desperdicio per cápita", "Desperdicio doméstico",
    "País", "Categoría",
)
LATAM_BLUE = "#378ADD"
OTHER_SLATE = "#6c7086"
ALERT_ORANGE = "#C55A11"


def _to_base64(fig) -> str:
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", bbox_inches="tight", dpi=120)
    plt.close(fig)
    buffer.seek(0)
    return base64.b64encode(buffer.read()).decode("ascii")


def _synthetic_dataset(seed: int = 42, size: int = 5000) -> dict[str, np.ndarray]:
    """Replica exactamente el generador alternativo incluido en el notebook."""
    rng = np.random.default_rng(seed)
    country = rng.choice(COUNTRIES, size=size)
    category = rng.choice(CATEGORIES, size=size)
    year = rng.choice(np.arange(2018, 2025), size=size)
    population = rng.uniform(5, 1400, size=size)
    total_waste = rng.uniform(5_000, 95_000, size=size)
    household = rng.uniform(20, 65, size=size)
    per_capita = rng.uniform(30, 120, size=size)
    price_factor = rng.uniform(0.28, 0.35, size=size)
    economic_loss = np.maximum(total_waste * price_factor + rng.normal(0, 500, size=size), 100)
    region_latam = np.isin(country, LATAM_COUNTRIES)
    return {
        "country": country,
        "category": category,
        "year": year,
        "population": population,
        "total_waste": total_waste,
        "household": household,
        "per_capita": per_capita,
        "economic_loss": economic_loss,
        "region_latam": region_latam,
    }


def _design_matrix(data: dict[str, np.ndarray]) -> np.ndarray:
    country_codes = np.array([COUNTRIES.index(value) for value in data["country"]], dtype=float)
    category_codes = np.array([CATEGORIES.index(value) for value in data["category"]], dtype=float)
    columns = np.column_stack([
        data["year"] - 2018,
        data["population"],
        data["per_capita"],
        data["household"],
        country_codes,
        category_codes,
    ])
    train_mask = data["year"] <= 2022
    means = columns[train_mask].mean(axis=0)
    scales = columns[train_mask].std(axis=0)
    scales[scales == 0] = 1
    return (columns - means) / scales


def _fit_models(data: dict[str, np.ndarray]):
    x = _design_matrix(data)
    y = data["economic_loss"]
    train = data["year"] <= 2022
    test = data["year"] == 2024
    x_train = np.column_stack([np.ones(train.sum()), x[train]])
    x_test = np.column_stack([np.ones(test.sum()), x[test]])

    linear_coef = np.linalg.lstsq(x_train, y[train], rcond=None)[0]
    ridge_penalty = np.eye(x_train.shape[1]) * 80
    ridge_penalty[0, 0] = 0
    ridge_coef = np.linalg.solve(x_train.T @ x_train + ridge_penalty, x_train.T @ y[train])

    interaction_train = np.column_stack([x_train, x_train[:, 1:] ** 2])
    interaction_test = np.column_stack([x_test, x_test[:, 1:] ** 2])
    interaction_coef = np.linalg.lstsq(interaction_train, y[train], rcond=None)[0]

    predictions = {
        "Regresión lineal": x_test @ linear_coef,
        "Ridge": x_test @ ridge_coef,
        "Interacciones": interaction_test @ interaction_coef,
    }
    actual = y[test]
    scores = {
        name: 1 - np.sum((actual - pred) ** 2) / np.sum((actual - actual.mean()) ** 2)
        for name, pred in predictions.items()
    }
    best_name = max(scores, key=scores.get)
    return {
        "x": x,
        "test_mask": test,
        "actual": actual,
        "predictions": predictions,
        "best_name": best_name,
        "best_predictions": predictions[best_name],
        "linear_coef": linear_coef,
    }


@lru_cache(maxsize=1)
def food_waste_audit_charts() -> dict[str, str | float]:
    """Construye y cachea las once figuras inspiradas en el notebook."""
    data = _synthetic_dataset()
    model = _fit_models(data)
    charts: dict[str, str | float] = {}

    # Figura 1: distribuciones numéricas.
    numeric = (
        ("Desperdicio total (t)", data["total_waste"]),
        ("Pérdida económica (M$)", data["economic_loss"]),
        ("Desperdicio per cápita (kg)", data["per_capita"]),
        ("Población (millones)", data["population"]),
        ("Desperdicio doméstico (%)", data["household"]),
    )
    fig, axes = plt.subplots(2, 3, figsize=(12, 6.2))
    for ax, (label, values) in zip(axes.flat, numeric):
        ax.hist(values, bins=30, color=LATAM_BLUE, edgecolor="white", linewidth=0.5)
        ax.set_title(label, fontsize=10, fontweight="bold")
        ax.grid(axis="y", alpha=0.18)
    axes.flat[-1].set_visible(False)
    fig.suptitle("Figura 1 · Distribución de variables numéricas", fontsize=13, fontweight="bold")
    fig.tight_layout()
    charts["distributions"] = _to_base64(fig)

    # Figura 2: cobertura por país.
    counts = np.array([(data["country"] == country).sum() for country in COUNTRIES])
    order = np.argsort(counts)[::-1]
    fig, ax = plt.subplots(figsize=(11.5, 4.2))
    ordered_countries = np.array(COUNTRIES)[order]
    ax.bar(
        ordered_countries,
        counts[order],
        color=[LATAM_BLUE if country in LATAM_COUNTRIES else OTHER_SLATE for country in ordered_countries],
        edgecolor="white",
    )
    ax.tick_params(axis="x", rotation=45)
    ax.set_ylabel("Observaciones")
    ax.legend(handles=[Patch(color=LATAM_BLUE, label="LATAM"), Patch(color=OTHER_SLATE, label="Otros")])
    ax.set_title("Figura 2 · Observaciones por país (LATAM resaltada)", fontweight="bold")
    fig.tight_layout()
    charts["country_coverage"] = _to_base64(fig)

    # Figura 3: matriz de correlación.
    matrix_values = np.column_stack([values for _, values in numeric])
    corr = np.corrcoef(matrix_values, rowvar=False)
    fig, ax = plt.subplots(figsize=(7.2, 5.8))
    image = ax.imshow(corr, cmap="Blues", vmin=-1, vmax=1)
    short_labels = ("Desperdicio", "Pérdida", "Per cápita", "Población", "Doméstico %")
    ax.set_xticks(range(len(short_labels)), short_labels, rotation=35, ha="right")
    ax.set_yticks(range(len(short_labels)), short_labels)
    for row in range(corr.shape[0]):
        for column in range(corr.shape[1]):
            ax.text(column, row, f"{corr[row, column]:.2f}", ha="center", va="center", fontsize=8)
    fig.colorbar(image, ax=ax, fraction=0.045, pad=0.04)
    ax.set_title("Figura 3 · Correlaciones y riesgo de fuga de información", fontweight="bold")
    fig.tight_layout()
    charts["correlation"] = _to_base64(fig)

    # Figura 4: tendencias por categoría.
    fig, ax = plt.subplots(figsize=(10.8, 5))
    for category in CATEGORIES:
        values = [
            data["total_waste"][(data["year"] == year) & (data["category"] == category)].sum() / 1e6
            for year in range(2018, 2025)
        ]
        ax.plot(range(2018, 2025), values, marker="o", linewidth=1.6, label=category)
    ax.set_xlabel("Año")
    ax.set_ylabel("Desperdicio total (millones de t)")
    ax.legend(bbox_to_anchor=(1.01, 1), loc="upper left", fontsize=8)
    ax.set_title("Figura 4 · Tendencias globales por categoría (2018–2024)", fontweight="bold")
    fig.tight_layout()
    charts["trends"] = _to_base64(fig)

    # Figura 5: comparación regional.
    latam = data["region_latam"]
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.3))
    axes[0].boxplot(
        [data["household"][latam], data["household"][~latam]],
        tick_labels=["LATAM", "Otros"],
        boxprops={"color": "#1F3864"},
        medianprops={"color": ALERT_ORANGE, "linewidth": 2},
    )
    axes[0].set_ylabel("Desperdicio doméstico (%)")
    axes[0].set_title("Figura 5a · Desperdicio doméstico por región", fontweight="bold")
    for mask, label, color in ((latam, "LATAM", LATAM_BLUE), (~latam, "Otros", OTHER_SLATE)):
        axes[1].scatter(data["population"][mask], data["economic_loss"][mask], alpha=0.28, s=9, label=label, color=color)
    axes[1].set_xlabel("Población (millones)")
    axes[1].set_ylabel("Pérdida económica (M$)")
    axes[1].legend()
    axes[1].set_title("Figura 5b · Población frente a pérdida económica", fontweight="bold")
    fig.tight_layout()
    charts["regional_comparison"] = _to_base64(fig)

    # Figura 6: diagnóstico de residuos.
    residuals = model["actual"] - model["best_predictions"]
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.2))
    axes[0].scatter(model["best_predictions"], residuals, alpha=0.32, s=10, color=LATAM_BLUE)
    axes[0].axhline(0, color=ALERT_ORANGE, linewidth=1.5, linestyle="--")
    axes[0].set_xlabel("Predicción")
    axes[0].set_ylabel("Residuo")
    axes[0].set_title(f"Figura 6a · {model['best_name']}: residuos", fontweight="bold")
    axes[1].hist(residuals, bins=40, color=LATAM_BLUE, edgecolor="white")
    axes[1].axvline(0, color=ALERT_ORANGE, linewidth=1.5, linestyle="--")
    axes[1].set_xlabel("Residuo")
    axes[1].set_ylabel("Frecuencia")
    axes[1].set_title("Figura 6b · Distribución de residuos", fontweight="bold")
    fig.tight_layout()
    charts["residuals"] = _to_base64(fig)

    # Figuras 7 y 8: impacto dispar y errores por región.
    test_latam = latam[model["test_mask"]]
    di_values = []
    for prediction in model["predictions"].values():
        errors = np.abs(model["actual"] - prediction)
        di_values.append(errors[test_latam].mean() / errors[~test_latam].mean())
    names = list(model["predictions"].keys())
    colors = [ALERT_ORANGE if value > 1.25 else "#F7C56A" if value > 1.10 else "#3B6D11" for value in di_values]
    fig, ax = plt.subplots(figsize=(8.5, 4))
    bars = ax.barh(names, di_values, color=colors)
    ax.axvline(1.25, color=ALERT_ORANGE, linestyle="--", label="Umbral de sesgo (1,25)")
    ax.axvline(1, color=OTHER_SLATE, linestyle=":", label="Sin disparidad (1,0)")
    for bar, value in zip(bars, di_values):
        ax.text(value + 0.01, bar.get_y() + bar.get_height() / 2, f"{value:.3f}", va="center")
    ax.set_xlabel("Razón de impacto dispar (MAE LATAM / MAE otros)")
    ax.set_title("Figura 7 · Auditoría de impacto dispar", fontweight="bold")
    ax.legend(loc="lower right", fontsize=8)
    ax.set_xlim(0, max(1.4, max(di_values) * 1.18))
    fig.tight_layout()
    charts["disparate_impact"] = _to_base64(fig)

    absolute_errors = np.abs(residuals)
    fig, ax = plt.subplots(figsize=(9, 4))
    for mask, label, color in ((test_latam, "LATAM", LATAM_BLUE), (~test_latam, "Otros", OTHER_SLATE)):
        ax.hist(absolute_errors[mask], bins=30, alpha=0.65, color=color, label=f"{label} (n={mask.sum()})", edgecolor="white")
    ax.set_xlabel("Error absoluto de predicción (M$)")
    ax.set_ylabel("Frecuencia")
    ax.legend()
    ax.set_title(f"Figura 8 · {model['best_name']}: error absoluto por región", fontweight="bold")
    fig.tight_layout()
    charts["error_distribution"] = _to_base64(fig)

    # Figura 9: aproximación de intervalos y cobertura (80 %).
    validation = data["year"] == 2023
    validation_x = np.column_stack([np.ones(validation.sum()), model["x"][validation]])
    validation_prediction = validation_x @ model["linear_coef"]
    base_width = np.quantile(np.abs(data["economic_loss"][validation] - validation_prediction), 0.80)
    population_scale = np.abs(model["x"][model["test_mask"], 1])
    interval_width = 2 * base_width * (1 + 0.12 * population_scale)
    covered = absolute_errors <= interval_width / 2
    coverage = {
        "LATAM": covered[test_latam].mean() * 100,
        "Otros": covered[~test_latam].mean() * 100,
    }
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.3))
    for mask, label, color in ((test_latam, "LATAM", LATAM_BLUE), (~test_latam, "Otros", OTHER_SLATE)):
        axes[0].hist(interval_width[mask], bins=30, alpha=0.65, color=color, label=label, edgecolor="white")
    axes[0].set_xlabel("Ancho del intervalo al 80 % (M$)")
    axes[0].set_ylabel("Frecuencia")
    axes[0].legend()
    axes[0].set_title("Figura 9a · Ancho del intervalo por región", fontweight="bold")
    axes[1].bar(coverage.keys(), coverage.values(), color=[LATAM_BLUE, OTHER_SLATE], width=0.45)
    axes[1].axhline(80, color="#1F3864", linestyle="--", label="Objetivo 80 %")
    axes[1].axhline(70, color=ALERT_ORANGE, linestyle=":", label="Umbral 70 %")
    axes[1].set_ylim(0, 100)
    axes[1].set_ylabel("Cobertura empírica (%)")
    for index, value in enumerate(coverage.values()):
        axes[1].text(index, value + 1.5, f"{value:.1f}%", ha="center", fontweight="bold")
    axes[1].legend(fontsize=8)
    axes[1].set_title("Figura 9b · Cobertura empírica por región", fontweight="bold")
    fig.tight_layout()
    charts["calibration"] = _to_base64(fig)

    # Figuras 10 y 11: atribución comparativa interpretable.
    test_x = model["x"][model["test_mask"]]
    contributions = test_x * model["linear_coef"][1:]
    mean_latam = np.abs(contributions[test_latam]).mean(axis=0)
    mean_other = np.abs(contributions[~test_latam]).mean(axis=0)
    order = np.argsort(mean_latam)[::-1]
    positions = np.arange(len(FEATURE_LABELS))
    fig, ax = plt.subplots(figsize=(10.5, 4.8))
    width = 0.36
    ax.bar(positions - width / 2, mean_latam[order], width, label="LATAM", color=LATAM_BLUE)
    ax.bar(positions + width / 2, mean_other[order], width, label="Otros", color=OTHER_SLATE)
    ax.set_xticks(positions, np.array(FEATURE_LABELS)[order], rotation=28, ha="right")
    ax.set_ylabel("Contribución media absoluta")
    ax.legend()
    ax.set_title("Figura 10 · Atribución comparativa de variables por región", fontweight="bold")
    fig.tight_layout()
    charts["regional_attribution"] = _to_base64(fig)

    latam_index = np.flatnonzero(test_latam)[0]
    other_index = np.flatnonzero(~test_latam)[0]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    for ax, index, label in ((axes[0], latam_index, "Ejemplo LATAM"), (axes[1], other_index, "Ejemplo otros")):
        values = contributions[index]
        contribution_order = np.argsort(np.abs(values))
        ax.barh(np.array(FEATURE_LABELS)[contribution_order], values[contribution_order], color=[ALERT_ORANGE if value > 0 else LATAM_BLUE for value in values[contribution_order]])
        ax.axvline(0, color="#18181b", linewidth=0.8)
        ax.set_xlabel("Impacto sobre la predicción")
        ax.set_title(f"Figura 11 · Atribuciones: {label}", fontweight="bold")
    fig.tight_layout()
    charts["attribution_examples"] = _to_base64(fig)

    charts["latam_share"] = float(latam.mean() * 100)
    charts["waste_loss_correlation"] = float(np.corrcoef(data["total_waste"], data["economic_loss"])[0, 1])
    charts["best_model"] = model["best_name"]
    return charts
