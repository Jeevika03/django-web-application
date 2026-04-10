from decimal import Decimal
from django.db import models
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.db.models import Q


class Invoice(models.Model):
    invoice_no = models.CharField(max_length=30, unique=True)
    date = models.DateField(default=timezone.now)

    customer_name = models.CharField(max_length=150, blank=True)
    customer_phone = models.CharField(max_length=20, blank=True)
    gst_number = models.CharField(max_length=30, blank=True)

    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    gst_total = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    grand_total = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))

    def __str__(self):
        return self.invoice_no

    class Meta:
        ordering = ["-date", "-id"]


class InvoiceItem(models.Model):
    invoice = models.ForeignKey(
        Invoice,
        related_name="items",
        on_delete=models.CASCADE
    )

    # Exactly one of these must be set
    medicine = models.ForeignKey(
        "pharmacy.Medicine",
        on_delete=models.PROTECT,
        null=True, blank=True,
        related_name="invoice_items"
    )
    product = models.ForeignKey(
        "pharmacy.Product",
        on_delete=models.PROTECT,
        null=True, blank=True,
        related_name="invoice_items"
    )

    qty = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    gst_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0.00"))

    taxable = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    gst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    
    line_total = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    

    def clean(self):
        # Must select exactly one
        if (self.medicine and self.product) or (not self.medicine and not self.product):
            raise ValidationError("Select either medicine OR product (exactly one).")

        if self.qty is None or self.qty <= 0:
            raise ValidationError({"qty": "Quantity must be greater than 0."})

        if self.unit_price is None or self.unit_price < 0:
            raise ValidationError({"unit_price": "Unit price cannot be negative."})

        if self.gst_percent is None or self.gst_percent < 0:
            raise ValidationError({"gst_percent": "GST% cannot be negative."})

def save(self, *args, **kwargs):
    # Auto-fill unit_price + gst_percent from selected item (if not set)
    if self.medicine:
        if self.unit_price in (None, Decimal("0.00")):
            self.unit_price = Decimal(str(self.medicine.price))
        if self.gst_percent in (None, Decimal("0.00")):
            self.gst_percent = Decimal(str(getattr(self.medicine, "gst_percent", 0)))
    elif self.product:
        if self.unit_price in (None, Decimal("0.00")):
            self.unit_price = Decimal(str(self.product.price))
        if self.gst_percent in (None, Decimal("0.00")):
            self.gst_percent = Decimal(str(getattr(self.product, "gst_percent", 0)))

    # Auto compute amounts
    q = Decimal(self.qty or 0)
    price = Decimal(self.unit_price or 0)
    gstp = Decimal(self.gst_percent or 0)

    self.taxable = (price * q).quantize(Decimal("0.01"))
    self.gst_amount = (self.taxable * gstp / Decimal("100")).quantize(Decimal("0.01"))
    self.line_total = (self.taxable + self.gst_amount).quantize(Decimal("0.01"))

    super().save(*args, **kwargs)


    def __str__(self):
        item_name = self.medicine.name if self.medicine else (self.product.name if self.product else "Item")
        return f"{self.invoice.invoice_no} - {item_name} x {self.qty}"

    class Meta:
        ordering = ["id"]
        constraints = [
            # DB-level rule: exactly one of medicine/product must be filled
            models.CheckConstraint(
                check=(
                    (Q(medicine__isnull=False) & Q(product__isnull=True)) |
                    (Q(medicine__isnull=True) & Q(product__isnull=False))
                ),
                name="invoiceitem_exactly_one_of_medicine_or_product",
            )
        ]


        
