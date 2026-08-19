from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework import status

from .models import Website, Visitor, PageVisit
from .analysis import detect_traffic_anomaly


class WebsiteModelTest(TestCase):
    def test_create_website_generates_tracking_key(self):
        site = Website.objects.create(name="Client Demo", domain="demo-client.com")
        self.assertIsNotNone(site.tracking_key)
        self.assertEqual(str(site), "Client Demo (demo-client.com)")


class TrackVisitAPITest(TestCase):
    """Vérifie le scénario du diagramme de séquence : POST /api/track/ persiste
    bien un Visitor + un PageVisit en base de données."""

    def setUp(self):
        self.client = APIClient()
        self.website = Website.objects.create(name="Client Demo", domain="demo-client.com")
        self.url = reverse("tracking:track-visit")

    def test_track_visit_creates_visitor_and_pagevisit(self):
        payload = {
            "tracking_key": str(self.website.tracking_key),
            "page": "/accueil",
            "browser": "Chrome",
            "device": "mobile",
            "country": "MA",
            "duration": 15,
        }
        response = self.client.post(self.url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Visitor.objects.count(), 1)
        self.assertEqual(PageVisit.objects.count(), 1)

        visitor = Visitor.objects.first()
        self.assertEqual(visitor.website, self.website)
        self.assertEqual(visitor.device, "mobile")

        page_visit = PageVisit.objects.first()
        self.assertEqual(page_visit.page, "/accueil")
        self.assertEqual(page_visit.duration, 15)

    def test_track_visit_rejects_unknown_tracking_key(self):
        payload = {"tracking_key": "11111111-1111-1111-1111-111111111111", "page": "/accueil"}
        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class TrafficAnomalyDetectionTest(TestCase):
    """Semaine 3 — vérifie la règle de détection d'anomalie (Pandas)."""

    def setUp(self):
        self.website = Website.objects.create(name="Client Demo", domain="anomaly-test.com")

    def _create_visitors(self, day, count):
        for _ in range(count):
            v = Visitor.objects.create(website=self.website, ip="1.2.3.4", browser="Chrome", device="mobile")
            v.visit_time = timezone.now().replace(hour=10, minute=0, second=0, microsecond=0) - timedelta(
                days=(timezone.localdate() - day).days
            )
            v.save(update_fields=["visit_time"])

    def test_detects_traffic_spike(self):
        today = timezone.localdate()
        # 7 jours "normaux" à 10 visiteurs/jour
        for i in range(1, 8):
            self._create_visitors(today - timedelta(days=i), 10)
        # pic aujourd'hui : 40 visiteurs (+300%)
        self._create_visitors(today, 40)

        result = detect_traffic_anomaly(self.website, reference_date=today)
        self.assertEqual(result.level, "hausse")
        self.assertGreater(result.variation_pct, 30)

    def test_detects_traffic_drop(self):
        today = timezone.localdate()
        for i in range(1, 8):
            self._create_visitors(today - timedelta(days=i), 10)
        self._create_visitors(today, 2)  # -80%

        result = detect_traffic_anomaly(self.website, reference_date=today)
        self.assertEqual(result.level, "baisse")
        self.assertLess(result.variation_pct, -30)

    def test_stable_traffic_not_flagged(self):
        today = timezone.localdate()
        for i in range(1, 8):
            self._create_visitors(today - timedelta(days=i), 10)
        self._create_visitors(today, 11)  # +10%, sous le seuil

        result = detect_traffic_anomaly(self.website, reference_date=today)
        self.assertEqual(result.level, "stable")

    def test_insufficient_data_returns_indisponible(self):
        result = detect_traffic_anomaly(self.website)
        self.assertEqual(result.level, "indisponible")
