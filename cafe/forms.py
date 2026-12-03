from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.forms import inlineformset_factory

from .models import (Category, CustomerProfile, Employee, Ingredient, MenuItem, Order,
                     Recipe, Supplier, SupplierDocument)


class SignupForm(UserCreationForm):
    email = forms.EmailField()
    phone = forms.RegexField(r"^\+?\d{10,13}$", required=False, max_length=15,
                             error_messages={"invalid": "Enter a valid phone number (10-13 digits)."})

    class Meta:
        model = User
        fields = ["username", "email", "phone", "password1", "password2"]

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this e-mail already exists.")
        return email


class ProfileForm(forms.ModelForm):
    class Meta:
        model = CustomerProfile
        fields = ["phone", "city"]


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name", "description"]


class MenuItemForm(forms.ModelForm):
    class Meta:
        model = MenuItem
        fields = ["name", "category", "price", "description", "is_available"]
        widgets = {"description": forms.Textarea(attrs={"rows": 3}),
                   "price": forms.NumberInput(attrs={"step": "0.01", "min": "0.01"})}


RecipeFormSet = inlineformset_factory(
    MenuItem, Recipe, fields=["ingredient", "quantity_required"], extra=2, can_delete=True,
    widgets={"quantity_required": forms.NumberInput(attrs={"step": "0.001", "min": "0.001"})},
)


class SupplierForm(forms.ModelForm):
    class Meta:
        model = Supplier
        fields = ["name", "phone", "email", "city"]


class IngredientForm(forms.ModelForm):
    class Meta:
        model = Ingredient
        fields = ["name", "unit", "stock_quantity", "reorder_level", "supplier"]
        widgets = {"stock_quantity": forms.NumberInput(attrs={"step": "0.01", "min": "0"}),
                   "reorder_level": forms.NumberInput(attrs={"step": "0.01", "min": "0"})}


class EmployeeForm(forms.ModelForm):
    class Meta:
        model = Employee
        fields = ["name", "role", "salary", "email", "hire_date", "photo"]
        labels = {"photo": "Profile image"}
        widgets = {"hire_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
                   "salary": forms.NumberInput(attrs={"step": "0.01", "min": "0.01"}),
                   "photo": forms.ClearableFileInput(attrs={"accept": "image/*"})}

    MAX_BYTES = 2 * 1024 * 1024

    def clean_photo(self):
        f = self.cleaned_data.get("photo")
        if f and hasattr(f, "size") and f.size > self.MAX_BYTES:
            raise forms.ValidationError("Image size must not exceed 2 MB.")
        return f


class SupplierDocumentForm(forms.ModelForm):
    """Lab 6 upload validation: PDF / DOCX / TXT, max 2 MB."""
    ALLOWED = (".pdf", ".docx", ".txt")
    MAX_BYTES = 2 * 1024 * 1024

    class Meta:
        model = SupplierDocument
        fields = ["title", "uploaded_file"]

    def clean_uploaded_file(self):
        f = self.cleaned_data.get("uploaded_file")
        if f:
            name = f.name.lower()
            if not name.endswith(self.ALLOWED):
                raise forms.ValidationError("Only PDF, DOCX and TXT files are allowed.")
            if f.size > self.MAX_BYTES:
                raise forms.ValidationError("File size must not exceed 2 MB.")
        return f


class CheckoutForm(forms.Form):
    order_type = forms.ChoiceField(choices=Order.ORDER_TYPES, initial="Dine-in")
    notes = forms.CharField(max_length=200, required=False,
                            widget=forms.TextInput(attrs={"placeholder": "e.g. less sugar, extra hot"}))
