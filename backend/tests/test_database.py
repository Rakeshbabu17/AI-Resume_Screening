
import sys
from pathlib import Path

# Add the backend folder to Python's import path
backend_dir = Path(__file__).resolve().parent.parent

if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.database import SessionLocal
from app.models import Job


def test_database_connection():
    db = SessionLocal()

    try:
        # Insert a test job
        test_job = Job(
            job_title="Junior Python Developer",
            job_description=(
                "Looking for a candidate with Python, SQL "
                "and FastAPI knowledge."
            )
        )

        db.add(test_job)
        db.commit()
        db.refresh(test_job)

        print("Job inserted successfully!")
        print("Job ID:", test_job.job_id)
        print("Job Title:", test_job.job_title)

        # Retrieve the inserted job
        saved_job = db.query(Job).filter(
            Job.job_id == test_job.job_id
        ).first()

        assert saved_job is not None

        print("\nDatabase retrieval successful!")
        print("Retrieved:", saved_job.job_title)

        print("\nDatabase test passed successfully.")

    except Exception as error:
        db.rollback()
        print("Database operation failed:", error)
        raise

    finally:
        db.close()


if __name__ == "__main__":
    test_database_connection()
