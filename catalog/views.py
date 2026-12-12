"""
Views for the Library Management System (the "V" in Model-View-Template).

Three business functionalities (Task 1):
  1. Manage catalogue   - librarians create / edit / delete books; visitors browse
  2. Manage members     - librarians register and update library members
  3. Manage circulation - librarians issue books and record returns
"""
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.contrib.auth.decorators import user_passes_test
from django.db import connection
from django.db.models import Q
from django.http import Http404, JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import BookForm, LoanIssueForm, MemberForm
from .models import BorrowerSnapshot, Book, Loan, Member, attach_loan_counts


# ---------------------------------------------------------------- helpers ---
def get_or_404(model, pk):
    """Fetch by ObjectId string; malformed ids become a 404 instead of a 500."""
    try:
        return model.objects.get(pk=pk)
    except (ValidationError, ValueError, TypeError, model.DoesNotExist):
        raise Http404(f"{model.__name__} not found")


def is_librarian(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser)


librarian_required = user_passes_test(is_librarian, login_url="login")


# ------------------------------------------- browse catalogue (public) ------
def home(request):
    books = Book.objects.all().order_by("title")
    q = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip()
    if q:
        books = books.filter(
            Q(title__icontains=q) | Q(author__icontains=q) | Q(isbn__icontains=q)
        )
    if category in Book.Category.values:
        books = books.filter(category=category)

    page = Paginator(books, 8).get_page(request.GET.get("page"))
    attach_loan_counts(page.object_list)  # one extra query for the whole page
    return render(
        request,
        "catalog/book_list.html",
        {"page": page, "q": q, "category": category, "categories": Book.Category.choices},
    )


def book_detail(request, pk):
    book = get_or_404(Book, pk)
    active_loans = []
    if is_librarian(request.user):
        active_loans = book.loans.filter(status=Loan.Status.ISSUED).order_by("due_at")
    return render(
        request,
        "catalog/book_detail.html",
        {"book": book, "active_loans": active_loans, "is_librarian": is_librarian(request.user)},
    )


# ------------------------------------------------------------ dashboard -----
@librarian_required
def dashboard(request):
    now = timezone.now()
    context = {
        "book_count": Book.objects.count(),
        "member_count": Member.objects.count(),
        "active_loans": Loan.objects.filter(status=Loan.Status.ISSUED).count(),
        "overdue_count": Loan.objects.filter(
            status=Loan.Status.ISSUED, due_at__lt=now
        ).count(),
        "recent_loans": Loan.objects.select_related("book").order_by("-issued_at")[:5],
    }
    return render(request, "catalog/dashboard.html", context)


# ----------------------------- functionality 1: manage the catalogue --------
@librarian_required
def book_create(request):
    form = BookForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        book = form.save()
        messages.success(request, f"Book “{book.title}” was added.")
        return redirect("book_detail", pk=str(book.pk))
    return render(request, "catalog/book_form.html", {"form": form, "mode": "Add"})


@librarian_required
def book_update(request, pk):
    book = get_or_404(Book, pk)
    form = BookForm(request.POST or None, instance=book)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Book updated.")
        return redirect("book_detail", pk=str(book.pk))
    return render(request, "catalog/book_form.html", {"form": form, "mode": "Edit", "book": book})


@librarian_required
@require_POST
def book_delete(request, pk):
    book = get_or_404(Book, pk)
    if book.loans.filter(status=Loan.Status.ISSUED).exists():
        messages.error(request, "This book cannot be deleted while copies are on loan.")
        return redirect("book_detail", pk=str(book.pk))
    title = book.title
    book.delete()  # its returned-loan history is removed too (on_delete=CASCADE)
    messages.success(request, f"Book “{title}” and its loan history were deleted.")
    return redirect("home")


# ------------------------------ functionality 2: manage members -------------
@librarian_required
def member_list(request):
    q = request.GET.get("q", "").strip()
    members = Member.objects.all().order_by("full_name")
    if q:
        members = members.filter(Q(full_name__icontains=q) | Q(email__icontains=q))
    page = Paginator(members, 10).get_page(request.GET.get("page"))
    return render(request, "catalog/member_list.html", {"page": page, "q": q})


@librarian_required
def member_create(request):
    form = MemberForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        member = form.save()
        messages.success(request, f"Member “{member.full_name}” was registered.")
        return redirect("member_detail", pk=str(member.pk))
    return render(request, "catalog/member_form.html", {"form": form, "mode": "Register"})


@librarian_required
def member_update(request, pk):
    member = get_or_404(Member, pk)
    form = MemberForm(request.POST or None, instance=member)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Member updated.")
        return redirect("member_detail", pk=str(member.pk))
    return render(
        request, "catalog/member_form.html", {"form": form, "mode": "Edit", "member": member}
    )


@librarian_required
def member_detail(request, pk):
    member = get_or_404(Member, pk)
    loans = member.loans.select_related("book").order_by("-issued_at")
    return render(request, "catalog/member_detail.html", {"member": member, "loans": loans})


# ----------------------- functionality 3: manage circulation ----------------
@librarian_required
def loan_list(request):
    status = request.GET.get("status", "")
    loans = Loan.objects.select_related("book", "member").order_by("-issued_at")
    if status == "overdue":
        loans = loans.filter(status=Loan.Status.ISSUED, due_at__lt=timezone.now())
    elif status in Loan.Status.values:
        loans = loans.filter(status=status)
    page = Paginator(loans, 10).get_page(request.GET.get("page"))
    return render(
        request,
        "catalog/loan_list.html",
        {"page": page, "status": status, "statuses": Loan.Status.choices},
    )


@librarian_required
def loan_issue(request):
    form = LoanIssueForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        book, member = form.cleaned_data["book"], form.cleaned_data["member"]
        loan = Loan.objects.create(
            book=book,
            member=member,
            borrower=BorrowerSnapshot(full_name=member.full_name, email=member.email),
            issued_by=request.user,
        )
        messages.success(
            request,
            f"“{book.title}” issued to {member.full_name}. Due on "
            f"{timezone.localtime(loan.due_at):%d %b %Y}.",
        )
        return redirect("loan_list")
    return render(request, "catalog/loan_issue.html", {"form": form})


@librarian_required
@require_POST
def loan_return(request, pk):
    loan = get_or_404(Loan, pk)
    if not loan.is_active:
        messages.error(request, "This loan has already been returned.")
    else:
        loan.status = Loan.Status.RETURNED
        loan.returned_at = timezone.now()
        loan.save(update_fields=["status", "returned_at"])
        messages.success(request, "Book returned. The copy is available again.")
    return redirect("loan_list")


# ------------------------------------------------------------- health -------
def health(request):
    """Ping MongoDB and report the result as JSON (HTTP 503 on failure)."""
    try:
        connection.database.command("ping")
        return JsonResponse({"status": "ok", "database": connection.settings_dict["NAME"]})
    except Exception as exc:  # noqa: BLE001 - report any connectivity problem
        return JsonResponse({"status": "error", "detail": str(exc)}, status=503)
