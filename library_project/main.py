"""main.py - Menu-driven Library Management System with Usage Insights.

Run:  python main.py
(First time only, create sample data with:  python data_generator.py)
"""
from datetime import date

from analysis import run_analysis
from library import Library
from models import (Book, BookNotAvailableError, FacultyMember, MemberLimitError,
                    StudentMember)
from storage import (load_books, load_members, read_transactions, save_books,
                     save_members, save_transactions)
from utils import frequency_count, get_int, get_text, top_n

MENU = """
========== LIBRARY MANAGEMENT SYSTEM ==========
 1. View all books
 2. Search book by title
 3. Add a new book
 4. Add a new member
 5. Issue a book
 6. Return a book
 7. Show overdue books
 8. Show most-borrowed genres
 9. Run usage analysis (Pandas + charts)
 0. Save and exit
===============================================
"""


def save_all(lib):
    save_books(lib.books)
    save_members(lib.members)
    save_transactions(lib.transactions)


def ask_date(prompt):
    """Ask for a date as YYYY-MM-DD; pressing Enter means today."""
    while True:
        text = input(prompt).strip()
        if text == "":
            return date.today()
        try:
            return date.fromisoformat(text)
        except ValueError:
            print("  Please use the format YYYY-MM-DD (e.g. 2026-12-01).")


def view_books(lib):
    print("\nSort by: 1) Title  2) Author  3) Genre")
    choice = get_int("Choice: ", 1, 3)
    key = {1: "title", 2: "author", 3: "genre"}[choice]
    print(f"\n{'ID':<6} {'Title':<38} {'Author':<22} {'Genre':<14} Copies")
    for book in lib.sorted_books(key):
        print(book)


def search_book(lib):
    query = get_text("Enter part of the title: ")
    results = lib.search_title(query)
    if not results:
        print("  No books matched.")
        return
    print(f"  Found {len(results)} book(s):")
    for book in results:
        print("  ", book)


def add_book(lib):
    book_id = get_text("New book ID (e.g. B100): ").upper()
    title = get_text("Title: ")
    author = get_text("Author: ")
    genre = get_text("Genre: ").title()
    copies = get_int("Number of copies: ", 1, 50)
    try:
        lib.add_book(Book(book_id, title, author, genre, copies))
        print("  Book added.")
    except ValueError as err:
        print("  Error:", err)


def add_member(lib):
    member_id = get_text("New member ID (e.g. M100): ").upper()
    name = get_text("Name: ")
    dept = get_text("Department: ")
    kind = get_int("Type  1) Student  2) Faculty: ", 1, 2)
    member = StudentMember(member_id, name, dept) if kind == 1 else FacultyMember(member_id, name, dept)
    try:
        lib.add_member(member)
        print(f"  {member.member_type()} added. Limit {member.borrow_limit} books, "
              f"{member.loan_days} days.")
    except ValueError as err:
        print("  Error:", err)


def issue_book(lib):
    member_id = get_text("Member ID: ").upper()
    book_id = get_text("Book ID: ").upper()
    try:
        record = lib.issue_book(member_id, book_id)
        print(f"  Issued! Due date: {record['due_date']}")
    except BookNotAvailableError as err:
        print("  ", err)
    except MemberLimitError as err:
        print("  ", err)
    except ValueError as err:
        print("  Error:", err)


def return_book(lib):
    member_id = get_text("Member ID: ").upper()
    book_id = get_text("Book ID: ").upper()
    return_date = ask_date("Return date (YYYY-MM-DD, Enter = today): ")
    try:
        record, days_late, fine = lib.return_book(member_id, book_id, return_date)
        if days_late > 0:
            print(f"  Returned {days_late} day(s) late. Fine: Rs.{fine}")
        else:
            print("  Returned on time. No fine.")
    except ValueError as err:
        print("  Error:", err)


def show_overdue(lib):
    overdue = lib.overdue_loans()
    if not overdue:
        print("  No overdue books today.")
        return
    print(f"\n  {len(overdue)} overdue book(s):")
    for r in overdue:
        days = (date.today() - date.fromisoformat(r["due_date"])).days
        name = lib.members[r["member_id"]].name
        title = lib.books[r["book_id"]].title
        print(f"  {name:<22} {title:<34} due {r['due_date']}  ({days} days late)")


def show_top_genres(lib):
    genres = [row["genre"] for row in lib.transactions]       # list comprehension alternative below
    counts = frequency_count(genres)
    print("\n  Top genres (by loans):")
    for genre, n in top_n(counts, 5):                         # each item is a (genre, count) tuple
        print(f"   {genre:<14} {n}")
    print("  All genres in the library:", ", ".join(sorted({b.genre for b in lib.books.values()})))


def run_analysis_menu(lib):
    save_all(lib)                       # analysis reads the saved CSV file
    titles = {b.book_id: b.title for b in lib.books.values()}
    print()
    print(run_analysis(titles, show=True))
    print("\n  Charts saved in the 'charts' folder. Insights saved in insights.txt")


def main():
    lib = Library()
    try:
        lib.load(load_books(), load_members(), read_transactions())
    except FileNotFoundError:
        print("Data files not found. Run 'python data_generator.py' first.")
        return
    print(f"Loaded {len(lib.books)} books, {len(lib.members)} members, "
          f"{len(lib.transactions)} loan records.")

    actions = {1: view_books, 2: search_book, 3: add_book, 4: add_member, 5: issue_book,
               6: return_book, 7: show_overdue, 8: show_top_genres, 9: run_analysis_menu}

    while True:
        print(MENU)
        choice = get_int("Enter your choice (0-9): ", 0, 9)
        if choice == 0:
            save_all(lib)
            print("Data saved. Goodbye!")
            break
        actions[choice](lib)
        input("\nPress Enter to continue...")


if __name__ == "__main__":
    main()
