"""data_generator.py - Creates realistic sample data (60 books, 40 members, ~200 loans).

Run once:  python data_generator.py
A few rows are deliberately 'dirty' (duplicates, blanks) so that the Pandas
cleaning step in analysis.py has real work to do.
"""
import csv
import json
import os
import random
from datetime import date, timedelta

from models import Book, FacultyMember, StudentMember
from storage import (BOOKS_FILE, DATA_DIR, MEMBERS_FILE, TRANSACTIONS_FILE,
                     TRANSACTION_COLUMNS)

random.seed(101)

# genre -> (popularity weight, list of title ideas)
GENRES = {
    "Programming": (5, ["Python Crash Course", "Learning Python", "Clean Code", "Think Python",
                        "Automate the Boring Stuff", "Fluent Python", "Head First Java",
                        "C Programming Language"]),
    "Mathematics": (3, ["Discrete Mathematics", "Linear Algebra Basics", "Calculus Made Easy",
                        "Probability and Statistics", "Engineering Mathematics",
                        "Numerical Methods", "Graph Theory Intro"]),
    "Science": (3, ["A Brief History of Time", "Cosmos", "The Selfish Gene", "Physics for Engineers",
                    "Chemistry Fundamentals", "Surely You're Joking", "The Elegant Universe"]),
    "Fiction": (4, ["The Alchemist", "Wings of Fire", "The Guide", "Malgudi Days", "1984",
                    "To Kill a Mockingbird", "The Kite Runner", "Train to Pakistan"]),
    "History": (2, ["India After Gandhi", "The Discovery of India", "Sapiens", "Guns Germs and Steel",
                    "A Peoples History", "The Wonder That Was India"]),
    "Self-Help": (3, ["Atomic Habits", "Deep Work", "Ikigai", "The Power of Now",
                      "Rich Dad Poor Dad", "Think and Grow Rich", "Mindset"]),
    "Technology": (4, ["Artificial Intelligence Basics", "Data Science from Scratch",
                       "Computer Networks", "Operating System Concepts", "Database Systems",
                       "Machine Learning Yearning", "Web Development Guide", "Cloud Computing Intro"]),
    "Biography": (2, ["Wings of Fire Autobiography", "My Experiments with Truth", "Steve Jobs",
                      "The Story of My Life", "Becoming", "Long Walk to Freedom"]),
}
AUTHORS = ["A. Sharma", "R. Verma", "S. Iyer", "K. Menon", "P. Gupta", "N. Rao", "T. Singh",
           "M. Das", "L. Kapoor", "D. Nair", "J. Smith", "E. Brown", "H. Patel", "V. Reddy"]
FIRST = ["Aarav", "Diya", "Kabir", "Ishita", "Rohan", "Meera", "Arjun", "Sneha", "Vivaan", "Ananya",
         "Kunal", "Pooja", "Yash", "Riya", "Dev", "Tanvi", "Nikhil", "Simran", "Aditya", "Kavya"]
LAST = ["Sharma", "Verma", "Rao", "Singh", "Gupta", "Mehta", "Nair", "Joshi", "Kapoor", "Yadav"]
DEPARTMENTS = ["CSE", "ECE", "Mechanical", "Civil", "Maths", "Physics"]


def make_books():
    books = []
    n = 1
    for genre, (_, titles) in GENRES.items():
        for title in titles:
            books.append(Book(f"B{n:03d}", title, random.choice(AUTHORS), genre, random.randint(2, 5)))
            n += 1
    return books[:60]


def make_members():
    members = []
    for i in range(1, 41):
        name = f"{random.choice(FIRST)} {random.choice(LAST)}"
        dept = random.choice(DEPARTMENTS)
        cls = FacultyMember if i > 28 else StudentMember     # 28 students, 12 faculty
        members.append(cls(f"M{i:03d}", name, dept))
    return members


def make_transactions(books, members):
    weights = [GENRES[b.genre][0] for b in books]
    rows = []
    start = date(2026, 1, 5)
    for i in range(1, 201):
        member = random.choice(members)
        book = random.choices(books, weights=weights)[0]
        issue = start + timedelta(days=random.randint(0, 300))
        due = issue + timedelta(days=member.loan_days)
        # students are late more often than faculty
        if member.member_type() == "Student":
            offset = random.choice([-10, -8, -6, -5, -4, -3, -2, -1, 0, 0, 1, 3, 6, 10]) if random.random() < 0.9 else random.randint(15, 25)
        else:
            offset = random.randint(-12, 0) if random.random() < 0.85 else random.randint(6, 14)
        returned = due + timedelta(days=offset)
        rows.append({
            "txn_id": f"T{i:04d}", "member_id": member.member_id,
            "member_type": member.member_type(), "book_id": book.book_id, "genre": book.genre,
            "issue_date": issue.isoformat(), "due_date": due.isoformat(),
            "return_date": returned.isoformat(),
            "fine": member.calculate_fine((returned - due).days),
        })
    return rows


def add_open_loans(rows, books, members):
    """The last few loans (November 2026) are still out - some are already overdue."""
    students = [m for m in members if m.member_type() == "Student"][:8]
    for k, member in enumerate(students):
        book = books[k * 7 % len(books)]
        issue = date(2026, 11, 1) + timedelta(days=k * 3)
        n = len(rows) + 1
        rows.append({
            "txn_id": f"T{n:04d}", "member_id": member.member_id,
            "member_type": member.member_type(), "book_id": book.book_id, "genre": book.genre,
            "issue_date": issue.isoformat(),
            "due_date": (issue + timedelta(days=member.loan_days)).isoformat(),
            "return_date": "", "fine": 0,
        })
        book.issue()
        member.borrowed.append(book.book_id)


def make_dirty(rows):
    """Add messy data on purpose: duplicates and blank cells."""
    closed = [r for r in rows if r["return_date"]]
    for r in random.sample(closed, 4):
        r["fine"] = ""                          # missing fine
    for r in random.sample(closed, 5):
        r["member_type"] = ""                   # missing member type
    for r in random.sample(rows, 6):
        rows.append(dict(r))                    # exact duplicate rows
    random.shuffle(rows)
    return rows


if __name__ == "__main__":
    os.makedirs(DATA_DIR, exist_ok=True)
    books = make_books()
    members = make_members()
    rows = make_transactions(books, members)
    add_open_loans(rows, books, members)
    rows.sort(key=lambda r: r["txn_id"])

    with open(BOOKS_FILE, "w") as f:
        json.dump([b.to_dict() for b in books], f, indent=2)
    with open(MEMBERS_FILE, "w") as f:
        json.dump([m.to_dict() for m in members], f, indent=2)

    rows = make_dirty(rows)
    with open(TRANSACTIONS_FILE, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=TRANSACTION_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Created {len(books)} books, {len(members)} members, {len(rows)} transaction rows.")
