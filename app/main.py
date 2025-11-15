from fastapi import Depends, FastAPI, Header, HTTPException, status
from sqlalchemy.orm import Session

from .database import get_db, create_tables
from .models import Widget, WidgetStatus
from .rate_limiter import rate_limiter
from .schemas import WidgetCreate, WidgetResponse
from .tasks import process_widget

app = FastAPI()


@app.on_event('startup')
async def prepare_db():
    create_tables()


async def parse_priority_header(priority_header: str | None) -> bool:
    if priority_header is None:
        return False
    return priority_header.lower() == 'true'


@app.post('/widgets', status_code=status.HTTP_202_ACCEPTED, response_model=WidgetResponse)
async def submit_widget(widget: WidgetCreate, db: Session = Depends(get_db), user_id: str = Header(..., alias='X-User-ID'), priority_header: str | None = Header(None, alias='X-Priority-Request'),) -> WidgetResponse:
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='X-User-ID header is required',
        )

    is_priority = await parse_priority_header(priority_header)
    await rate_limiter.enforce(user_id, is_priority)

    widget_model = Widget(
        name=widget.name,
        complexity_score=widget.complexity_score,
        status=WidgetStatus.pending,
    )
    db.add(widget_model)
    db.commit()
    db.flush()

    process_widget.delay(widget_model.id)

    return WidgetResponse(widget_id=widget_model.id, status=widget_model.status.value)

