"""A tiny module so the repo has something to PR against."""


def greet(name: str) -> str:
    """Return a friendly greeting."""
    return f"hi {name}, good vibes only"


if __name__ == "__main__":
    print(greet("world"))
