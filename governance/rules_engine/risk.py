from typing import Literal

RiskClass = Literal["CONFIABLE", "REQUIERE_REVISION_HUMANA", "NO_APTO_PARA_IA_O_B2B", "ERROR_PROCESAMIENTO"]


def classify_risk(score: int) -> RiskClass:
    if score >= 70:
        return "NO_APTO_PARA_IA_O_B2B"
    if score >= 35:
        return "REQUIERE_REVISION_HUMANA"
    return "CONFIABLE"
