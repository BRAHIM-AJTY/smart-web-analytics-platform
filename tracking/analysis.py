"""
Semaine 3 — Analyse des données avec Pandas + détection simple d'anomalies.

Ce module ne contient volontairement aucun modèle de Machine Learning
complexe (conformément au cahier des charges) : la détection repose sur
une règle statistique simple — comparaison du trafic du jour à la moyenne
mobile des 7 derniers jours.
"""

from dataclasses import dataclass, asdict
from datetime import timedelta

import pandas as pd
from django.conf import settings
from django.utils import timezone

from .models import Visitor, PageVisit

# Seuil de variation (en %) au-delà duquel on considère le trafic comme
# anormal (à la hausse ou à la baisse).
ANOMALY_THRESHOLD_PCT = 30.0


def get_visits_dataframe(website, days=60) -> pd.DataFrame:
    """
    Charge les visites d'un Website sur les `days` derniers jours dans un
    DataFrame Pandas, une ligne par Visitor.
    """
    since = timezone.now() - timedelta(days=days)
    qs = Visitor.objects.filter(website=website, visit_time__gte=since).values(
        "id", "visit_time", "device", "browser", "country"
    )
    df = pd.DataFrame.from_records(qs)
    if df.empty:
        return df
    # visit_time est stocké en UTC (USE_TZ=True) ; on le convertit vers le
    # fuseau local (settings.TIME_ZONE) avant d'en extraire la date, sinon
    # une visite comme 00h30 heure locale (23h30 UTC la veille) serait
    # comptée sur le mauvais jour -- décalage qui fausserait silencieusement
    # la comparaison avec timezone.localdate() plus bas.
    df["visit_time"] = pd.to_datetime(df["visit_time"], utc=True).dt.tz_convert(settings.TIME_ZONE)
    df["date"] = df["visit_time"].dt.date
    return df


def daily_visit_counts(df: pd.DataFrame) -> pd.Series:
    """Nombre de visites par jour (Series indexée par date, triée)."""
    if df.empty:
        return pd.Series(dtype=int)
    return df.groupby("date").size().sort_index()


def device_breakdown(df: pd.DataFrame) -> pd.Series:
    """Répartition des visites par type d'appareil (%)."""
    if df.empty:
        return pd.Series(dtype=float)
    counts = df["device"].value_counts()
    return (counts / counts.sum() * 100).round(1)


def top_pages(website, days=60, limit=5) -> pd.DataFrame:
    """Classement des pages les plus visitées (nombre de vues, durée moyenne)."""
    since = timezone.now() - timedelta(days=days)
    qs = PageVisit.objects.filter(
        visitor__website=website, visitor__visit_time__gte=since
    ).values("page", "duration")
    df = pd.DataFrame.from_records(qs)
    if df.empty:
        return df
    grouped = df.groupby("page").agg(vues=("page", "count"), duree_moyenne=("duration", "mean")).reset_index()
    grouped["duree_moyenne"] = grouped["duree_moyenne"].round(1)
    return grouped.sort_values("vues", ascending=False).head(limit)


@dataclass
class AnomalyResult:
    website_id: int
    today_count: int
    average_7d: float
    variation_pct: float
    level: str          # "hausse" | "baisse" | "stable" | "indisponible"
    message: str


def detect_traffic_anomaly(website, reference_date=None) -> AnomalyResult:
    """
    Compare le trafic du jour de référence (par défaut aujourd'hui) à la
    moyenne mobile des 7 jours précédents, et retourne un message adapté.

    Règle simple (pas de Machine Learning) :
        variation = (trafic_du_jour - moyenne_7j) / moyenne_7j * 100
        si variation >= +30%  -> "hausse"
        si variation <= -30%  -> "baisse"
        sinon                 -> "stable"
    """
    df = get_visits_dataframe(website, days=30)
    if df.empty:
        return AnomalyResult(website.id, 0, 0.0, 0.0, "indisponible",
                              "Pas encore assez de données pour analyser le trafic.")

    counts = daily_visit_counts(df)
    ref_date = (reference_date or timezone.localdate())

    today_count = int(counts.get(ref_date, 0))

    window_start = ref_date - timedelta(days=7)
    previous_days = counts[(counts.index >= window_start) & (counts.index < ref_date)]

    if previous_days.empty or previous_days.mean() == 0:
        return AnomalyResult(website.id, today_count, 0.0, 0.0, "indisponible",
                              "Historique insuffisant sur les 7 derniers jours pour comparer.")

    average_7d = float(previous_days.mean())
    variation_pct = round((today_count - average_7d) / average_7d * 100, 1)

    if variation_pct >= ANOMALY_THRESHOLD_PCT:
        level = "hausse"
        message = f"Le trafic a augmenté de {variation_pct:+.1f}% par rapport à la moyenne des 7 derniers jours."
    elif variation_pct <= -ANOMALY_THRESHOLD_PCT:
        level = "baisse"
        message = (f"Le trafic a baissé de {variation_pct:.1f}% par rapport à la moyenne des 7 derniers jours. "
                    "Vérifiez vos campagnes marketing ou la disponibilité du site.")
    else:
        level = "stable"
        message = f"Le trafic est stable ({variation_pct:+.1f}% par rapport à la moyenne des 7 derniers jours)."

    return AnomalyResult(website.id, today_count, round(average_7d, 1), variation_pct, level, message)


def anomaly_result_to_dict(result: AnomalyResult) -> dict:
    return asdict(result)
