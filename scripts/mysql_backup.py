"""Create a non-overwriting MySQL dump or restore it into a new database."""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONTAINER = "traceforge-mysql"
RESTORE_DB_PATTERN = re.compile(r"^traceforge_restore_[0-9]{8}_[0-9]{6}$")
MYSQL_SHELL = (
    'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" '
    'mysql --user=root --batch --skip-column-names'
)


def run_backup(container: str, output: Path) -> None:
    output = output.expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)

    try:
        dump_file = output.open("xb")
    except FileExistsError as exc:
        raise SystemExit(f"Refusing to overwrite existing backup: {output}") from exc

    command = [
        "docker", "exec", container,
        "sh", "-c",
        'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" '
        'mysqldump --user=root --single-transaction --routines --triggers '
        '"$MYSQL_DATABASE"',
    ]

    try:
        with dump_file:
            process = subprocess.Popen(command, stdout=dump_file, stderr=subprocess.PIPE)
            _, stderr = process.communicate()
            if process.returncode != 0:
                raise RuntimeError(stderr.decode("utf-8", errors="replace").strip())
            dump_file.flush()
        print(f"Backup created: {output} ({output.stat().st_size} bytes)")
    except Exception:
        output.unlink(missing_ok=True)
        raise


def run_restore(container: str, backup: Path, database: str | None) -> None:
    backup = backup.expanduser().resolve()
    if not backup.is_file() or backup.stat().st_size == 0:
        raise SystemExit(f"Backup file is missing or empty: {backup}")

    if database is None:
        database = f"traceforge_restore_{datetime.now():%Y%m%d_%H%M%S}"
    if not RESTORE_DB_PATTERN.fullmatch(database):
        raise SystemExit(
            "Restore database must use traceforge_restore_YYYYMMDD_HHMMSS "
            "to avoid overwriting the application database."
        )

    existence_query = (
        "SELECT COUNT(*) FROM information_schema.schemata "
        f"WHERE schema_name = '{database}';\n"
    ).encode("ascii")
    check = subprocess.run(
        ["docker", "exec", "-i", container, "sh", "-c", MYSQL_SHELL],
        input=existence_query,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if check.returncode != 0:
        raise RuntimeError(check.stderr.decode("utf-8", errors="replace").strip())
    if check.stdout.strip() != b"0":
        raise SystemExit(f"Refusing to restore into existing database: {database}")

    header = (
        f"CREATE DATABASE `{database}` CHARACTER SET utf8mb4;\n"
        f"USE `{database}`;\n"
    ).encode("ascii")
    process = subprocess.Popen(
        ["docker", "exec", "-i", container, "sh", "-c", MYSQL_SHELL],
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    assert process.stdin is not None
    assert process.stderr is not None
    try:
        process.stdin.write(header)
        with backup.open("rb") as source:
            shutil.copyfileobj(source, process.stdin)
        process.stdin.close()
        stderr = process.stderr.read()
        return_code = process.wait()
    except Exception:
        process.kill()
        process.wait()
        raise

    if return_code != 0:
        detail = stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(
            f"Restore did not complete successfully in {database}. "
            f"The newly created database was left untouched for inspection. {detail}"
        )

    print(f"Restore completed into new database: {database}")
    print("The original TraceForge database was not modified.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="action", required=True)

    backup_parser = subparsers.add_parser("backup", help="create a new SQL dump")
    backup_parser.add_argument("--container", default=DEFAULT_CONTAINER)
    backup_parser.add_argument(
        "--output",
        type=Path,
        default=PROJECT_ROOT / "backups" / f"traceforge_{datetime.now():%Y%m%d_%H%M%S}.sql",
    )

    restore_parser = subparsers.add_parser(
        "restore",
        help="restore into a new traceforge_restore_* database",
    )
    restore_parser.add_argument("backup", type=Path)
    restore_parser.add_argument("--container", default=DEFAULT_CONTAINER)
    restore_parser.add_argument("--database")

    args = parser.parse_args()
    try:
        if args.action == "backup":
            run_backup(args.container, args.output)
        else:
            run_restore(args.container, args.backup, args.database)
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"MySQL backup/restore failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
