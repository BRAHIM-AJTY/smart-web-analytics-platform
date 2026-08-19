"""
Modèles de données - Semaine 1
Correspondance directe avec le diagramme de classes / schéma BDD
(voir Analyse_UML_Smart_Web_Analytics.docx).
"""

import uuid
from django.db import models


class Website(models.Model):
    """Un site web client dont le trafic est suivi."""

    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=150)
    domain = models.CharField(max_length=200, unique=True)
    tracking_key = models.UUIDField(default=uuid.uuid4, editable=False, unique=True,
                                     help_text="Clé publique insérée dans le script de tracking du site client.")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "website"
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.domain})"

    def get_visits(self):
        """Retourne l'ensemble des PageVisit liées à ce site."""
        return PageVisit.objects.filter(visitor__website=self)


class Visitor(models.Model):
    """Une session de visite identifiée sur un Website."""

    DEVICE_CHOICES = [
        ("mobile", "Mobile"),
        ("desktop", "Desktop"),
        ("tablet", "Tablette"),
        ("other", "Autre"),
    ]

    id = models.AutoField(primary_key=True)
    website = models.ForeignKey(Website, on_delete=models.CASCADE, related_name="visitors")
    ip = models.GenericIPAddressField()
    browser = models.CharField(max_length=50, blank=True)
    device = models.CharField(max_length=20, choices=DEVICE_CHOICES, default="other")
    country = models.CharField(max_length=60, blank=True)
    visit_time = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "visitor"
        ordering = ["-visit_time"]
        indexes = [
            models.Index(fields=["website", "visit_time"]),
        ]

    def __str__(self):
        return f"Visitor #{self.id} - {self.website.name} - {self.visit_time:%Y-%m-%d %H:%M}"

    def get_page_visits(self):
        return self.page_visits.all()


class PageVisit(models.Model):
    """La consultation d'une page précise au sein d'une visite (Visitor)."""

    id = models.AutoField(primary_key=True)
    visitor = models.ForeignKey(Visitor, on_delete=models.CASCADE, related_name="page_visits")
    page = models.CharField(max_length=200)
    duration = models.PositiveIntegerField(default=0, help_text="Durée passée sur la page, en secondes.")

    class Meta:
        db_table = "page_visit"
        indexes = [
            models.Index(fields=["page"]),
        ]

    def __str__(self):
        return f"{self.page} ({self.duration}s)"


class TrafficAlert(models.Model):
    """Alerte générée automatiquement lors d'une anomalie de trafic (Semaine 3)."""

    id = models.AutoField(primary_key=True)
    website = models.ForeignKey(Website, on_delete=models.CASCADE, related_name="alerts")
    date = models.DateField(auto_now_add=True)
    variation_pct = models.FloatField()
    message = models.CharField(max_length=255)

    class Meta:
        db_table = "traffic_alert"
        ordering = ["-date"]

    def __str__(self):
        return f"{self.website.name} - {self.variation_pct:+.1f}% - {self.date}"
