"""Catálogo de reglas de gobernanza y perfiles de material.

Este módulo es un puerto directo de la lógica original del proyecto
``agro_ai_governance_pro`` (FastAPI) hacia Django, para que la unidad de
negocio (qué hace que un registro sea riesgoso) sea idéntica en ambos
proyectos y en los dos canales de entrada (web y Telegram).
"""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class RuleDefinition:
    rule_id: str
    name: str
    dimension: str
    severity: str
    weight: int
    description: str


MATERIAL_PROFILES: dict[str, dict[str, tuple[float, float]]] = {
    "citrus_peel": {
        "moisture_pct": (60, 85),
        "ph": (3.0, 5.5),
        "protein_pct": (4, 10),
        "fiber_pct": (8, 25),
        "contaminants_ppm": (0, 5),
        "aflatoxin_ppb": (0, 10),
        "volume_kg": (80, 25000),
    },
    "corn_residue": {
        "moisture_pct": (8, 20),
        "ph": (5.5, 7.5),
        "protein_pct": (5, 12),
        "fiber_pct": (15, 40),
        "contaminants_ppm": (0, 3),
        "aflatoxin_ppb": (0, 20),
        "volume_kg": (100, 30000),
    },
    "rice_husk": {
        "moisture_pct": (5, 15),
        "ph": (5.0, 8.0),
        "protein_pct": (1, 6),
        "fiber_pct": (30, 55),
        "contaminants_ppm": (0, 4),
        "aflatoxin_ppb": (0, 10),
        "volume_kg": (100, 40000),
    },
    "coffee_pulp": {
        "moisture_pct": (65, 88),
        "ph": (3.8, 5.2),
        "protein_pct": (7, 14),
        "fiber_pct": (10, 35),
        "contaminants_ppm": (0, 5),
        "aflatoxin_ppb": (0, 10),
        "volume_kg": (50, 22000),
    },
    "cacao_pod_husk": {
        "moisture_pct": (55, 85),
        "ph": (4.5, 6.8),
        "protein_pct": (4, 11),
        "fiber_pct": (20, 45),
        "contaminants_ppm": (0, 5),
        "aflatoxin_ppb": (0, 10),
        "volume_kg": (50, 18000),
    },
    "banana_peel": {
        "moisture_pct": (65, 90),
        "ph": (4.5, 6.5),
        "protein_pct": (3, 9),
        "fiber_pct": (8, 25),
        "contaminants_ppm": (0, 5),
        "aflatoxin_ppb": (0, 10),
        "volume_kg": (50, 20000),
    },
    "sugarcane_bagasse": {
        "moisture_pct": (40, 60),
        "ph": (5.0, 7.2),
        "protein_pct": (1, 5),
        "fiber_pct": (35, 60),
        "contaminants_ppm": (0, 5),
        "aflatoxin_ppb": (0, 10),
        "volume_kg": (200, 50000),
    },
}

HIGH_RISK_USES = {"animal_feed", "cosmetics", "food_ingredient"}
BIOSECURITY_USES = {"animal_feed", "food_ingredient"}

RULE_CATALOG: dict[str, RuleDefinition] = {
    "GOV-001": RuleDefinition("GOV-001", "Trazabilidad de origen ausente", "traceability", "high", 35, "El identificador de trazabilidad de origen falta o no es válido."),
    "GOV-002": RuleDefinition("GOV-002", "Certificado ausente para uso sensible", "accountability", "high", 35, "El uso previsto de alto riesgo requiere evidencia de certificado."),
    "GOV-003": RuleDefinition("GOV-003", "Tipo de material desconocido", "data_quality", "critical", 60, "El material está fuera del catálogo gobernado."),
    "BIO-001": RuleDefinition("BIO-001", "Composición fuera de rango esperado", "biosecurity", "medium", 18, "Un valor físico o químico está fuera del rango esperado para el material."),
    "BIO-002": RuleDefinition("BIO-002", "Umbral de contaminantes superado", "biosecurity", "critical", 50, "Los contaminantes superan el perfil aceptado para el uso previsto."),
    "BIO-003": RuleDefinition("BIO-003", "Tamizaje de patógenos fallido", "biosecurity", "critical", 50, "El tamizaje de patógenos indica material inseguro para reinserción."),
    "VOL-001": RuleDefinition("VOL-001", "Volumen fuera de rango plausible", "data_quality", "medium", 20, "El volumen reportado está fuera del rango operacional plausible."),
    "TIME-001": RuleDefinition("TIME-001", "Inconsistencia temporal", "traceability", "medium", 20, "Las fechas son futuras o el reporte es anterior a la recolección."),
    "ENV-001": RuleDefinition("ENV-001", "Afirmación de sostenibilidad sin respaldo", "greenwashing", "medium", 20, "El ahorro de CO2e declarado es inusualmente alto y no está respaldado por certificado."),
    "DATA-000": RuleDefinition("DATA-000", "Fila no procesable", "data_quality", "critical", 100, "La fila del documento no pudo convertirse al esquema esperado."),
}


def public_rule_catalog() -> list[dict[str, Any]]:
    return [rule.__dict__ for rule in RULE_CATALOG.values()]
