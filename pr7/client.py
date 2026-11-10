import requests

URL = "http://127.0.0.1:8000/"


def execute(query: str, variables: dict | None = None) -> dict:
    resp = requests.post(URL, json={"query": query, "variables": variables or {}}, timeout=10)
    resp.raise_for_status()
    payload = resp.json()
    if "errors" in payload:
        raise RuntimeError(payload["errors"][0]["message"])
    return payload["data"]


def list_books():
    q = """
    query {
      books { id name genre year author { name } }
    }"""
    return execute(q)["books"]


def books_by_genre(genre: str):
    q = """
    query($genre: String!) {
      booksByGenre(genre: $genre) { id name author { name } }
    }"""
    return execute(q, {"genre": genre})["booksByGenre"]


def authors_with_books():
    q = """
    query { authors { id name books { name } } }"""
    return execute(q)["authors"]


def add_book(name, genre, author_id, year=None):
    q = """
    mutation($input: BookInput!) {
      addBook(input: $input) { id name genre author { name } }
    }"""
    return execute(q, {"input": {"name": name, "genre": genre,
                                 "authorId": author_id, "year": year}})["addBook"]


def update_book(book_id, **fields):
    q = """
    mutation($id: ID!, $input: BookUpdateInput!) {
      updateBook(id: $id, input: $input) { id name genre year }
    }"""
    return execute(q, {"id": book_id, "input": fields})["updateBook"]


def delete_book(book_id) -> bool:
    q = "mutation($id: ID!) { deleteBook(id: $id) }"
    return execute(q, {"id": book_id})["deleteBook"]


if __name__ == "__main__":
    print("Все книги:")
    for b in list_books():
        print(f"  [{b['id']}] {b['name']} — {b['author']['name']} ({b['genre']}, {b['year']})")

    print("\nЖанр «Роман»:", [b["name"] for b in books_by_genre("Роман")])

    new = add_book("Идиот", "Роман", "2", 1869)
    print("Добавлена:", new)

    print("Обновлена:", update_book(new["id"], year=1963))

    print("\nАвторы и их книги:")
    for a in authors_with_books():
        print(f"  {a['name']}: {[b['name'] for b in a['books']]}")

    print("\nУдалена:", delete_book(new["id"]))
