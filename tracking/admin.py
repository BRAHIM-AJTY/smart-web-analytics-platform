from django.contrib import admin
from .models import Website, Visitor, PageVisit, TrafficAlert


@admin.register(Website)
class WebsiteAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "domain", "tracking_key", "created_at")
    search_fields = ("name", "domain")


@admin.register(Visitor)
class VisitorAdmin(admin.ModelAdmin):
    list_display = ("id", "website", "ip", "browser", "device", "country", "visit_time")
    list_filter = ("device", "website")
    search_fields = ("ip",)


@admin.register(PageVisit)
class PageVisitAdmin(admin.ModelAdmin):
    list_display = ("id", "visitor", "page", "duration")
    search_fields = ("page",)


@admin.register(TrafficAlert)
class TrafficAlertAdmin(admin.ModelAdmin):
    list_display = ("id", "website", "date", "variation_pct", "message")
    list_filter = ("website",)
