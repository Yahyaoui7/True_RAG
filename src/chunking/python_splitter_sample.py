"""
Sample Python file for testing a recursive code splitter.

It includes:
- Top-level functions
- Classes and methods
- Nested functions
- Decorators
- Multiline strings
- Comments
- Long expressions
"""

import json
from pathlib import Path


DEFAULT_LIMIT = 80


def greet(name: str) -> str:
    """Return a greeting."""
    message = f"Hello, {name}!"
    return message


def calculate_total(items: list[float], tax: float = 0.2) -> float:
    """Calculate the total price, including tax."""
    subtotal = sum(items)
    total = subtotal + (subtotal * tax)
    return round(total, 2)


class User:
    """A simple user model."""

    def __init__(self, name: str, age: int):
        self.name = name
        self.age = age

    def introduce(self) -> str:
        return f"My name is {self.name} and I am {self.age} years old."

    def is_adult(self) -> bool:
        return self.age >= 18


class UserManager:
    """Manage a collection of users."""

    def __init__(self):
        self.users: list[User] = []

    def add_user(self, user: User) -> None:
        self.users.append(user)

    def find_user(self, name: str) -> User | None:
        for user in self.users:
            if user.name == name:
                return user
        return None

    def list_adults(self) -> list[User]:
        adults = []
        for user in self.users:
            if user.is_adult():
                adults.append(user)
        return adults


def process_data(data: dict) -> dict:
    """Example with a nested function."""

    def normalize_key(key: str) -> str:
        return key.strip().lower().replace(" ", "_")

    result = {}
    for key, value in data.items():
        result[normalize_key(key)] = value

    return result


def build_report(users: list[User]) -> str:
    """Build a multiline report."""
    lines = [
        "USER REPORT",
        "===========",
    ]

    for index, user in enumerate(users, start=1):
        lines.append(f"{index}. {user.introduce()}")

    return "\n".join(lines)


def load_json(path: str) -> dict:
    """Load JSON data from a file."""
    file_path = Path(path)

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    with file_path.open("r", encoding="utf-8") as file:
        return json.load(file)


# A decorator example.
def log_call(function):
    def wrapper(*args, **kwargs):
        print(f"Calling {function.__name__}")
        return function(*args, **kwargs)

    return wrapper


@log_call
def multiply(a: int, b: int) -> int:
    return a * b


LONG_DESCRIPTION = """
This multiline string is useful for testing a splitter.
It contains several lines.
It also contains words and punctuation.
A splitter should avoid breaking useful content when possible.
"""


if __name__ == "__main__":
    people = [
        User("Alice", 25),
        User("Bob", 16),
        User("Charlie", 31),
    ]

    manager = UserManager()
    for person in people:
        manager.add_user(person)

    print(greet("Python"))
    print("Total:", calculate_total([10.0, 20.0, 5.0]))
    print(build_report(manager.list_adults()))
    print(process_data({" First Name ": "Alice", "CITY": "Rabat"}))
    print("Multiply:", multiply(6, 7))
