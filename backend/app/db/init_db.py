from app.db.models import (  # noqa: F401
    EvidencePassage,
    Job,
    JobEvent,
    ResearchJob,
    ResearchJobEvent,
    ResearchSource,
    SearchCandidate,
)
from app.db.session import Base, engine


def init_db() -> None:
    Base.metadata.create_all(bind=engine)


if __name__ == "__main__":
    print("Initializing WebSift database tables...")
    init_db()
    print("Database tables created successfully.")
