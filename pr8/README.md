# Bug Tracker — gRPC (Python)

## Установка и генерация кода
    pip install -r requirements.txt
    python -m grpc_tools.protoc -I. --python_out=. --grpc_python_out=. bugtracker.proto

## Запуск
    python server.py                       # терминал 1, порт 50053
    python client.py create "Падает при входе" -s critical -r Иванов
    python client.py list

## CRUD
| RPC          | Операция |
|--------------|----------|
| CreateBug    | Create   |
| GetBug       | Read     |
| ListBugs     | Read (фильтры: статус, серьёзность, исполнитель) |
| UpdateBug    | Update (поля) |
| ChangeStatus | Update (статус, с проверкой переходов) |
| DeleteBug    | Delete   |

## Жизненный цикл статусов
    OPEN -> IN_PROGRESS | CLOSED
    IN_PROGRESS -> OPEN | RESOLVED
    RESOLVED -> OPEN (переоткрытие) | CLOSED
    CLOSED -> OPEN
Недопустимый переход возвращает FAILED_PRECONDITION.
