"""
Capture the web-page screenshots needed for the report (Figures 20-23, 24-34, 36-37).

Prerequisites (run once):
    pip install playwright
    playwright install chromium
    python manage.py migrate && python manage.py seed_demo
    python manage.py runserver            # keep this running in another terminal

Run:
    python tools/capture_screenshots.py
Optional environment variables (needed only for the two admin-site figures):
    ADMIN_USER=<superuser name>  ADMIN_PASS=<superuser password>
    BASE_URL=http://127.0.0.1:8000   (default)

Images are saved in ./screenshots/ with the report's figure number in the file name.
NOTE: step "Fig 34" issues one real loan ("Web Development with Django") so the
availability changes from 4 to 3 copies; delete that loan afterwards if you wish.
"""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE_URL", "http://127.0.0.1:8000").rstrip("/")
OUT = Path("screenshots"); OUT.mkdir(exist_ok=True)
LIB_USER, LIB_PASS = "librarian", "Librarian@123"


def shot(page, name, full=True):
    page.wait_for_load_state("networkidle")
    page.screenshot(path=str(OUT / name), full_page=full)
    print("saved", OUT / name)


def login(page, user, password, path="/accounts/login/"):
    page.goto(BASE + path)
    page.fill("input[name=username]", user)
    page.fill("input[name=password]", password)
    page.click("button[type=submit], input[type=submit]")
    page.wait_for_load_state("networkidle")


def open_book(page, title):
    page.goto(BASE + "/")
    page.fill("input[name=q]", title)
    page.press("input[name=q]", "Enter")
    page.wait_for_load_state("networkidle")
    page.get_by_role("link", name=title).first.click()
    page.wait_for_load_state("networkidle")


with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=2)
    page = ctx.new_page()

    # ---- visitor (not logged in) ----
    page.goto(BASE + "/");                        shot(page, "Fig24_catalogue_desktop.png")
    page.goto(BASE + "/?q=database");             shot(page, "Fig26_catalogue_search.png")
    page.goto(BASE + "/?q=zzzznomatch");          shot(page, "Fig37_empty_state.png")
    page.goto(BASE + "/accounts/login/");         shot(page, "Fig36_login.png")
    open_book(page, "Database Systems");          shot(page, "Fig27_book_detail.png")

    mobile = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                 is_mobile=True, has_touch=True)
    mp = mobile.new_page(); mp.goto(BASE + "/"); shot(mp, "Fig25_catalogue_mobile.png")
    mobile.close()

    # ---- librarian ----
    login(page, LIB_USER, LIB_PASS)
    page.goto(BASE + "/dashboard/");              shot(page, "Fig32_dashboard.png")

    open_book(page, "Database Systems")
    page.get_by_role("button", name="Delete book").click()
    page.wait_for_timeout(600);                   shot(page, "Fig28_delete_modal.png", full=False)

    page.goto(BASE + "/manage/books/new/")        # duplicate ISBN -> validation error
    page.fill("#id_title", "Duplicate Test"); page.fill("#id_author", "Test Author")
    page.fill("#id_isbn", "9780000000001"); page.select_option("#id_category", "computing")
    page.fill("#id_total_copies", "1")
    page.click("form[novalidate] button[type=submit]");            shot(page, "Fig22_book_form_errors.png")

    page.goto(BASE + "/manage/members/");         shot(page, "Fig29_member_list.png")
    page.goto(BASE + "/manage/members/new/")      # duplicate e-mail -> error
    page.fill("#id_full_name", "Duplicate Member"); page.fill("#id_email", "student1@example.com")
    page.click("form[novalidate] button[type=submit]");            shot(page, "Fig30_member_duplicate_email.png")
    page.goto(BASE + "/manage/members/")
    page.get_by_role("link", name="Ali Ali").first.click()
    page.wait_for_load_state("networkidle");      shot(page, "Fig31_member_detail.png")

    page.goto(BASE + "/manage/loans/");           shot(page, "Fig33_loans.png")
    page.goto(BASE + "/manage/loans/issue/");     shot(page, "Fig23_issue_form.png")

    # availability before / after issuing (Fig 34)
    open_book(page, "Web Development with Django"); shot(page, "Fig34a_availability_before.png", full=False)
    page.goto(BASE + "/manage/loans/issue/")
    book_val = page.locator("#id_book option", has_text="Web Development with Django").first.get_attribute("value")
    member_val = page.locator("#id_member option", has_text="Demo Student Two").first.get_attribute("value")
    page.select_option("#id_book", book_val); page.select_option("#id_member", member_val)
    page.click("form[novalidate] button[type=submit]"); page.wait_for_load_state("networkidle")
    open_book(page, "Web Development with Django"); shot(page, "Fig34b_availability_after.png", full=False)

    # ---- administrator (optional) ----
    admin_user, admin_pass = os.environ.get("ADMIN_USER"), os.environ.get("ADMIN_PASS")
    if admin_user and admin_pass:
        actx = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=2)
        ap = actx.new_page(); login(ap, admin_user, admin_pass, "/admin/login/")
        ap.goto(BASE + "/admin/catalog/book/");   shot(ap, "Fig20_admin_books.png")
        ap.goto(BASE + "/admin/catalog/loan/");   shot(ap, "Fig21_admin_loans.png")
        actx.close()
    else:
        print("ADMIN_USER / ADMIN_PASS not set - skipped Figures 20 and 21")
    browser.close()
