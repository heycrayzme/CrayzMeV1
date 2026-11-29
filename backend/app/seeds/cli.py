"""CLI runner for idempotent Day 1 database seeding."""

import json

from app.core.config import get_settings
from app.core.database import build_engine, build_session_factory
from app.seeds.pilot_bengaluru import seed_pilot_bengaluru_catalogue
from app.seeds.seed_data import seed_initial_catalogue


def main() -> None:
    settings = get_settings()
    engine = build_engine(settings)
    session_factory = build_session_factory(engine)
    try:
        with session_factory() as session:
            summary = seed_initial_catalogue(session)
            pilot_summary = seed_pilot_bengaluru_catalogue(session)
            summary.update(pilot_summary)
        print(json.dumps(summary))
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
