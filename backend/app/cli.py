"""Administrative commands that must be run deliberately by an operator."""

import argparse
import sys

from sqlalchemy import func

from app.database import SessionLocal
from app.models.user1 import User
from app.services.audit_service import record_audit


def promote_super_admin(email: str) -> int:
    db = SessionLocal()
    try:
        user = db.query(User).filter(func.lower(User.email) == email.strip().lower()).with_for_update().first()
        if not user:
            print("No existing user matches that email; no role was changed.", file=sys.stderr)
            return 2
        if not user.is_active:
            print("The account is inactive; activate it before promotion.", file=sys.stderr)
            return 2
        if user.role == "super_admin":
            print("The account is already a super administrator.")
            return 0
        previous_role = user.role
        user.role = "super_admin"
        record_audit(
            db,
            actor=None,
            action="user.role_bootstrapped",
            resource_type="user",
            resource_id=user.id,
            details={"from_role": previous_role, "to_role": "super_admin", "provisioned_by": "local_cli"},
        )
        db.commit()
        print("Existing account promoted to super administrator; no other user data changed.")
        return 0
    except Exception:
        db.rollback()
        print("Unable to promote the existing account; no role change was committed.", file=sys.stderr)
        return 1
    finally:
        db.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    promote = commands.add_parser("promote-super-admin", help="promote one existing active account")
    promote.add_argument("email", help="email of the existing account to promote")
    args = parser.parse_args()
    if args.command == "promote-super-admin":
        return promote_super_admin(args.email)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
