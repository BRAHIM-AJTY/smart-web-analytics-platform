"""
Semaine 3 — Détection d'anomalies de trafic (à exécuter manuellement ou via
une tâche planifiée, ex. une entrée cron quotidienne).

Usage :
    python manage.py detect_anomalies
"""

from django.core.management.base import BaseCommand

from tracking.analysis import detect_traffic_anomaly
from tracking.models import Website, TrafficAlert


class Command(BaseCommand):
    help = "Analyse le trafic de chaque site suivi et enregistre une TrafficAlert en cas d'anomalie."

    def handle(self, *args, **options):
        websites = Website.objects.all()
        if not websites:
            self.stdout.write("Aucun site suivi.")
            return

        for website in websites:
            result = detect_traffic_anomaly(website)
            self.stdout.write(f"{website.name} ({website.domain}) -> {result.level} : {result.message}")

            if result.level in ("hausse", "baisse"):
                TrafficAlert.objects.create(
                    website=website,
                    variation_pct=result.variation_pct,
                    message=result.message,
                )
                self.stdout.write(self.style.SUCCESS("  -> alerte enregistrée."))
