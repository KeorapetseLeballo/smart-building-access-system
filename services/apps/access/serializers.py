from rest_framework import serializers

from apps.access.models import Invitation, InvitationType


class CodeLookupSerializer(serializers.Serializer):
    code = serializers.RegexField(regex=r"^\d{4,10}$")


class CodeEntrySerializer(serializers.Serializer):
    code = serializers.RegexField(regex=r"^\d{4,10}$")
    photo = serializers.ImageField(required=False, allow_null=True)


class CodeExitSerializer(serializers.Serializer):
    code = serializers.RegexField(regex=r"^\d{4,10}$")


class ExitSerializer(serializers.Serializer):
    notes = serializers.CharField(required=False, allow_null=True, allow_blank=True)


class ManualEntrySerializer(serializers.Serializer):
    reason = serializers.CharField(min_length=10, max_length=2000)


class InvitationSerializer(serializers.ModelSerializer):
    visitor = serializers.SerializerMethodField()
    building = serializers.SerializerMethodField()

    class Meta:
        model = Invitation
        fields = [
            "id",
            "invitation_type",
            "status",
            "valid_from",
            "expires_at",
            "description",
            "created_at",
            "visitor",
            "building",
        ]

    def get_visitor(self, obj: Invitation):
        return {"full_name": obj.visitor.full_name, "phone": obj.visitor.phone}

    def get_building(self, obj: Invitation):
        return {"id": obj.building.id, "name": obj.building.name, "address": obj.building.address}


class CreateVisitorInvitationSerializer(serializers.Serializer):
    building_id = serializers.CharField()
    visitor_full_name = serializers.CharField(max_length=120)
    visitor_phone = serializers.CharField(max_length=40)
    visit_start_date = serializers.RegexField(regex=r"^\d{4}-\d{2}-\d{2}$")
    visit_end_date = serializers.RegexField(regex=r"^\d{4}-\d{2}-\d{2}$")
    description = serializers.CharField(required=False, allow_null=True, allow_blank=True)


class CreateDeliveryPassSerializer(serializers.Serializer):
    building_id = serializers.CharField()
    invitation_type = serializers.ChoiceField(
        choices=[InvitationType.DELIVERY, InvitationType.UBER]
    )
    driver_name = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    driver_phone = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    description = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    validity_minutes = serializers.IntegerField(required=False, min_value=5, max_value=180)
