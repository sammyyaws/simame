from django.db import transaction

from .models import BranchPrice, PriceHistory


@transaction.atomic
def set_branch_prices(branch, prices, changed_by):
    """
    Make `prices` the branch's whole price list: add, change and remove as needed.
    Every difference is written to the price history.
    """
    # Lock the branch so two saves at once cannot interleave.
    type(branch).objects.select_for_update().get(pk=branch.pk)
    currency = branch.currency
    current = {(p.service_id, p.garment_type_id): p for p in branch.prices.all()}
    wanted = {(p["service"].pk, p["garment_type"].pk): p["amount"] for p in prices}

    history, changed = [], []
    for key in current.keys() | wanted.keys():
        price, new_amount = current.get(key), wanted.get(key)
        old_amount = price.amount if price else None
        if old_amount == new_amount:
            continue
        item = {
            "branch": branch,
            "service_id": key[0],
            "garment_type_id": key[1],
            "currency": currency,
        }
        history.append(
            PriceHistory(
                **item, old_amount=old_amount, new_amount=new_amount, changed_by=changed_by
            )
        )
        if new_amount is None:
            price.delete()
        else:
            changed.append(BranchPrice(**item, amount=new_amount))

    BranchPrice.objects.bulk_create(
        changed,
        update_conflicts=True,
        unique_fields=["branch", "service", "garment_type"],
        update_fields=["amount", "currency", "updated_at"],
    )
    PriceHistory.objects.bulk_create(history)
