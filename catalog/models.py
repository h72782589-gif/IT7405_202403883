"""
Data model for the Library Management System.

Data-modelling decisions (see report, Task 2):

* ``BorrowerSnapshot`` - EMBEDDED document inside ``Loan`` (one-to-one).
                         The borrower's name and e-mail at the moment of issue
                         are always read together with the loan, so they live
                         in the same document (the "extended reference" pattern).
* ``Book``             - top-level document. ``keywords`` is an ARRAY of strings.
* ``Member``           - top-level document with a unique e-mail address.
* ``Loan``             - top-level document that REFERENCES ``Book`` and
                         ``Member`` (one book -> many loans over time, one
                         member -> many loans). Loans are not embedded in the
                         book or member because the history is unbounded.

Copy availability is *derived* from the number of issued loans instead of being
stored as a second counter, so it can never drift out of step with the loans.
"""
from collections import Counter
from datetime import timedelta

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django_mongodb_backend.fields import ArrayField, EmbeddedModelField
from django_mongodb_backend.models import EmbeddedModel

LOAN_PERIOD_DAYS = 14


class BorrowerSnapshot(EmbeddedModel):
    """Borrower details stored *inside* a loan document."""

    full_name = models.CharField(max_length=120)
    email = models.EmailField()

    def __str__(self):
        return f"{self.full_name} <{self.email}>"


class Book(models.Model):
    class Category(models.TextChoices):
        COMPUTING = "computing", "Computing"
        TECHNOLOGY = "technology", "Technology"
        SCIENCE = "science", "Science"
        BUSINESS = "business", "Business"
        LITERATURE = "literature", "Literature"
        HISTORY = "history", "History"
        OTHER = "other", "Other"

    title = models.CharField(max_length=160)
    author = models.CharField(max_length=120)
    isbn = models.CharField(
        "ISBN", max_length=20, unique=True,
        help_text="Digits only or with hyphens, e.g. 9780000000001",
    )
    category = models.CharField(max_length=20, choices=Category.choices)
    publication_year = models.PositiveSmallIntegerField(
        null=True, blank=True,
        validators=[MinValueValidator(1000), MaxValueValidator(2100)],
    )
    total_copies = models.PositiveIntegerField(
        default=1, validators=[MinValueValidator(1), MaxValueValidator(1000)]
    )
    keywords = ArrayField(
        models.CharField(max_length=30),
        blank=True,
        default=list,
        help_text="Comma-separated keywords, e.g. python, programming, beginners",
    )
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["title"]
        indexes = [
            # Supports: browse the catalogue by category, alphabetically.
            models.Index(fields=["category", "title"], name="book_category_title_idx"),
        ]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("book_detail", args=[str(self.pk)])

    # ---- availability helpers ------------------------------------------------
    @property
    def copies_on_loan(self):
        """Copies currently issued. Uses a pre-computed value in list views."""
        cached = getattr(self, "_on_loan", None)
        if cached is not None:
            return cached
        return self.loans.filter(status=Loan.Status.ISSUED).count()

    @property
    def available_copies(self):
        return max(self.total_copies - self.copies_on_loan, 0)

    @property
    def is_available(self):
        return self.available_copies > 0

    @property
    def percent_on_loan(self):
        return min(round(self.copies_on_loan * 100 / self.total_copies), 100)


def attach_loan_counts(books):
    """Annotate ``books`` with ``_on_loan`` using ONE query for the whole list."""
    counts = Counter(
        Loan.objects.filter(status=Loan.Status.ISSUED).values_list("book_id", flat=True)
    )
    for book in books:
        book._on_loan = counts.get(book.pk, 0)
    return books


class Member(models.Model):
    full_name = models.CharField(max_length=120)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=30, blank=True)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["full_name"]

    def __str__(self):
        return f"{self.full_name} <{self.email}>"

    def get_absolute_url(self):
        return reverse("member_detail", args=[str(self.pk)])

    @property
    def active_loan_count(self):
        return self.loans.filter(status=Loan.Status.ISSUED).count()


def default_due_date():
    return timezone.now() + timedelta(days=LOAN_PERIOD_DAYS)


class Loan(models.Model):
    class Status(models.TextChoices):
        ISSUED = "issued", "Issued"
        RETURNED = "returned", "Returned"

    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="loans")
    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name="loans")
    borrower = EmbeddedModelField(BorrowerSnapshot, null=True, blank=True)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.ISSUED
    )
    issued_at = models.DateTimeField(default=timezone.now)
    due_at = models.DateTimeField(default=default_due_date)
    returned_at = models.DateTimeField(null=True, blank=True)
    issued_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="issued_loans",
    )

    class Meta:
        ordering = ["-issued_at"]
        indexes = [
            # Supports: count / list the issued loans of one book.
            models.Index(fields=["book", "status"], name="loan_book_status_idx"),
            # Supports: active loans of one member, newest first.
            models.Index(fields=["member", "status"], name="loan_member_status_idx"),
            # Supports: overdue report (status = issued AND due_at < now).
            models.Index(fields=["status", "due_at"], name="loan_status_due_idx"),
        ]

    def __str__(self):
        return f"{self.book_id} -> {self.member_id} ({self.status})"

    @property
    def is_active(self):
        return self.status == self.Status.ISSUED

    @property
    def is_overdue(self):
        return self.is_active and self.due_at < timezone.now()
