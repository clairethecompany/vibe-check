"""A tiny module so the repo has something to PR against."""


def greet(name: str) -> str:
    """Return a friendly greeting."""
    # TODO: make this less cringe later
    if not name:
        name = "stranger"  # ugh, fix this
    return f"hi {name}, good vibes only"


def shout(name: str) -> str:
    """Return a LOUD greeting. Idk why we need this but Ryan asked."""
    return greet(name).upper() + "!!!"


if __name__ == "__main__":
    print(greet("world"))
    print(shout("world"))
