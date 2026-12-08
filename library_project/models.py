"""models.py - Classes and custom exceptions for the Library Management project.

Unit 3 concepts used here:
  * classes with constructors (__init__)
  * encapsulation (private attributes + properties)
  * inheritance + polymorphism (StudentMember / FacultyMember override methods)
  * custom exceptions
"""


# ---------------------------------------------------------------------------
# Custom exceptions
# ---------------------------------------------------------------------------
class BookNotAvailableError(Exception):
    """Raised when every copy of a book is already issued."""

    def __init__(self, title):
        self.title = title
        super().__init__(f"Sorry, no copies of '{title}' are available right now.")


class MemberLimitError(Exception):
    """Raised when a member has reached their borrowing limit."""

    def __init__(self, name, limit):
        self.name = name
        self.limit = limit
        super().__init__(f"{name} has already borrowed the maximum of {limit} books.")


# ---------------------------------------------------------------------------
# Book
# ---------------------------------------------------------------------------
class Book:
    def __init__(self, book_id, title, author, genre, copies_total, copies_available=None):
        self.book_id = book_id
        self.title = title
        self.author = author
        self.genre = genre
        self.copies_total = copies_total
        # double underscore = private: it can only be changed through issue()/give_back()
        self.__copies_available = copies_total if copies_available is None else copies_available

    @property
    def copies_available(self):
        """Read-only view of the private counter (encapsulation)."""
        return self.__copies_available

    def is_available(self):
        return self.__copies_available > 0

    def issue(self):
        if not self.is_available():
            raise BookNotAvailableError(self.title)
        self.__copies_available -= 1

    def give_back(self):
        if self.__copies_available < self.copies_total:
            self.__copies_available += 1

    def to_dict(self):
        return {
            "book_id": self.book_id,
            "title": self.title,
            "author": self.author,
            "genre": self.genre,
            "copies_total": self.copies_total,
            "copies_available": self.__copies_available,
        }

    def __str__(self):
        return (f"{self.book_id:<6} {self.title:<38} {self.author:<22} "
                f"{self.genre:<14} {self.copies_available}/{self.copies_total}")


# ---------------------------------------------------------------------------
# Members: one parent class, two child classes
# ---------------------------------------------------------------------------
class Member:
    """Parent class. Child classes change the rules by overriding things."""

    borrow_limit = 2          # class attributes: shared default rules
    loan_days = 14
    fine_per_day = 2

    def __init__(self, member_id, name, department="General", fines_due=0):
        self.member_id = member_id
        self.name = name
        self.department = department
        self.__fines_due = fines_due     # private
        self.borrowed = []               # list of book_ids currently borrowed

    @property
    def fines_due(self):
        return self.__fines_due

    def add_fine(self, amount):
        if amount > 0:
            self.__fines_due += amount

    def pay_fines(self):
        paid = self.__fines_due
        self.__fines_due = 0
        return paid

    def can_borrow(self):
        return len(self.borrowed) < self.borrow_limit

    def member_type(self):
        return "Member"

    def calculate_fine(self, days_late):
        """Default rule: a flat rate for every late day."""
        return max(days_late, 0) * self.fine_per_day

    def to_dict(self):
        return {
            "member_id": self.member_id,
            "name": self.name,
            "member_type": self.member_type(),
            "department": self.department,
            "fines_due": self.__fines_due,
        }

    def __str__(self):
        return (f"{self.member_id:<6} {self.name:<22} {self.member_type():<8} "
                f"{self.department:<12} borrowed={len(self.borrowed)}/{self.borrow_limit} "
                f"fines=Rs.{self.fines_due}")


class StudentMember(Member):
    borrow_limit = 3
    loan_days = 14
    fine_per_day = 2

    def member_type(self):
        return "Student"

    # Polymorphism: same method name, different behaviour.
    def calculate_fine(self, days_late):
        """Students pay Rs.2 per late day, no grace period."""
        return max(days_late, 0) * self.fine_per_day


class FacultyMember(Member):
    borrow_limit = 10
    loan_days = 30
    fine_per_day = 1
    grace_days = 5

    def member_type(self):
        return "Faculty"

    def calculate_fine(self, days_late):
        """Faculty get a 5-day grace period, then Rs.1 per late day."""
        return max(days_late - self.grace_days, 0) * self.fine_per_day


def make_member(data):
    """Build the right kind of Member object from a dictionary (used when loading JSON)."""
    kind = data.get("member_type", "Student")
    cls = FacultyMember if kind == "Faculty" else StudentMember
    return cls(data["member_id"], data["name"], data.get("department", "General"),
               data.get("fines_due", 0))
