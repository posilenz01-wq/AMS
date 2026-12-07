from rest_framework import serializers

from apps.documents.serializers import DocumentSerializer

from .models import AssetTagTemplate, TagTemplateElement

class TagTemplateElementSerializer(serializers.ModelSerializer):
    # Not read-only: a client-supplied id lets updates match this row to an
    # existing element instead of recreating it (see AssetTagTemplateSerializer).
    id = serializers.UUIDField(required=False)
    # The file itself is uploaded via FileUploadMiddleware -> DocumentService
    # (see AssetTagTemplateViewSet); this just links the resulting Document.
    image_document_detail = DocumentSerializer(source="image_document", read_only=True)

    class Meta:
        model = TagTemplateElement
        fields = [
            "id", "element_type", "x", "y", "width", "height",
            "z_index", "config", "image_document", "image_document_detail",
        ]
        extra_kwargs = {
            "image_document": {"required": False, "allow_null": True},
        }


class AssetTagTemplateSerializer(serializers.ModelSerializer):
    elements = TagTemplateElementSerializer(many=True, required=False)
    # template_type was a field on the old scalar-field model; now that
    # elements are a related table, derive the same "Barcode / QR Code /
    # Barcode + QR" label from whichever element types are actually present.
    template_type_display = serializers.SerializerMethodField()

    class Meta:
        model = AssetTagTemplate
        fields = "__all__"

    def get_template_type_display(self, obj):
        element_types = {el.element_type for el in obj.elements.all()}
        has_barcode = "barcode" in element_types
        has_qr = "qrcode" in element_types
        if has_barcode and has_qr:
            return "Barcode + QR"
        if has_qr:
            return "QR Code"
        if has_barcode:
            return "Barcode"
        return "—"

    def validate(self, attrs):
        if attrs.get("is_default"):
            qs = AssetTagTemplate.objects.filter(is_default=True)

            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)

            if qs.exists():
                raise serializers.ValidationError(
                    {
                        "is_default": (
                            "Another default template already exists."
                        )
                    }
                )

        return attrs

    def create(self, validated_data):
        elements_data = validated_data.pop("elements", [])
        template = AssetTagTemplate.objects.create(**validated_data)

        for element_data in elements_data:
            element_data.pop("id", None)

        TagTemplateElement.objects.bulk_create(
            TagTemplateElement(template=template, **element_data)
            for element_data in elements_data
        )
        return template

    def update(self, instance, validated_data):
        elements_data = validated_data.pop("elements", None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if elements_data is not None:
            existing = {el.id: el for el in instance.elements.all()}
            seen_ids = set()
            to_create = []
            to_update = []

            for element_data in elements_data:
                element_id = element_data.pop("id", None)
                existing_element = existing.get(element_id)

                if existing_element:
                    for attr, value in element_data.items():
                        setattr(existing_element, attr, value)
                    to_update.append(existing_element)
                    seen_ids.add(element_id)
                else:
                    to_create.append(TagTemplateElement(template=instance, **element_data))

            if to_create:
                created = TagTemplateElement.objects.bulk_create(to_create)
                seen_ids.update(el.id for el in created)

            if to_update:
                TagTemplateElement.objects.bulk_update(
                    to_update,
                    fields=[
                        "element_type", "x", "y", "width", "height",
                        "z_index", "config", "image_document",
                    ],
                )

            stale_ids = [eid for eid in existing if eid not in seen_ids]
            if stale_ids:
                TagTemplateElement.objects.filter(id__in=stale_ids).delete()

        return instance


class StickerSerializer(serializers.Serializer):

    asset_ids = serializers.ListField(
        child=serializers.UUIDField()
    )

    sticker_type = serializers.ChoiceField(
        choices=[
            "barcode",
            "qrcode",
        ]
    )

    copies = serializers.IntegerField(
        min_value=1,
        default=1
    )


class StickerPrintSerializer(serializers.Serializer):

    asset_ids = serializers.ListField(
        child=serializers.UUIDField()
    )

    template_id = serializers.UUIDField()

    copies = serializers.IntegerField(default=1)

    print_type = serializers.ChoiceField(
        choices=["barcode", "qrcode"],
        required=False,
        allow_null=True,
        default=None,
    )
