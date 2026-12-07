from rest_framework import status, viewsets
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView
from django.http import FileResponse

from apps.core.storage.utils import get_documents_from_request
from apps.core.utils.helper import convert_level1_payload_to_json

from .models import AssetTagTemplate
from .serializers import AssetTagTemplateSerializer, StickerPrintSerializer
from .services.sticker_service import StickerService

class AssetTagTemplateViewSet(viewsets.ModelViewSet):
    """
    CRUD API for Asset Tag Templates.
    """

    queryset = AssetTagTemplate.objects.all().prefetch_related(
        "elements", "elements__image_document"
    ).order_by(
        "-is_default",
        "name",
    )

    serializer_class = AssetTagTemplateSerializer
    parser_classes = (MultiPartParser, FormParser, JSONParser)

    def _build_payload(self, request):
        """
        Normalize the request body to a plain dict (parsing JSON-string
        sub-fields like "elements" when sent as multipart/form-data), then
        attach any freshly uploaded image (FileUploadMiddleware ->
        DocumentService, field name "image") to the image element.
        """
        data = convert_level1_payload_to_json(
            request.data.dict() if hasattr(request.data, "dict") else dict(request.data)
        )

        uploaded = get_documents_from_request(request, "image")
        if uploaded:
            for element in data.get("elements") or []:
                if element.get("element_type") == "image":
                    element["image_document"] = str(uploaded[0].id)
                    break

        return data

    def create(self, request, *args, **kwargs):
        data = self._build_payload(request)
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()

        data = self._build_payload(request)
        serializer = self.get_serializer(instance, data=data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        return Response(serializer.data)

    def destroy(self, request, *args, **kwargs):
        template = self.get_object()

        if template.is_default:
            return Response(
                {
                    "detail": "Default template cannot be deleted."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        return super().destroy(request, *args, **kwargs)


class StickerPrintAPIView(APIView):

    permission_classes = []

    def post(self, request):

        serializer = StickerPrintSerializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        pdf = StickerService.generate_pdf(
            asset_ids=serializer.validated_data["asset_ids"],
            template_id=serializer.validated_data["template_id"],
            copies=serializer.validated_data["copies"],
            print_type=serializer.validated_data.get("print_type"),
        )

        return FileResponse(
            pdf,
            as_attachment=False,
            filename="asset_stickers.pdf",
            content_type="application/pdf",
        )