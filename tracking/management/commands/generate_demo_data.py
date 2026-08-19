"""
Semaine 3 — Génération de données de trafic simulées.

Contrairement au script "à la main" utilisé en Semaine 2 (qui servait juste
à avoir des graphiques non vides), cette commande génère un historique
réaliste ET inclut, par défaut, un pic de trafic volontaire un jour donné
-- indispensable pour pouvoir démontrer la détection d'anomalie (Pandas ne
peut rien détecter s'il n'y a jamais eu d'anomalie dans les données).

Usage :
    python manage.py generate_demo_data --domain atelier-amal.demo --days 45
    python manage.py generate_demo_data --domain atelier-amal.demo --spike-day 3 --spike-multiplier 4
    python manage.py generate_demo_data --domain atelier-amal.demo --reset
"""

import random
from datetime import timedelta, datetime, time

from django.core.management.base import BaseCommand
from django.utils import timezone

from tracking.models import Website, Visitor, PageVisit

PAGES = ["/accueil", "/services", "/contact"]
BROWSERS = ["Chrome", "Chrome", "Chrome", "Firefox", "Safari"]
DEVICES = ["mobile", "mobile", "desktop", "desktop", "tablet"]
COUNTRIES = ["MA", "MA", "MA", "FR", "ES"]


class Command(BaseCommand):
    help = "Génère un historique de visites simulées, avec un pic de trafic volontaire (pour la détection d'anomalie)."

    def add_arguments(self, parser):
        parser.add_argument("--domain", type=str, default="atelier-amal.demo",
                             help="Domaine du Website à peupler (créé s'il n'existe pas).")
        parser.add_argument("--name", type=str, default="Atelier Amal",
                             help="Nom du site (utilisé seulement à la création).")
        parser.add_argument("--days", type=int, default=45,
                             help="Nombre de jours d'historique à générer.")
        parser.add_argument("--min-daily", type=int, default=4,
                             help="Nombre minimum de visiteurs par jour (jour normal).")
        parser.add_argument("--max-daily", type=int, default=14,
                             help="Nombre maximum de visiteurs par jour (jour normal).")
        parser.add_argument("--spike-day", type=int, default=1,
                             help="Il y a combien de jours placer le pic de trafic (1 = hier, 0 = aujourd'hui).")
        parser.add_argument("--spike-multiplier", type=float, default=4.0,
                             help="Facteur multiplicateur du trafic ce jour-là par rapport à la moyenne.")
        parser.add_argument("--reset", action="store_true",
                             help="Supprime les visites existantes de ce site avant de regénérer.")

    def handle(self, *args, **options):
        website, created = Website.objects.get_or_create(
            domain=options["domain"], defaults={"name": options["name"]}
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f"Site créé : {website.name} ({website.domain})"))

        if options["reset"]:
            deleted, _ = Visitor.objects.filter(website=website).delete()
            self.stdout.write(f"{deleted} enregistrements existants supprimés.")

        now = timezone.now()
        today_local = timezone.localdate()
        total_created = 0

        for day_offset in range(options["days"]):
            target_date = today_local - timedelta(days=day_offset)
            n = random.randint(options["min_daily"], options["max_daily"])

            if day_offset == options["spike_day"]:
                n = int(n * options["spike_multiplier"])
                self.stdout.write(self.style.WARNING(
                    f"  -> pic volontaire il y a {day_offset} jour(s) ({target_date}) : {n} visiteurs"
                ))

            for _ in range(n):
                visitor = Visitor.objects.create(
                    website=website,
                    ip=f"105.12.{random.randint(0,254)}.{random.randint(1,254)}",
                    browser=random.choice(BROWSERS),
                    device=random.choice(DEVICES),
                    country=random.choice(COUNTRIES),
                )
                # visit_time a auto_now_add=True ; on le corrige après coup.
                # On choisit une heure aléatoire DANS la journée cible (et
                # jamais dans le futur pour le jour courant), pour être sûr
                # que la visite reste comptée sur la bonne date -- un simple
                # décalage en minutes peut sinon faire déborder sur la
                # veille ou le lendemain selon l'heure d'exécution du script.
                if day_offset == 0:
                    latest = now
                else:
                    latest = timezone.make_aware(datetime.combine(target_date, time(23, 59, 59)))
                earliest = timezone.make_aware(datetime.combine(target_date, time(0, 0, 0)))
                span_seconds = max(int((latest - earliest).total_seconds()), 1)
                visit_time = earliest + timedelta(seconds=random.randint(0, span_seconds))

                visitor.visit_time = visit_time
                visitor.save(update_fields=["visit_time"])

                PageVisit.objects.create(
                    visitor=visitor,
                    page=random.choice(PAGES),
                    duration=random.randint(5, 180),
                )
                total_created += 1

        self.stdout.write(self.style.SUCCESS(
            f"Terminé : {total_created} visites générées sur {options['days']} jours pour {website.domain}."
        ))
