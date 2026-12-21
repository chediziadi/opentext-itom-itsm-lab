
import asyncio
from contextlib import asynccontextmanager, suppress
from app.config import settings
from fastapi import FastAPI
from app.logging_config import configure_logging, get_logger
from app.api.processing import router as processing_router
from app.api.events import router as events_router
from app.api.incidents import router as incidents_router

from app.database import SessionLocal
from app.init_db import initialize_database
from app.integration.processor import recover_stale_events
from app.simulator.smax_api import router as smax_router

configure_logging()

logger = get_logger(__name__)


async def stale_event_recovery_scheduler():
    while True:
        await asyncio.sleep(
            settings.RECOVERY_SCHEDULER_INTERVAL_SECONDS
        )

        db = SessionLocal()

        try:
            result = await asyncio.to_thread(
                recover_stale_events,
                db
            )

            if result["recovered_count"] > 0:
                logger.info(
                    "Automatic stale event recovery completed. recovered_count=%s",
                    result["recovered_count"]
		)
        except Exception:
            logger.exception("Stale event recovery failed.")

        finally:
            db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()

    recovery_task = asyncio.create_task(
        stale_event_recovery_scheduler()
    )

    yield

    recovery_task.cancel()

    with suppress(asyncio.CancelledError):
        await recovery_task


app = FastAPI(
    title=settings.APP_NAME,
    description="A local simulation of ITOM event management and ITSM incident integration.",
    version=settings.APP_VERSION,
    lifespan=lifespan
)


@app.get("/")
def root():
    return {
        "application": "OpenText ITOM-ITSM Integration Lab",
        "status": "online",
        "mode": "local_simulation"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "database": "initialized"
    }


app.include_router(events_router)
app.include_router(processing_router)
app.include_router(incidents_router)
app.include_router(smax_router)
