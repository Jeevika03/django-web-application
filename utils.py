# billing/utils.py
from decimal import Decimal, ROUND_HALF_UP
from django.utils import timezone

from .models import Invoice, InvoiceItem


def m(x):
    return Decimal(x).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def inv_no():
    d = timezone.now().strftime("%Y%m%d")
    last = Invoice.objects.filter(invoice_no__startswith=f"INV-{d}-").order_by("-id").first()
    seq = int(last.invoice_no.split("-")[-1]) + 1 if last else 1
    return f"INV-{d}-{seq:04d}"


def create_invoice_from_sale(sale):
    """
    Converts Sale -> GST Invoice (same items).
    """
    inv = Invoice.objects.create(
        invoice_no=inv_no(),
        date=timezone.now().date(),
        customer_name=sale.customer_name or "",
        customer_phone=sale.customer_phone or "",
        gst_number="",  # you can fill if you collect it in Sale
        subtotal=Decimal("0.00"),
        gst_total=Decimal("0.00"),
        grand_total=Decimal("0.00"),
    )

    sub = gst_total = Decimal("0.00")

    for it in sale.items.select_related("medicine", "product").all():
        qty = it.qty
        unit_price = it.unit_price

        # GST%: for Medicine use medicine.gst_percent, for Product assume 0 (or add gst field later)
        gst_percent = Decimal("0.00")
        if it.medicine and hasattr(it.medicine, "gst_percent"):
            gst_percent = it.medicine.gst_percent or Decimal("0.00")

        taxable = m(Decimal(unit_price) * Decimal(qty))
        gst_amt = m(taxable * (Decimal(gst_percent) / Decimal("100")))
        line_total = m(taxable + gst_amt)

        InvoiceItem.objects.create(
            invoice=inv,
            medicine=it.medicine,
            product=it.product,
            qty=qty,
            unit_price=unit_price,
            gst_percent=gst_percent,
            taxable=taxable,
            gst_amount=gst_amt,
            line_total=line_total,
        )

        sub += taxable
        gst_total += gst_amt

    inv.subtotal = m(sub)
    inv.gst_total = m(gst_total)
    inv.grand_total = m(sub + gst_total)
    inv.save(update_fields=["subtotal", "gst_total", "grand_total"])

    return inv
