# Библиотека: GraphQL (Python + Ariadne)

    pip install -r requirements.txt
    uvicorn server:app --reload --port 1111     # сервер, http://127.0.0.1:1111/ — GraphQL Explorer
    python client.py                 # клиент (в другом терминале)

Пример запроса в Explorer:

1) { books { id name genre author { name } } }
2) query {
  book(id: "1") {
    id
    name
    genre
    year
    author {
      id
      name
    }
  }
}
3) mutation {
  addBook(input: {
    name: "Идиот"
    genre: "Роман"
    year: 1869
    authorId: "2"
  }) {
    id
    name
    genre
    year
    author {
      name
    }
  }
}
4) query {
  book(id: "999") {
    id
    name
  }
}