"""storage.py - Saving and loading data (JSON for books/members, CSV for transactions)."""
import csv
import json
import os

from models import Book, make_member

DATA_DIR = "data"
BOOKS_FILE = os.path.join(DATA_DIR, "books.json")
MEMBERS_FILE = os.path.join(DATA_DIR, "members.json")
TRANSACTIONS_FILE = os.path.join(DATA_DIR, "transactions.csv")

TRANSACTION_COLUMNS = ["txn_id", "member_id", "member_type", "book_id", "genre",
                       "issue_date", "due_date", "return_date", "fine"]


def save_books(books):
    with open(BOOKS_FILE, "w") as f:
        json.dump([b.to_dict() for b in books.values()], f, indent=2)


def load_books():
    with open(BOOKS_FILE) as f:
        rows = json.load(f)
    return {r["book_id"]: Book(**r) for r in rows}


def save_members(members):
    with open(MEMBERS_FILE, "w") as f:
        json.dump([m.to_dict() for m in members.values()], f, indent=2)


def load_members():
    with open(MEMBERS_FILE) as f:
        rows = json.load(f)
    return {r["member_id"]: make_member(r) for r in rows}


def save_transactions(transactions):
    with open(TRANSACTIONS_FILE, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=TRANSACTION_COLUMNS)
        writer.writeheader()
        writer.writerows(transactions)


def read_transactions(path=TRANSACTIONS_FILE):
    """GENERATOR: yields one row at a time instead of loading the whole file."""
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            yield row
