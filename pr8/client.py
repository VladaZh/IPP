import argparse

import grpc

import bugtracker_pb2 as pb
import bugtracker_pb2_grpc

SEVERITIES = {"minor": pb.MINOR, "major": pb.MAJOR, "critical": pb.CRITICAL}
STATUSES = {"open": pb.OPEN, "in_progress": pb.IN_PROGRESS,
            "resolved": pb.RESOLVED, "closed": pb.CLOSED}


def show(bug):
    print(f"#{bug.id} [{pb.Severity.Name(bug.severity)}] [{pb.Status.Name(bug.status)}] "
          f"{bug.title} | автор: {bug.reporter} | исполнитель: {bug.assignee or '—'} "
          f"| изменено: {bug.updated_at}")
    if bug.description:
        print(f"    {bug.description}")


def main():
    parser = argparse.ArgumentParser(description="Клиент Bug Tracker (gRPC)")
    parser.add_argument("--addr", default="localhost:50053")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("create")
    p.add_argument("title")
    p.add_argument("-d", "--description", default="")
    p.add_argument("-s", "--severity", choices=SEVERITIES, default="minor")
    p.add_argument("-r", "--reporter", required=True)

    p = sub.add_parser("update")
    p.add_argument("id", type=int)
    p.add_argument("title")
    p.add_argument("-d", "--description", default="")
    p.add_argument("-s", "--severity", choices=SEVERITIES, default="minor")
    p.add_argument("-a", "--assignee", default="")

    p = sub.add_parser("list")
    p.add_argument("--status", choices=STATUSES)
    p.add_argument("--severity", choices=SEVERITIES)
    p.add_argument("--assignee", default="")

    p = sub.add_parser("status")
    p.add_argument("id", type=int)
    p.add_argument("new_status", choices=STATUSES)

    for name in ("get", "delete"):
        sub.add_parser(name).add_argument("id", type=int)

    args = parser.parse_args()

    with grpc.insecure_channel(args.addr) as channel:
        stub = bugtracker_pb2_grpc.BugTrackerServiceStub(channel)
        try:
            if args.cmd == "create":
                show(stub.CreateBug(pb.CreateBugRequest(
                    title=args.title, description=args.description,
                    severity=SEVERITIES[args.severity], reporter=args.reporter)))
            elif args.cmd == "update":
                show(stub.UpdateBug(pb.UpdateBugRequest(
                    id=args.id, title=args.title, description=args.description,
                    severity=SEVERITIES[args.severity], assignee=args.assignee)))
            elif args.cmd == "list":
                resp = stub.ListBugs(pb.ListBugsRequest(
                    status=STATUSES.get(args.status, 0),
                    severity=SEVERITIES.get(args.severity, 0),
                    assignee=args.assignee))
                if not resp.bugs:
                    print("Ошибок не найдено")
                for b in resp.bugs:
                    show(b)
            elif args.cmd == "get":
                show(stub.GetBug(pb.GetBugRequest(id=args.id)))
            elif args.cmd == "status":
                show(stub.ChangeStatus(pb.ChangeStatusRequest(
                    id=args.id, status=STATUSES[args.new_status])))
            elif args.cmd == "delete":
                stub.DeleteBug(pb.DeleteBugRequest(id=args.id))
                print(f"Запись #{args.id} удалена")
        except grpc.RpcError as e:
            print(f"Ошибка [{e.code().name}]: {e.details()}")


if __name__ == "__main__":
    main()
