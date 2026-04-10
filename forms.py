from django import forms
from pharmacy.models import Medicine,Product
from pharmacy.models import Sale, SaleItem
from django.forms import inlineformset_factory
from django.contrib.contenttypes.models import ContentType
from decimal import Decimal
from .models import Invoice, InvoiceItem

class InvoiceForm(forms.Form):
    customer_name = forms.CharField(required=False, widget=forms.TextInput(attrs={"class": "form-control"}))
    customer_phone = forms.CharField(required=False, widget=forms.TextInput(attrs={"class": "form-control"}))
    gst_number = forms.CharField(required=False, widget=forms.TextInput(attrs={"class": "form-control"}))

    medicine = forms.ModelChoiceField(
        queryset=Medicine.objects.all(),
        widget=forms.Select(attrs={"class": "form-select"}),
        required=True
    )
    qty = forms.IntegerField(min_value=1, widget=forms.NumberInput(attrs={"class": "form-control"}))


# (You imported these in your views, so we keep them present)
InvoiceItemFormSet = inlineformset_factory(
    Invoice,
    InvoiceItem,
    fields=("medicine", "qty", "unit_price", "gst_percent"),
    extra=1,
    can_delete=True
)

class SaleForm(forms.ModelForm):
    class Meta:
        model = Sale
        fields = ["customer_name", "customer_phone"]
        widgets = {
            "customer_name": forms.TextInput(attrs={"class": "form-control"}),
            "customer_phone": forms.TextInput(attrs={"class": "form-control"}),
        }


class SaleItemForm(forms.ModelForm):
    # We will choose either medicine OR product via two dropdowns
    medicine = forms.ModelChoiceField(
        queryset=Medicine.objects.all(),
        required=False,
        widget=forms.Select(attrs={"class": "form-select item-medicine"})
    )
    product = forms.ModelChoiceField(
        queryset=Product.objects.all(),
        required=False,
        widget=forms.Select(attrs={"class": "form-select item-product"})
    )

    class Meta:
        model = SaleItem
        fields = ["qty", "unit_price"]
        widgets = {
            "qty": forms.NumberInput(attrs={"class": "form-control item-qty", "min": "1"}),
            "unit_price": forms.NumberInput(attrs={"class": "form-control item-price", "step": "0.01", "min": "0"}),
        }


SaleItemFormSet = inlineformset_factory(
    Sale,
    SaleItem,
    form=SaleItemForm,
    extra=1,
    can_delete=True,
)
