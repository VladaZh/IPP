import sqlite3
import threading
from concurrent import futures
from datetime import datetime

import grpc

import bugtracker_pb2 as pb
import bugtracker_pb2_grpc

DB_PATH = "bugs.db"

TRANSITIONS = {
    pb.OPEN: {pb.IN_PROGRESS, pb.CLOSED},
    pb.IN_PROGRESS: {pb.OPEN, pb.RESOLVED},
    pb.RESOLVED: {pb.OPEN, pb.CLOSED},
    pb.CLOSED: {pb.OPEN},
}


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


class BugRepository:
    def __init__(self, path: str):
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._lock = threading.Lock()
        with self._lock, self._conn:
            self._conn.execute(
                """CREATE TABLE IF NOT EXISTS bugs (
                       id INTEGER PRIMARY KEY AUTOINCREMENT,
                       title TEXT NOT NULL,
                       description TEXT NOT NULL DEFAULT '',
                       severity INTEGER NOT NULL,
                       status INTEGER NOT NULL,
                       reporter TEXT NOT NULL,
                       assignee TEXT NOT NULL DEFAULT '',
                       created_at TEXT NOT NULL,
                       updated_at TEXT NOT NULL)"""
            )

    def _get(self, bug_id):
        return self._conn.execute("SELECT * FROM bugs WHERE id=?", (bug_id,)).fetchone()

    def create(self, title, description, severity, reporter):
        ts = now()
        with self._lock, self._conn:
            cur = self._conn.execute(
                """INSERT INTO bugs (title, description, severity, status, reporter, created_at, updated_at)
                   VALUES (?,?,?,?,?,?,?)""",
                (title, description, severity, pb.OPEN, reporter, ts, ts))
            return self._get(cur.lastrowid)

    def get(self, bug_id):
        with self._lock:
            return self._get(bug_id)

    def list(self, status, severity, assignee):
        sql, params = "SELECT * FROM bugs WHERE 1=1", []
        if status:
            sql += " AND status=?"
            params.append(status)
        if severity:
            sql += " AND severity=?"
            params.append(severity)
        if assignee:
            sql += " AND assignee=?"
            params.append(assignee)
        sql += " ORDER BY severity DESC, id"
        with self._lock:
            return self._conn.execute(sql, params).fetchall()

    def update(self, bug_id, title, description, severity, assignee):
        with self._lock, self._conn:
            cur = self._conn.execute(
                """UPDATE bugs SET title=?, description=?, severity=?, assignee=?, updated_at=?
                   WHERE id=?""",
                (title, description, severity, assignee, now(), bug_id))
            return self._get(bug_id) if cur.rowcount else None

    def change_status(self, bug_id, new_status):
        with self._lock, self._conn:
            row = self._get(bug_id)
            if row is None:
                return "notfound", None
            if new_status not in TRANSITIONS[row["status"]]:
                return "invalid", row
            self._conn.execute("UPDATE bugs SET status=?, updated_at=? WHERE id=?",
                               (new_status, now(), bug_id))
            return "ok", self._get(bug_id)

    def delete(self, bug_id):
        with self._lock, self._conn:
            return self._conn.execute("DELETE FROM bugs WHERE id=?", (bug_id,)).rowcount > 0


def to_proto(row) -> pb.Bug:
    return pb.Bug(id=row["id"], title=row["title"], description=row["description"],
                  severity=row["severity"], status=row["status"], reporter=row["reporter"],
                  assignee=row["assignee"], created_at=row["created_at"],
                  updated_at=row["updated_at"])


class BugTrackerService(bugtracker_pb2_grpc.BugTrackerServiceServicer):
    def __init__(self, repo: BugRepository):
        self.repo = repo

    @staticmethod
    def _not_found(context, bug_id):
        context.abort(grpc.StatusCode.NOT_FOUND, f"Ошибка с id={bug_id} не найдена")

    @staticmethod
    def _require(context, value, name):
        if not value.strip():
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, f"Поле {name} не может быть пустым")

    def CreateBug(self, request, context):
        self._require(context, request.title, "title")
        self._require(context, request.reporter, "reporter")
        severity = request.severity or pb.MINOR
        row = self.repo.create(request.title.strip(), request.description,
                               severity, request.reporter.strip())
        return to_proto(row)

    def GetBug(self, request, context):
        row = self.repo.get(request.id)
        if row is None:
            self._not_found(context, request.id)
        return to_proto(row)

    def ListBugs(self, request, context):
        rows = self.repo.list(request.status, request.severity, request.assignee)
        return pb.ListBugsResponse(bugs=[to_proto(r) for r in rows])

    def UpdateBug(self, request, context):
        self._require(context, request.title, "title")
        severity = request.severity or pb.MINOR
        row = self.repo.update(request.id, request.title.strip(), request.description,
                               severity, request.assignee.strip())
        if row is None:
            self._not_found(context, request.id)
        return to_proto(row)

    def ChangeStatus(self, request, context):
        if request.status == pb.STATUS_UNSPECIFIED:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "Не указан новый статус")
        result, row = self.repo.change_status(request.id, request.status)
        if result == "notfound":
            self._not_found(context, request.id)
        if result == "invalid":
            context.abort(
                grpc.StatusCode.FAILED_PRECONDITION,
                f"Переход {pb.Status.Name(row['status'])} -> {pb.Status.Name(request.status)} запрещён")
        return to_proto(row)

    def DeleteBug(self, request, context):
        if not self.repo.delete(request.id):
            self._not_found(context, request.id)
        return pb.DeleteBugResponse(deleted=True)


def serve(port: int = 50053):
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    bugtracker_pb2_grpc.add_BugTrackerServiceServicer_to_server(
        BugTrackerService(BugRepository(DB_PATH)), server)
    server.add_insecure_port(f"[::]:{port}")
    server.start()
    print(f"gRPC-сервер Bug Tracker запущен на порту {port}")
    server.wait_for_termination()


if __name__ == "__main__":
    serve()
