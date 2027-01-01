"""Small DRF helpers shared by every app."""


class InputMixin:
    """`self.read(SomeSerializer)` validates the request and returns clean values."""

    def read(self, serializer_class, **context):
        serializer = serializer_class(data=self.request.data, context=context)
        serializer.is_valid(raise_exception=True)
        return serializer.validated_data
