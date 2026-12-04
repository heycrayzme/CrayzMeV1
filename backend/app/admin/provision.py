"""Secure local CLI for assigning ADMIN or REVIEWER roles (never public self-assignment)."""

import argparse
import sys

from sqlalchemy import select

from app.core.config import get_settings
from app.core.database import build_engine, build_session_factory
from app.models.enums import AuditActorType, UserRole
from app.models.governance import AuditEvent
from app.models.users import User


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Assign ADMIN or REVIEWER role to an existing user."
    )
    parser.add_argument("--email", required=True, help="Existing user email address")
    parser.add_argument(
        "--role",
        required=True,
        choices=[UserRole.ADMIN.value, UserRole.REVIEWER.value, UserRole.EXPLORER.value],
    )
    args = parser.parse_args()

    settings = get_settings()
    engine = build_engine(settings)
    factory = build_session_factory(engine)
    try:
        with factory() as db:
            user = db.scalar(select(User).where(User.email == args.email.strip().lower()))
            if user is None:
                print(f"User not found: {args.email}", file=sys.stderr)
                return 1
            previous_role = user.role
            user.role = args.role
            db.add(
                AuditEvent(
                    actor_user_id=user.id,
                    actor_type=AuditActorType.SYSTEM.value,
                    event_type="admin.role_assigned_cli",
                    target_entity="users",
                    target_id=str(user.id),
                    metadata_json={"previous_role": previous_role, "new_role": args.role},
                )
            )
            db.commit()
            print(f"Updated {user.email} role: {previous_role} -> {args.role}")
        return 0
    finally:
        engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
