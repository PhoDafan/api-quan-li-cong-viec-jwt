from datetime import date, datetime, timezone
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Task, TaskPriority, TaskStatus, User
from app.schemas import TaskCreate, TaskPage, TaskRead, TaskUpdate
from app.security import get_current_user

router = APIRouter(prefix="/tasks", tags=["tasks"])

NOT_FOUND = "Không tìm thấy công việc"


def _get_own_task(db: Session, task_id: int, owner_id: int) -> Task:
    task = db.scalar(
        select(Task).where(Task.id == task_id, Task.owner_id == owner_id)
    )
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=NOT_FOUND)
    return task


@router.post("", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
def create_task(
    payload: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Task:
    task = Task(
        title=payload.title,
        description=payload.description,
        status=payload.status,
        priority=payload.priority,
        due_date=payload.due_date,
        owner_id=current_user.id,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.get("", response_model=TaskPage)
def list_tasks(
    status_filter: Annotated[TaskStatus | None, Query(alias="status")] = None,
    priority: TaskPriority | None = None,
    search: str | None = None,
    due_before: date | None = None,
    sort_by: Literal["created_at", "due_date", "priority"] = "created_at",
    order: Literal["asc", "desc"] = "desc",
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 10,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TaskPage:
    filters = [Task.owner_id == current_user.id]
    if status_filter is not None:
        filters.append(Task.status == status_filter)
    if priority is not None:
        filters.append(Task.priority == priority)
    if search is not None:
        filters.append(Task.title.ilike(f"%{search}%"))
    if due_before is not None:
        filters.append(Task.due_date <= due_before)

    sort_column = {
        "created_at": Task.created_at,
        "due_date": Task.due_date,
        "priority": case(
            (Task.priority == TaskPriority.low, 1),
            (Task.priority == TaskPriority.medium, 2),
            (Task.priority == TaskPriority.high, 3),
        ),
    }[sort_by]
    sort_expression = sort_column.asc() if order == "asc" else sort_column.desc()
    id_expression = Task.id.asc() if order == "asc" else Task.id.desc()

    total = db.scalar(select(func.count()).select_from(Task).where(*filters)) or 0
    items = list(
        db.scalars(
            select(Task)
            .where(*filters)
            .order_by(sort_expression, id_expression)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    )
    return TaskPage(items=items, total=total, page=page, page_size=page_size)


@router.get("/{id}", response_model=TaskRead)
def get_task(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Task:
    return _get_own_task(db, id, current_user.id)


@router.patch("/{id}", response_model=TaskRead)
def update_task(
    id: int,
    payload: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Task:
    task = _get_own_task(db, id, current_user.id)
    changes = payload.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(task, field, value)
    if changes:
        task.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(task)
    return task


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    task = _get_own_task(db, id, current_user.id)
    db.delete(task)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
