from datetime import datetime
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import delete, select, update

from app.api.dependencies import DB
from app.auth import CurrentAccount, check_origin
from app.core.responses import Success
from app.tables import students

router = APIRouter(prefix="/students", tags=["Students"], dependencies=[Depends(check_origin)])


class StudentInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=160)
    student_number: str = Field(default="", max_length=80)
    institution: str = Field(default="", max_length=200)
    program: str = Field(default="", max_length=160)


class Student(StudentInput):
    model_config = ConfigDict(extra="ignore")
    id: UUID
    created_at: datetime


@router.get("")
async def list_students(user: CurrentAccount, db: DB) -> Success[list[Student]]:
    query = (
        select(students)
        .where(students.c.owner_id == user.id)
        .order_by(students.c.name, students.c.id)
    )
    return Success(
        data=[Student.model_validate(row) for row in (await db.execute(query)).mappings()]
    )


@router.post("", status_code=201)
async def add_student(payload: StudentInput, user: CurrentAccount, db: DB) -> Success[Student]:
    query = (
        students.insert()
        .values(**payload.model_dump(), id=uuid4(), owner_id=user.id)
        .returning(*students.c)
    )
    row = (await db.execute(query)).mappings().one()
    await db.commit()
    return Success(data=Student.model_validate(row))


def owned(student_id: UUID, user_id: UUID):
    return (students.c.id == student_id) & (students.c.owner_id == user_id)


@router.get("/{student_id}")
async def get_student(student_id: UUID, user: CurrentAccount, db: DB) -> Success[Student]:
    row = (
        (await db.execute(select(students).where(owned(student_id, user.id))))
        .mappings()
        .one_or_none()
    )
    if row is None:
        raise HTTPException(404, "Student not found")
    return Success(data=Student.model_validate(row))


@router.put("/{student_id}")
async def edit_student(
    student_id: UUID, payload: StudentInput, user: CurrentAccount, db: DB
) -> Success[Student]:
    query = (
        update(students)
        .where(owned(student_id, user.id))
        .values(**payload.model_dump())
        .returning(*students.c)
    )
    row = (await db.execute(query)).mappings().one_or_none()
    if row is None:
        raise HTTPException(404, "Student not found")
    await db.commit()
    return Success(data=Student.model_validate(row))


@router.delete("/{student_id}")
async def remove_student(student_id: UUID, user: CurrentAccount, db: DB) -> Success[None]:
    query = delete(students).where(owned(student_id, user.id)).returning(students.c.id)
    if (await db.execute(query)).scalar_one_or_none() is None:
        raise HTTPException(404, "Student not found")
    await db.commit()
    return Success(data=None)
