"""
Populate the database with demo users, books, members and loans.

    python manage.py seed_demo          # add demo data (safe to re-run)
    python manage.py seed_demo --reset  # wipe books/members/loans first
"""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from catalog.models import Book, BorrowerSnapshot, Loan, Member

User = get_user_model()

BOOKS = [
    ("Python Programming", "John Smith", "9780000000001", "technology", 2023, 5, ["python", "programming"], "Introduction to Python programming."),
    ("Database Systems", "Mary Jones", "9780000000002", "computing", 2022, 3, ["database", "design"], "Database design and implementation."),
    ("Web Development with Django", "Alex Brown", "9780000000003", "technology", 2024, 4, ["django", "web", "python"], "Building web applications with Django."),
    ("Introduction to Database Systems", "Thomas Connolly", "9781234567890", "computing", 2020, 2, ["database", "sql", "nosql"], "Core concepts of relational and non-relational databases."),
    ("Learning MongoDB", "Sara Khalid", "9780000000005", "computing", 2024, 3, ["mongodb", "nosql"], "Document modelling, indexing and aggregation."),
    ("Data Structures in Practice", "Omar Nasser", "9780000000006", "computing", 2021, 4, ["algorithms", "data structures"], "Arrays, trees, graphs and hashing."),
    ("A Short History of Bahrain", "Layla Hasan", "9780000000007", "history", 2019, 2, ["bahrain", "history"], "From Dilmun to the modern kingdom."),
    ("The Lean Startup Basics", "Eric Rowe", "9780000000008", "business", 2018, 3, ["startup", "management"], "Building and testing business ideas quickly."),
    ("Physics for Everyone", "Noor Ahmed", "9780000000009", "science", 2017, 3, ["physics", "science"], "A friendly introduction to physics."),
    ("Desert Lights", "Fatima Yusuf", "9780000000010", "literature", 2016, 2, ["novel", "fiction"], "A novel set in the Arabian Gulf."),
]
MEMBERS = [
    ("Demo Student One", "student1@example.com", "+97336000001"),
    ("Demo Student Two", "student2@example.com", "+97336000002"),
    ("Ali Ali", "ali.ali@example.com", "+97336000003"),
]


class Command(BaseCommand):
    help = "Create demo users, books, members and loans."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Delete books, members and loans first.")

    def handle(self, *args, **options):
        if options["reset"]:
            Loan.objects.all().delete()
            Book.objects.all().delete()
            Member.objects.all().delete()
            self.stdout.write("Existing books, members and loans deleted.")

        librarian, created = User.objects.get_or_create(
            username="librarian",
            defaults={"email": "librarian@example.com", "first_name": "Lina", "last_name": "Librarian", "is_staff": True},
        )
        if created:
            librarian.set_password("Librarian@123")
            librarian.save()

        new_books = {}
        for title, author, isbn, cat, year, copies, keywords, desc in BOOKS:
            book, made = Book.objects.get_or_create(
                isbn=isbn,
                defaults=dict(title=title, author=author, category=cat, publication_year=year,
                              total_copies=copies, keywords=keywords, description=desc),
            )
            if made:
                new_books[isbn] = book

        members = {}
        for name, email, phone in MEMBERS:
            member, _ = Member.objects.get_or_create(
                email=email, defaults={"full_name": name, "phone": phone}
            )
            members[email] = member

        # Sample loans (only when the demo books were just created).
        now = timezone.now()
        samples = [
            ("9780000000002", "student1@example.com", Loan.Status.RETURNED, 6),
            ("9780000000001", "student1@example.com", Loan.Status.RETURNED, 4),
            ("9781234567890", "ali.ali@example.com", Loan.Status.ISSUED, 2),
        ]
        made_loans = 0
        for isbn, email, status, days_ago in samples:
            book = new_books.get(isbn)
            if not book:
                continue
            member = members[email]
            issued = now - timedelta(days=days_ago)
            Loan.objects.create(
                book=book, member=member,
                borrower=BorrowerSnapshot(full_name=member.full_name, email=member.email),
                status=status, issued_at=issued, due_at=issued + timedelta(days=14),
                returned_at=issued + timedelta(days=3) if status == Loan.Status.RETURNED else None,
                issued_by=librarian,
            )
            made_loans += 1

        self.stdout.write(self.style.SUCCESS(
            f"Seeded {len(new_books)} books, {len(members)} members, {made_loans} loans. "
            "Librarian login: librarian / Librarian@123"
        ))
