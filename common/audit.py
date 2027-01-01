from django.db import transaction

from .models import AuditLog


def record_audit(*, actor, action, target, before=None, after=None):
    """Store only the values that changed."""
    before, after = before or {}, after or {}
    keys = [key for key in {**before, **after} if before.get(key) != after.get(key)]
    return AuditLog.objects.create(
        actor=actor,
        action=action,
        target_type=target._meta.label_lower,
        target_id=str(target.pk),
        before={key: before[key] for key in keys if key in before},
        after={key: after[key] for key in keys if key in after},
    )


class AuditedModelMixin:
    """Add to a ModelViewSet so every create and update is logged with the change."""

    def _snapshot(self, instance):
        return dict(
            self.get_serializer_class()(instance, context=self.get_serializer_context()).data
        )

    def _audit(self, verb, instance, before=None):
        record_audit(
            actor=self.request.user,
            action=f"{instance._meta.model_name}.{verb}",
            target=instance,
            before=before,
            after=self._snapshot(instance),
        )

    @transaction.atomic
    def perform_create(self, serializer):
        self._audit("created", serializer.save())

    @transaction.atomic
    def perform_update(self, serializer):
        before = self._snapshot(serializer.instance)
        self._audit("updated", serializer.save(), before)
