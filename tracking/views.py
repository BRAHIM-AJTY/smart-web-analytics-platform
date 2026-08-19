import json
from datetime import timedelta

from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Avg, Count
from django.db.models.functions import TruncDate
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.generic import TemplateView
from rest_framework import status, generics, permissions
from rest_framework.parsers import BaseParser, JSONParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Website, Visitor, PageVisit, TrafficAlert
from .serializers import TrackVisitSerializer, WebsiteSerializer
from .analysis import detect_traffic_anomaly, anomaly_result_to_dict


class PlainTextJSONParser(BaseParser):
    """
    navigator.sendBeacon() ne peut envoyer que des types de contenu "simples"
    (text/plain, form-data...) sans déclencher de requête OPTIONS de
    pré-vérification (CORS preflight). Comme cette pré-vérification a lieu au
    moment où l'utilisateur quitte la page, le navigateur n'a pas toujours le
    temps de la terminer avant de fermer la page, et la vraie requête POST
    n'est alors jamais envoyée.

    On envoie donc le JSON avec Content-Type: text/plain côté client
    (tracker.js), et ce parseur le décode côté serveur comme si c'était du
    JSON classique.
    """

    media_type = "text/plain"

    def parse(self, stream, media_type=None, parser_context=None):
        raw = stream.read()
        if not raw:
            return {}
        try:
            return json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return {}


def get_client_ip(request):
    """Récupère l'IP réelle du visiteur (gère le cas d'un proxy/reverse-proxy)."""
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "0.0.0.0")


class TrackVisitView(APIView):
    """
    POST /api/track/

    Endpoint public appelé par le script JS embarqué sur le site du client
    à chaque visite de page (voir diagramme de séquence, étapes 2 à 6).

    Crée un Visitor et un PageVisit associés au Website identifié par
    `tracking_key`.
    """

    # Endpoint public : appelé par un script tiers (tracker.js), jamais par
    # un utilisateur connecté. On désactive explicitement l'authentification
    # par session pour éviter le contrôle CSRF (qui renvoie 403 si, par
    # exemple, l'administrateur est aussi connecté à /admin/ dans le même
    # navigateur : le cookie de session serait alors envoyé avec la requête
    # et déclencherait cette vérification, inutile ici).
    authentication_classes = []
    parser_classes = [JSONParser, PlainTextJSONParser]

    def post(self, request):
        serializer = TrackVisitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        website = Website.objects.get(tracking_key=data["tracking_key"])

        visitor = Visitor.objects.create(
            website=website,
            ip=get_client_ip(request),
            browser=data["browser"],
            device=data["device"],
            country=data["country"],
        )
        page_visit = PageVisit.objects.create(
            visitor=visitor,
            page=data["page"],
            duration=data["duration"],
        )

        return Response(
            {
                "status": "ok",
                "visitor_id": visitor.id,
                "page_visit_id": page_visit.id,
                "received_at": timezone.now(),
            },
            status=status.HTTP_201_CREATED,
        )


class WebsiteListCreateView(generics.ListCreateAPIView):
    """
    GET  /api/websites/  -> liste des sites suivis
    POST /api/websites/  -> enregistrement d'un nouveau site (génère tracking_key)
    """

    queryset = Website.objects.all()
    serializer_class = WebsiteSerializer


# ---------------------------------------------------------------------------
# Semaine 2 — API de statistiques agrégées, consommées par le dashboard.
# Réservées à un administrateur connecté (contrairement à /api/track/ qui
# doit rester public).
# ---------------------------------------------------------------------------

def _get_website_and_period(request):
    """Site sélectionné (ou premier disponible) + fenêtre de temps en jours."""
    website_id = request.query_params.get("website")
    if website_id:
        website = get_object_or_404(Website, pk=website_id)
    else:
        website = Website.objects.order_by("id").first()

    days = int(request.query_params.get("days", 30))
    since = timezone.now() - timedelta(days=days)
    return website, since


class StatsSummaryView(APIView):
    """
    GET /api/stats/summary/?website=<id>&days=30

    KPIs principaux affichés en haut du dashboard.
    """

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        website, since = _get_website_and_period(request)
        if website is None:
            return Response({"detail": "Aucun site suivi pour le moment."}, status=200)

        visitors = Visitor.objects.filter(website=website, visit_time__gte=since)
        page_visits = PageVisit.objects.filter(visitor__in=visitors)

        total_visitors = visitors.count()
        total_page_views = page_visits.count()
        avg_duration = page_visits.aggregate(avg=Avg("duration"))["avg"] or 0

        device_counts = visitors.values("device").annotate(count=Count("id"))
        device_map = {row["device"]: row["count"] for row in device_counts}
        mobile_pct = round(100 * device_map.get("mobile", 0) / total_visitors, 1) if total_visitors else 0
        desktop_pct = round(100 * device_map.get("desktop", 0) / total_visitors, 1) if total_visitors else 0

        return Response({
            "website": {"id": website.id, "name": website.name, "domain": website.domain},
            "total_visitors": total_visitors,
            "total_page_views": total_page_views,
            "avg_duration_seconds": round(avg_duration, 1),
            "mobile_pct": mobile_pct,
            "desktop_pct": desktop_pct,
        })


class VisitsPerDayView(APIView):
    """GET /api/stats/visits-per-day/?website=<id>&days=30"""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        website, since = _get_website_and_period(request)
        if website is None:
            return Response({"labels": [], "values": []})

        rows = (
            Visitor.objects.filter(website=website, visit_time__gte=since)
            .annotate(day=TruncDate("visit_time"))
            .values("day")
            .annotate(count=Count("id"))
            .order_by("day")
        )
        return Response({
            "labels": [row["day"].strftime("%d/%m") for row in rows],
            "values": [row["count"] for row in rows],
        })


class DeviceBreakdownView(APIView):
    """GET /api/stats/devices/?website=<id>&days=30"""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        website, since = _get_website_and_period(request)
        if website is None:
            return Response({"labels": [], "values": []})

        rows = (
            Visitor.objects.filter(website=website, visit_time__gte=since)
            .values("device")
            .annotate(count=Count("id"))
            .order_by("-count")
        )
        return Response({
            "labels": [row["device"] for row in rows],
            "values": [row["count"] for row in rows],
        })


class BrowserBreakdownView(APIView):
    """GET /api/stats/browsers/?website=<id>&days=30"""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        website, since = _get_website_and_period(request)
        if website is None:
            return Response({"labels": [], "values": []})

        rows = (
            Visitor.objects.filter(website=website, visit_time__gte=since)
            .exclude(browser="")
            .values("browser")
            .annotate(count=Count("id"))
            .order_by("-count")
        )
        return Response({
            "labels": [row["browser"] for row in rows],
            "values": [row["count"] for row in rows],
        })


class TopPagesView(APIView):
    """GET /api/stats/top-pages/?website=<id>&days=30"""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        website, since = _get_website_and_period(request)
        if website is None:
            return Response({"labels": [], "values": []})

        rows = (
            PageVisit.objects.filter(visitor__website=website, visitor__visit_time__gte=since)
            .values("page")
            .annotate(count=Count("id"))
            .order_by("-count")[:5]
        )
        return Response({
            "labels": [row["page"] for row in rows],
            "values": [row["count"] for row in rows],
        })


# ---------------------------------------------------------------------------
# Vue "page" (HTML) du dashboard — protégée par connexion (LoginRequiredMixin)
# ---------------------------------------------------------------------------

class AnomalyStatusView(APIView):
    """
    GET /api/stats/anomaly/?website=<id>

    Semaine 3 — détection Pandas en direct (comparaison du trafic du jour à
    la moyenne mobile des 7 jours précédents). Ne dépend pas des
    TrafficAlert déjà enregistrées : le calcul est refait à chaque appel
    pour rester à jour.
    """

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        website, _ = _get_website_and_period(request)
        if website is None:
            return Response({"level": "indisponible", "message": "Aucun site suivi pour le moment."})

        result = detect_traffic_anomaly(website)
        return Response(anomaly_result_to_dict(result))


class DashboardView(LoginRequiredMixin, TemplateView):
    """
    GET /dashboard/

    Page HTML du dashboard (Bootstrap + Chart.js). Les données elles-mêmes
    sont chargées côté client via les endpoints /api/stats/... ci-dessus.
    """

    template_name = "dashboard.html"
    login_url = "login"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["websites"] = Website.objects.order_by("name")
        return context


class DatabaseOverviewView(LoginRequiredMixin, TemplateView):
    """
    GET /database/

    Page de consultation de la base de données, dans le style de l'interface
    d'administration Django (voir Semaine 1), mais intégrée directement au
    site (même connexion, même charte graphique que le dashboard). Permet de
    montrer concrètement à un tiers le contenu de la base — sites suivis,
    visiteurs, pages vues, alertes — sans passer par /admin/.
    """

    template_name = "database.html"
    login_url = "login"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["websites"] = Website.objects.order_by("name")
        context["visitors"] = (
            Visitor.objects.select_related("website")
            .order_by("-visit_time")[:50]
        )
        context["page_visits"] = (
            PageVisit.objects.select_related("visitor", "visitor__website")
            .order_by("-id")[:50]
        )
        context["traffic_alerts"] = TrafficAlert.objects.select_related("website").order_by("-date")[:50]
        context["counts"] = {
            "websites": Website.objects.count(),
            "visitors": Visitor.objects.count(),
            "page_visits": PageVisit.objects.count(),
            "traffic_alerts": TrafficAlert.objects.count(),
        }
        return context
