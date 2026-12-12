from django.contrib import admin
from django.utils import timezone

from .models import Book, Loan, Member


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ("title", "author", "isbn", "category", "total_copies", "publication_year")
    list_filter = ("category",)
    search_fields = ("title", "author", "isbn")
    ordering = ("title",)


@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = ("full_name", "email", "phone", "joined_at")
    search_fields = ("full_name", "email")


@admin.register(Loan)
class LoanAdmin(admin.ModelAdmin):
    list_display = ("book", "borrower_name", "status", "issued_at", "due_at", "returned_at")
    list_filter = ("status",)
    # The embedded borrower snapshot is written by the issue view, so it is
    # hidden from the admin edit form.
    exclude = ("borrower",)
    actions = ["mark_returned"]

    @admin.display(description="Borrower")
    def borrower_name(self, obj):
        return obj.borrower.full_name if obj.borrower else "-"

    @admin.action(description="Mark selected loans as returned")
    def mark_returned(self, request, queryset):
        updated = queryset.filter(status=Loan.Status.ISSUED).update(
            status=Loan.Status.RETURNED, returned_at=timezone.now()
        )
        self.message_user(request, f"{updated} loan(s) marked as returned.")
