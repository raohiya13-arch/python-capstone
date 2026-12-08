"""library.py - The Library class that ties books, members and transactions together."""
from datetime import date, timedelta

from models import MemberLimitError
from utils import binary_search, find_duplicates


class Library:
    def __init__(self):
        self.books = {}          # book_id   -> Book
        self.members = {}        # member_id -> Member
        self.transactions = []   # list of dictionaries (one per issue)

    # ----- loading ---------------------------------------------------------
    def load(self, books, members, transaction_rows):
        self.books = books
        self.members = members
        # remove accidental duplicate rows using the txn_id of each row
        seen = set()
        self.transactions = []
        for row in transaction_rows:
            if row["txn_id"] not in seen:
                seen.add(row["txn_id"])
                self.transactions.append(row)
        # rebuild each member's "currently borrowed" list from loans not yet returned
        for row in self.transactions:
            if row["return_date"] == "" and row["member_id"] in self.members:
                self.members[row["member_id"]].borrowed.append(row["book_id"])

    # ----- adding ----------------------------------------------------------
    def add_book(self, book):
        if book.book_id in self.books:
            raise ValueError(f"Book ID {book.book_id} already exists.")
        self.books[book.book_id] = book

    def add_member(self, member):
        if member.member_id in self.members:
            raise ValueError(f"Member ID {member.member_id} already exists.")
        self.members[member.member_id] = member

    # ----- searching -------------------------------------------------------
    def search_title(self, query):
        """Partial, case-insensitive title match (string matching)."""
        query = query.lower().strip()
        return [b for b in self.books.values() if query in b.title.lower()]

    def find_exact_title(self, title):
        """Exact search using the recursive binary search from utils.py."""
        sorted_books = sorted(self.books.values(), key=lambda b: b.title.lower())
        titles = [b.title.lower() for b in sorted_books]
        index = binary_search(titles, title.lower().strip())
        return sorted_books[index] if index != -1 else None

    def duplicate_titles(self):
        return find_duplicates([b.title.lower() for b in self.books.values()])

    # ----- issue and return ------------------------------------------------
    def _next_txn_id(self):
        return f"T{len(self.transactions) + 1:04d}"

    def issue_book(self, member_id, book_id, issue_date=None):
        member = self.members.get(member_id)
        book = self.books.get(book_id)
        if member is None:
            raise ValueError(f"No member with ID {member_id}.")
        if book is None:
            raise ValueError(f"No book with ID {book_id}.")
        if not member.can_borrow():
            raise MemberLimitError(member.name, member.borrow_limit)
        if book_id in member.borrowed:
            raise ValueError(f"{member.name} already has '{book.title}'.")

        book.issue()                          # may raise BookNotAvailableError
        issue_date = issue_date or date.today()
        due_date = issue_date + timedelta(days=member.loan_days)
        member.borrowed.append(book_id)
        record = {
            "txn_id": self._next_txn_id(),
            "member_id": member_id,
            "member_type": member.member_type(),
            "book_id": book_id,
            "genre": book.genre,
            "issue_date": issue_date.isoformat(),
            "due_date": due_date.isoformat(),
            "return_date": "",
            "fine": 0,
        }
        self.transactions.append(record)
        return record

    def return_book(self, member_id, book_id, return_date=None):
        member = self.members.get(member_id)
        if member is None or book_id not in member.borrowed:
            raise ValueError("That member has not borrowed that book.")
        return_date = return_date or date.today()

        # find the open record for this member + book
        record = next(r for r in self.transactions
                      if r["member_id"] == member_id and r["book_id"] == book_id
                      and r["return_date"] == "")
        days_late = (return_date - date.fromisoformat(record["due_date"])).days
        fine = member.calculate_fine(days_late)      # polymorphism in action

        record["return_date"] = return_date.isoformat()
        record["fine"] = fine
        member.borrowed.remove(book_id)
        member.add_fine(fine)
        self.books[book_id].give_back()
        return record, max(days_late, 0), fine

    # ----- reports ---------------------------------------------------------
    def overdue_loans(self, today=None):
        today = today or date.today()
        return [r for r in self.transactions
                if r["return_date"] == "" and date.fromisoformat(r["due_date"]) < today]

    def sorted_books(self, by="title"):
        keys = {
            "title": lambda b: b.title.lower(),
            "author": lambda b: b.author.lower(),
            "genre": lambda b: (b.genre, b.title.lower()),
        }
        return sorted(self.books.values(), key=keys[by])
