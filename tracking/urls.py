from django.urls import path
from .views import (
    TrackVisitView,
    WebsiteListCreateView,
    StatsSummaryView,
    VisitsPerDayView,
    DeviceBreakdownView,
    BrowserBreakdownView,
    TopPagesView,
    AnomalyStatusView,
)

app_name = "tracking"

urlpatterns = [
    path("track/", TrackVisitView.as_view(), name="track-visit"),
    path("websites/", WebsiteListCreateView.as_view(), name="website-list-create"),
    path("stats/summary/", StatsSummaryView.as_view(), name="stats-summary"),
    path("stats/visits-per-day/", VisitsPerDayView.as_view(), name="stats-visits-per-day"),
    path("stats/devices/", DeviceBreakdownView.as_view(), name="stats-devices"),
    path("stats/browsers/", BrowserBreakdownView.as_view(), name="stats-browsers"),
    path("stats/top-pages/", TopPagesView.as_view(), name="stats-top-pages"),
    path("stats/anomaly/", AnomalyStatusView.as_view(), name="stats-anomaly"),
]
