from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .forms import BookForm, MemberForm
from .models import Book, BorrowerSnapshot, Loan, Member

User = get_user_model()


class LibraryTests(TestCase):
    def setUp(self):
        self.librarian = User.objects.create_user("lib", "l@example.com", "pw12345!", is_staff=True)
        self.visitor = User.objects.create_user("vis", "v@example.com", "pw12345!")
        self.book = Book.objects.create(
            title="Test Book", author="A. Writer", isbn="9780000000099",
            category="computing", total_copies=2, keywords=["a"],
        )
        self.member = Member.objects.create(full_name="Mona", email="mona@example.com")

    def _issue(self, status=Loan.Status.ISSUED, due_in_days=14):
        return Loan.objects.create(
            book=self.book, member=self.member,
            borrower=BorrowerSnapshot(full_name="Mona", email="mona@example.com"),
            status=status, due_at=timezone.now() + timedelta(days=due_in_days),
        )

    # ---- model logic --------------------------------------------------------
    def test_available_copies_count_only_issued_loans(self):
        self._issue()
        self._issue(status=Loan.Status.RETURNED)
        self.assertEqual(self.book.copies_on_loan, 1)
        self.assertEqual(self.book.available_copies, 1)

    def test_embedded_borrower_is_saved_inside_loan(self):
        loan = self._issue()
        loan.refresh_from_db()
        self.assertEqual(loan.borrower.email, "mona@example.com")

    def test_overdue_detection(self):
        self.assertTrue(self._issue(due_in_days=-2).is_overdue)
        self.assertFalse(self._issue(due_in_days=5).is_overdue)

    # ---- forms --------------------------------------------------------------
    def test_book_form_rejects_total_below_copies_on_loan(self):
        self._issue()
        self._issue()
        form = BookForm(
            data={"title": "Test Book", "author": "A. Writer", "isbn": "9780000000099",
                  "category": "computing", "total_copies": 1, "keywords": "a"},
            instance=self.book,
        )
        self.assertFalse(form.is_valid())
        self.assertIn("total_copies", form.errors)

    def test_member_form_rejects_duplicate_email(self):
        form = MemberForm(data={"full_name": "Other", "email": "MONA@example.com", "phone": ""})
        self.assertFalse(form.is_valid())

    # ---- views --------------------------------------------------------------
    def test_home_lists_books_for_visitors(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, "Test Book")

    def test_malformed_id_returns_404(self):
        response = self.client.get(reverse("book_detail", args=["not-an-object-id"]))
        self.assertEqual(response.status_code, 404)

    def test_visitor_cannot_open_dashboard(self):
        self.client.login(username="vis", password="pw12345!")
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 302)

    def test_anonymous_user_is_redirected_from_loans(self):
        self.assertEqual(self.client.get(reverse("loan_list")).status_code, 302)

    def test_librarian_can_issue_a_book(self):
        self.client.login(username="lib", password="pw12345!")
        self.client.post(
            reverse("loan_issue"), {"book": str(self.book.pk), "member": str(self.member.pk)}
        )
        self.assertEqual(Loan.objects.count(), 1)
        self.assertEqual(self.book.available_copies, 1)

    def test_cannot_issue_when_no_copy_is_left(self):
        self._issue()
        self._issue()
        self.client.login(username="lib", password="pw12345!")
        self.client.post(
            reverse("loan_issue"), {"book": str(self.book.pk), "member": str(self.member.pk)}
        )
        self.assertEqual(Loan.objects.count(), 2)

    def test_return_restores_availability(self):
        loan = self._issue()
        self.client.login(username="lib", password="pw12345!")
        self.client.post(reverse("loan_return", args=[str(loan.pk)]))
        loan.refresh_from_db()
        self.assertEqual(loan.status, Loan.Status.RETURNED)
        self.assertEqual(self.book.available_copies, 2)

    def test_book_with_active_loan_cannot_be_deleted(self):
        self._issue()
        self.client.login(username="lib", password="pw12345!")
        self.client.post(reverse("book_delete", args=[str(self.book.pk)]))
        self.assertTrue(Book.objects.filter(pk=self.book.pk).exists())
