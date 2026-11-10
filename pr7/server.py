from itertools import count
from pathlib import Path

from ariadne import (MutationType, ObjectType, QueryType,
                     load_schema_from_path, make_executable_schema)
from ariadne.asgi import GraphQL

authors = {
    "1": {"id": "1", "name": "Булгаков Михаил Афанасьевич"},
    "2": {"id": "2", "name": "Достоевский Фёдор Михайлович"},
    "3": {"id": "3", "name": "Стругацкий Аркадий Натанович"},
}
books = {
    "1": {"id": "1", "name": "Мастер и Маргарита", "genre": "Роман", "year": 1967, "authorId": "1"},
    "2": {"id": "2", "name": "Собачье сердце", "genre": "Повесть", "year": 1987, "authorId": "1"},
    "3": {"id": "3", "name": "Преступление и наказание", "genre": "Роман", "year": 1866, "authorId": "2"},
    "4": {"id": "4", "name": "Пикник на обочине", "genre": "Фантастика", "year": 1972, "authorId": "3"},
}
author_seq = count(len(authors) + 1)
book_seq = count(len(books) + 1)

query = QueryType()
mutation = MutationType()
book_type = ObjectType("Book")
author_type = ObjectType("Author")


@query.field("books")
def resolve_books(*_):
    return list(books.values())


@query.field("book")
def resolve_book(*_, id):
    return books.get(id)


@query.field("booksByGenre")
def resolve_books_by_genre(*_, genre):
    return [b for b in books.values() if b["genre"].lower() == genre.lower()]


@query.field("authors")
def resolve_authors(*_):
    return list(authors.values())


@query.field("author")
def resolve_author(*_, id):
    return authors.get(id)


@book_type.field("author")
def resolve_book_author(book, *_):
    return authors[book["authorId"]]


@author_type.field("books")
def resolve_author_books(author, *_):
    return [b for b in books.values() if b["authorId"] == author["id"]]


@mutation.field("addAuthor")
def resolve_add_author(*_, name):
    new_id = str(next(author_seq))
    authors[new_id] = {"id": new_id, "name": name}
    return authors[new_id]


@mutation.field("addBook")
def resolve_add_book(*_, input):
    if input["authorId"] not in authors:
        raise ValueError(f"Автор с id={input['authorId']} не найден")
    new_id = str(next(book_seq))
    books[new_id] = {"id": new_id, **input}
    return books[new_id]


@mutation.field("updateBook")
def resolve_update_book(*_, id, input):
    book = books.get(id)
    if book is None:
        return None
    if input.get("authorId") and input["authorId"] not in authors:
        raise ValueError(f"Автор с id={input['authorId']} не найден")
    book.update({k: v for k, v in input.items() if v is not None})
    return book


@mutation.field("deleteBook")
def resolve_delete_book(*_, id):
    return books.pop(id, None) is not None


type_defs = load_schema_from_path(str(Path(__file__).with_name("schema.graphql")))
schema = make_executable_schema(type_defs, query, mutation, book_type, author_type)
app = GraphQL(schema, debug=True)
