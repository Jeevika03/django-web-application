from decimal import Decimal, ROUND_HALF_UP
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.http import HttpResponse

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from .forms import InvoiceForm, InvoiceItemFormSet  # keeping as you wrote
from .models import Invoice, InvoiceItem            # ✅ REQUIRED (was missing)


def m(x):
    return Decimal(x).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def inv_no():
    d = timezone.now().strftime("%Y%m%d")
    last = Invoice.objects.filter(invoice_no__startswith=f"INV-{d}-").order_by("-id").first()
    seq = int(last.invoice_no.split("-")[-1]) + 1 if last else 1
    return f"INV-{d}-{seq:04d}"


def recalc(inv):
    sub = gst = total = Decimal("0.00")
    for it in inv.items.all():
        sub += it.taxable
        gst += it.gst_amount
        total += it.line_total
    inv.subtotal, inv.gst_total, inv.grand_total = m(sub), m(gst), m(total)
    inv.save()


@transaction.atomic
def invoice_create(request):
    form = InvoiceForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        med = form.cleaned_data["medicine"]
        qty = form.cleaned_data["qty"]

        if med.quantity < qty:
            form.add_error("qty", f"Insufficient stock. Available: {med.quantity}")
        else:
            inv = Invoice.objects.create(
                invoice_no=inv_no(),
                date=timezone.now().date(),
                customer_name=form.cleaned_data.get("customer_name") or "",
                customer_phone=form.cleaned_data.get("customer_phone") or "",
                gst_number=form.cleaned_data.get("gst_number") or "",
            )

            taxable = m(med.price * Decimal(qty))
            gst_amt = m(taxable * (med.gst_percent / Decimal("100")))
            total = m(taxable + gst_amt)

            InvoiceItem.objects.create(
                invoice=inv, medicine=med, qty=qty,
                unit_price=med.price, gst_percent=med.gst_percent,
                taxable=taxable, gst_amount=gst_amt, line_total=total
            )

            med.quantity -= qty
            med.save()

            recalc(inv)
            return redirect("invoice_detail", inv.id)

    return render(request, "billing/invoice_create.html", {"form": form})


def invoice_detail(request, pk):
    invoice = Invoice.objects.get(pk=pk)
    items = invoice.items.all()   # VERY IMPORTANT

    return render(request, "billing/invoice_detail.html", {
        "invoice": invoice,
        "items": items,
    })



def invoice_pdf(request, invoice_id):
    inv = get_object_or_404(Invoice, id=invoice_id)

    res = HttpResponse(content_type="application/pdf")
    res["Content-Disposition"] = f'attachment; filename="{inv.invoice_no}.pdf"'

    c = canvas.Canvas(res, pagesize=A4)
    w, h = A4
    y = h - 50

    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, y, "TAX INVOICE")
    y -= 22
    c.setFont("Helvetica", 10)
    c.drawString(50, y, f"Invoice: {inv.invoice_no}")
    c.drawString(320, y, f"Date: {inv.date}")
    y -= 16
    c.drawString(50, y, f"Customer: {inv.customer_name or '-'}")
    c.drawString(320, y, f"Phone: {inv.customer_phone or '-'}")
    y -= 16
    c.drawString(50, y, f"GSTIN: {inv.gst_number or '-'}")

    y -= 28
    c.setFont("Helvetica-Bold", 10)
    c.drawString(50, y, "Medicine")
    c.drawRightString(290, y, "Qty")
    c.drawRightString(370, y, "Taxable")
    c.drawRightString(460, y, "GST")
    c.drawRightString(570, y, "Total")
    y -= 10
    c.line(50, y, 570, y)
    y -= 16
    c.setFont("Helvetica", 10)

    for it in inv.items.select_related("medicine").all():
        if y < 120:
            c.showPage()
            y = h - 50
        name = it.medicine.name if it.medicine else (it.product.name if it.product else "Item")
        c.drawString(50, y, name[:28])
        c.drawRightString(290, y, str(it.qty))
        c.drawRightString(370, y, f"{it.taxable:.2f}")
        c.drawRightString(460, y, f"{it.gst_amount:.2f}")
        c.drawRightString(570, y, f"{it.line_total:.2f}")
        y -= 16

    c.showPage()
    c.save()
    return res


def invoice_list(request):
    invoices = Invoice.objects.order_by("-date")
    return render(request, "billing/invoice_list.html", {"invoices": invoices})
def invoice_delete(request, pk):
    invoice = get_object_or_404(Invoice, pk=pk)

    if request.method == "POST":
        invoice.delete()

    return redirect("invoice_list")  # change to your inv
def invoices_by_customer(request, name):
    invoices = Invoice.objects.filter(customer_name__iexact=name).order_by("-date", "-id")
    return render(request, "billing/invoice_list.html", {"invoices": invoices, "customer": name})