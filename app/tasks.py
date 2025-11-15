from .celery_app import celery
from .models import Widget, WidgetStatus
from .database import SessionLocal
from .widget_logic import determine_outcome

import logging
import random
import time

logger = logging.getLogger(__name__)


@celery.task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_kwargs={'max_retries': 3})
def process_widget(self, widget_id: int) -> None:
    duration = random.randint(5, 15)
    logger.info(f'Processing widget {widget_id}; sleeping for {duration} seconds')
    time.sleep(duration)

    session = SessionLocal()
    try:
        widget = session.get(Widget, widget_id)
        if not widget:
            logger.warning(f'Widget {widget_id} not found during processing')
            return

        succeeded = determine_outcome(widget.name, widget.complexity_score)
        widget.status = WidgetStatus.success if succeeded else WidgetStatus.failed
        session.commit()
        logger.info(f'Widget {widget_id} finished with status {widget.status}')
    except Exception as exc:
        logger.exception(f'Processing widget {widget_id} failed: {exc}', widget_id, exc)
        raise self.retry(exc=exc)
    finally:
        session.close()

