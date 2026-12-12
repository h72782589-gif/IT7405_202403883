from django import forms

from .models import Book, Member, attach_loan_counts


class BootstrapFormMixin:
    """Adds Bootstrap 5 classes to every widget in the form."""

    def _apply_bootstrap(self):
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                css = "form-check-input"
            elif isinstance(widget, forms.Select):
                css = "form-select"
            else:
                css = "form-control"
            widget.attrs["class"] = f"{widget.attrs.get('class', '')} {css}".strip()


class BookForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Book
        fields = [
            "title", "author", "isbn", "category", "publication_year",
            "total_copies", "keywords", "description",
        ]
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()

    def clean_isbn(self):
        return self.cleaned_data["isbn"].replace(" ", "")

    def clean_total_copies(self):
        total = self.cleaned_data["total_copies"]
        # Never allow shrinking the stock below the copies already on loan.
        if self.instance.pk and total < self.instance.copies_on_loan:
            raise forms.ValidationError(
                f"{self.instance.copies_on_loan} copies are currently on loan; "
                "the total cannot be lower than that."
            )
        return total


class MemberForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Member
        fields = ["full_name", "email", "phone"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        duplicates = Member.objects.filter(email=email)
        if self.instance.pk:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise forms.ValidationError("A member with this email already exists.")
        return email


class LoanIssueForm(BootstrapFormMixin, forms.Form):
    """Chooses an available book and a member; the view builds the Loan."""

    book = forms.ChoiceField()
    member = forms.ChoiceField()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        books = attach_loan_counts(list(Book.objects.all()))
        self.books = {str(b.pk): b for b in books if b.is_available}
        self.members = {str(m.pk): m for m in Member.objects.all()}
        self.fields["book"].choices = [("", "Select an available book")] + [
            (pk, f"{b.title} ({b.available_copies} available)") for pk, b in self.books.items()
        ]
        self.fields["member"].choices = [("", "Select a member")] + [
            (pk, f"{m.full_name} ({m.email})") for pk, m in self.members.items()
        ]
        self._apply_bootstrap()

    def clean_book(self):
        value = self.cleaned_data["book"]
        if value not in self.books:
            raise forms.ValidationError("This book is unavailable or does not exist.")
        return self.books[value]

    def clean_member(self):
        value = self.cleaned_data["member"]
        if value not in self.members:
            raise forms.ValidationError("This member does not exist.")
        return self.members[value]
