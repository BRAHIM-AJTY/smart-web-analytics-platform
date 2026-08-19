from rest_framework import serializers
from .models import Website, Visitor, PageVisit


class TrackVisitSerializer(serializers.Serializer):
    """
    Sérialiseur du payload envoyé par le script de tracking JS (voir Figure 3,
    étape 2 du diagramme de séquence) :

        {
            "tracking_key": "<uuid du Website>",
            "page": "/accueil",
            "browser": "Chrome",
            "device": "mobile",
            "country": "MA",
            "duration": 12
        }
    """

    tracking_key = serializers.UUIDField()
    page = serializers.CharField(max_length=200)
    browser = serializers.CharField(max_length=50, required=False, allow_blank=True, default="")
    device = serializers.ChoiceField(choices=Visitor.DEVICE_CHOICES, required=False, default="other")
    country = serializers.CharField(max_length=60, required=False, allow_blank=True, default="")
    duration = serializers.IntegerField(required=False, min_value=0, default=0)

    def validate_tracking_key(self, value):
        if not Website.objects.filter(tracking_key=value).exists():
            raise serializers.ValidationError("Aucun site web ne correspond à cette clé de tracking.")
        return value


class PageVisitSerializer(serializers.ModelSerializer):
    class Meta:
        model = PageVisit
        fields = ["id", "page", "duration"]


class VisitorSerializer(serializers.ModelSerializer):
    page_visits = PageVisitSerializer(many=True, read_only=True)

    class Meta:
        model = Visitor
        fields = ["id", "ip", "browser", "device", "country", "visit_time", "page_visits"]


class WebsiteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Website
        fields = ["id", "name", "domain", "tracking_key", "created_at"]
        read_only_fields = ["tracking_key", "created_at"]
