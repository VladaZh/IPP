# Библиотека: GraphQL (Python + Ariadne)

    pip install -r requirements.txt
    uvicorn server:app --reload      # сервер, http://127.0.0.1:8000/ — GraphQL Explorer
    python client.py                 # клиент (в другом терминале)

Пример запроса в Explorer:

    { books { id name genre author { name } } }
