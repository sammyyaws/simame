import pytest
from django.core.management import call_command


@pytest.mark.django_db
def test_every_endpoint_is_documented(tmp_path):
    """Fails when a new endpoint is missing from the API reference."""
    call_command("spectacular", file=str(tmp_path / "schema.yml"), fail_on_warn=True, validate=True)
