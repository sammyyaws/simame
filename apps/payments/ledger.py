from django.db.models import Sum

from .models import Account, LedgerEntry, LedgerTransaction


def post(key, lines, *, currency, order=None):
    """
    Write one balanced transaction. `lines` are (account, amount, payee) with a partner, a rider
    or None as payee. Writing the same key again changes nothing.
    """
    lines = [line for line in lines if line[1]]
    if sum(amount for _, amount, _ in lines):
        raise ValueError(f"Ledger transaction {key} does not balance")
    record, created = LedgerTransaction.objects.get_or_create(key=key, defaults={"order": order})
    if not created or not lines:
        return
    LedgerEntry.objects.bulk_create(
        LedgerEntry(
            transaction=record,
            account=account,
            amount=amount,
            currency=currency,
            **({payee._meta.model_name: payee} if payee else {}),
        )
        for account, amount, payee in lines
    )


def earnings(payee):
    """All ledger entries that make up what a laundry or rider is owed."""
    account = {"partner": Account.LAUNDRY_EARNINGS, "rider": Account.RIDER_EARNINGS}
    name = payee._meta.model_name
    return LedgerEntry.objects.filter(account=account[name], **{name: payee})


def owed(entries):
    """Credits are negative in the ledger; this turns them into amounts owed, by currency."""
    rows = entries.order_by().values("currency").annotate(total=Sum("amount"))
    return {row["currency"]: -row["total"] for row in rows}
