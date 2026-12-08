"""utils.py - Helper functions: input validation and Unit 2 coding patterns."""


# ---------------------------------------------------------------------------
# Input validation (Unit 1): keep asking until the user types something valid
# ---------------------------------------------------------------------------
def get_int(prompt, low=None, high=None):
    while True:
        text = input(prompt).strip()
        try:
            value = int(text)          # type casting
        except ValueError:
            print("  Please enter a whole number.")
            continue
        if (low is not None and value < low) or (high is not None and value > high):
            print(f"  Number must be between {low} and {high}.")
            continue
        return value


def get_text(prompt):
    while True:
        text = input(prompt).strip()
        if text:
            return text
        print("  This cannot be empty.")


# ---------------------------------------------------------------------------
# Unit 2 coding patterns
# ---------------------------------------------------------------------------
def frequency_count(items):
    """Pattern 1 - frequency count: how many times does each item appear?"""
    counts = {}
    for item in items:
        counts[item] = counts.get(item, 0) + 1
    return counts


def find_duplicates(items):
    """Pattern 2 - duplicate detection using a set."""
    seen = set()
    duplicates = set()
    for item in items:
        if item in seen:
            duplicates.add(item)
        else:
            seen.add(item)
    return duplicates


def binary_search(sorted_list, target, low=0, high=None):
    """Pattern 3 - search. RECURSIVE binary search: the function calls itself
    on a smaller part of the list until the target is found or the part is empty."""
    if high is None:
        high = len(sorted_list) - 1
    if low > high:                      # base case: nothing left to search
        return -1
    mid = (low + high) // 2
    if sorted_list[mid] == target:      # base case: found it
        return mid
    if sorted_list[mid] < target:       # recursive cases
        return binary_search(sorted_list, target, mid + 1, high)
    return binary_search(sorted_list, target, low, mid - 1)


def top_n(counts, n=3):
    """Return the n biggest entries of a frequency dictionary as (item, count) tuples."""
    return sorted(counts.items(), key=lambda pair: pair[1], reverse=True)[:n]
