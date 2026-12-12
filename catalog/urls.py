from django.urls import path

from . import views

urlpatterns = [
    # public catalogue
    path("", views.home, name="home"),
    path("books/<str:pk>/", views.book_detail, name="book_detail"),
    # librarian area
    path("dashboard/", views.dashboard, name="dashboard"),
    path("manage/books/new/", views.book_create, name="book_create"),
    path("manage/books/<str:pk>/edit/", views.book_update, name="book_update"),
    path("manage/books/<str:pk>/delete/", views.book_delete, name="book_delete"),
    path("manage/members/", views.member_list, name="member_list"),
    path("manage/members/new/", views.member_create, name="member_create"),
    path("manage/members/<str:pk>/", views.member_detail, name="member_detail"),
    path("manage/members/<str:pk>/edit/", views.member_update, name="member_update"),
    path("manage/loans/", views.loan_list, name="loan_list"),
    path("manage/loans/issue/", views.loan_issue, name="loan_issue"),
    path("manage/loans/<str:pk>/return/", views.loan_return, name="loan_return"),
    # diagnostics
    path("health/", views.health, name="health"),
]
