"""Custom exercises and custom Lift presets (#55), and the Template that knows a user's exercises.

A custom exercise is a name and a kind: ``barbell`` (bar and plates, the sets of bench press) or
``bodyweight`` (added weight over bodyweight, the sets of the weighted pull-up). A custom Lift preset is a
name and 1 to 10 exercises, built-in or custom. Saved Blocks are snapshots, so renaming or deleting an
exercise leaves them as they are.
"""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from ..core import LIFT_PRESETS, MAX_STRENGTH, Template
from .auth import SessionDep, UserDep
from .models import CustomLiftPreset, Exercise, OneRmEntry
from .schemas import MAX_EXERCISE_NAME

ExerciseKind = Literal["barbell", "bodyweight"]
MAX_EXERCISES = 100
MAX_PRESETS = 50
MAX_PRESET_NAME = 40
MAX_PRESET_EXERCISES = 10
CUSTOM_PRESET_KEY = "custom"
"""The New Block screen's own 'Custom' choice; no preset may take its name."""

BUILTIN_LIFT_KEYS = frozenset(name.casefold() for name in MAX_STRENGTH.lifts)
BUILTIN_PRESET_KEYS = frozenset(
    {p.name.casefold() for p in LIFT_PRESETS} | {p.key.casefold() for p in LIFT_PRESETS} | {CUSTOM_PRESET_KEY}
)


def name_key(name: str) -> str:
    """What makes two names the same: case and spacing don't count."""
    return " ".join(name.split()).casefold()


def _clean_name(name: str, what: str) -> str:
    name = " ".join(name.split())
    if not name:
        raise ValueError(f"Give the {what} a name")
    return name


class ExerciseIn(BaseModel):
    name: str = Field(min_length=1, max_length=MAX_EXERCISE_NAME)
    kind: ExerciseKind = Field(description="barbell: bar and plates. bodyweight: added weight over bodyweight")

    @model_validator(mode="after")
    def _check(self) -> ExerciseIn:
        self.name = _clean_name(self.name, "exercise")
        if name_key(self.name) in BUILTIN_LIFT_KEYS:
            raise ValueError(f"{self.name!r} is a built-in lift")
        return self


class ExerciseOut(BaseModel):
    id: int
    name: str
    kind: ExerciseKind


class LiftPresetIn(BaseModel):
    name: str = Field(min_length=1, max_length=MAX_PRESET_NAME)
    exercises: list[Annotated[str, Field(max_length=MAX_EXERCISE_NAME)]] = Field(
        min_length=1, max_length=MAX_PRESET_EXERCISES, description="In order"
    )

    @model_validator(mode="after")
    def _check(self) -> LiftPresetIn:
        self.name = _clean_name(self.name, "preset")
        if name_key(self.name) in BUILTIN_PRESET_KEYS:
            raise ValueError(f"{self.name!r} is a built-in preset")
        keys = [name_key(e) for e in self.exercises]
        if len(set(keys)) != len(keys):
            raise ValueError("Each exercise can be in a preset once")
        return self

    def canonical(self, template: Template) -> list[str]:
        """The exercises with their names as the Template spells them; ValueError for one it lacks."""
        names = {name_key(name): name for name in template.lifts}
        missing = [e for e in self.exercises if name_key(e) not in names]
        if missing:
            raise ValueError(f"Unknown lift {missing[0]!r}")
        return [names[name_key(e)] for e in self.exercises]


class LiftPresetOut(BaseModel):
    id: int
    key: str = Field(description="The preset's key in /lifts")
    name: str
    exercises: list[str]


def user_exercises(session: Session, user_id: int) -> list[Exercise]:
    return list(session.scalars(select(Exercise).where(Exercise.user_id == user_id).order_by(Exercise.id)))


def user_presets(session: Session, user_id: int) -> list[CustomLiftPreset]:
    query = select(CustomLiftPreset).where(CustomLiftPreset.user_id == user_id).order_by(CustomLiftPreset.id)
    return list(session.scalars(query))


def user_template(session: Session, user_id: int) -> Template:
    """Max Strength plus the user's custom exercises."""
    return MAX_STRENGTH.with_exercises({e.name: e.kind for e in user_exercises(session, user_id)})


def _template(session: SessionDep, user: UserDep) -> Template:
    return user_template(session, user.id)


TemplateDep = Annotated[Template, Depends(_template)]


def preset_key(preset: CustomLiftPreset) -> str:
    return f"custom-{preset.id}"


def exercise_out(exercise: Exercise) -> ExerciseOut:
    return ExerciseOut.model_validate(exercise, from_attributes=True)


def preset_out(preset: CustomLiftPreset) -> LiftPresetOut:
    return LiftPresetOut(id=preset.id, key=preset_key(preset), name=preset.name, exercises=list(preset.exercises))


def _unprocessable(message: str) -> HTTPException:
    return HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, message)


def _conflict(message: str) -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, message)


# ---------------------------------------------------------------- exercises

router = APIRouter(tags=["exercises"])


@router.get("/exercises", operation_id="listExercises")
def list_exercises(session: SessionDep, user: UserDep) -> list[ExerciseOut]:
    """Your custom exercises, oldest first."""
    return [exercise_out(e) for e in user_exercises(session, user.id)]


@router.post("/exercises", operation_id="createExercise", status_code=status.HTTP_201_CREATED)
def create_exercise(body: ExerciseIn, session: SessionDep, user: UserDep) -> ExerciseOut:
    if len(user_exercises(session, user.id)) >= MAX_EXERCISES:
        raise _conflict(f"You can have at most {MAX_EXERCISES} exercises")
    _check_unique_exercise(session, user.id, body.name)
    exercise = Exercise(user_id=user.id, name=body.name, name_key=name_key(body.name), kind=body.kind)
    session.add(exercise)
    session.commit()
    return exercise_out(exercise)


@router.put("/exercises/{exercise_id}", operation_id="updateExercise")
def update_exercise(exercise_id: int, body: ExerciseIn, session: SessionDep, user: UserDep) -> ExerciseOut:
    """Rename an exercise or change its kind. Presets and 1RM history follow a new name; saved Blocks keep theirs."""
    exercise = _owned_exercise(session, user.id, exercise_id)
    _check_unique_exercise(session, user.id, body.name, exclude=exercise.id)
    old = exercise.name
    if body.name != old:
        for preset in user_presets(session, user.id):
            if old in preset.exercises:
                preset.exercises = [body.name if e == old else e for e in preset.exercises]
        session.execute(
            update(OneRmEntry)
            .where(OneRmEntry.user_id == user.id, OneRmEntry.exercise == old)
            .values(exercise=body.name)
        )
    exercise.name, exercise.name_key, exercise.kind = body.name, name_key(body.name), body.kind
    session.commit()
    return exercise_out(exercise)


@router.delete("/exercises/{exercise_id}", operation_id="deleteExercise", status_code=status.HTTP_204_NO_CONTENT)
def delete_exercise(exercise_id: int, session: SessionDep, user: UserDep) -> Response:
    """Delete an exercise no preset uses. Saved Blocks and 1RM history keep it by name."""
    exercise = _owned_exercise(session, user.id, exercise_id)
    using = [p.name for p in user_presets(session, user.id) if exercise.name in p.exercises]
    if using:
        raise _conflict(
            f"{exercise.name!r} is in the preset {', '.join(repr(n) for n in using)}; remove it there first"
        )
    session.delete(exercise)
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _owned_exercise(session: Session, user_id: int, exercise_id: int) -> Exercise:
    exercise = session.get(Exercise, exercise_id)
    if exercise is None or exercise.user_id != user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Exercise not found")
    return exercise


def _check_unique_exercise(session: Session, user_id: int, name: str, exclude: int | None = None) -> None:
    query = select(Exercise).where(Exercise.user_id == user_id, Exercise.name_key == name_key(name))
    existing = session.scalars(query).first()
    if existing is not None and existing.id != exclude:
        raise _conflict(f"You already have an exercise named {existing.name!r}")


# ---------------------------------------------------------------- lift presets


@router.get("/lift-presets", operation_id="listLiftPresets")
def list_presets(session: SessionDep, user: UserDep) -> list[LiftPresetOut]:
    """Your custom Lift presets, oldest first."""
    return [preset_out(p) for p in user_presets(session, user.id)]


@router.post("/lift-presets", operation_id="createLiftPreset", status_code=status.HTTP_201_CREATED)
def create_preset(body: LiftPresetIn, session: SessionDep, user: UserDep, template: TemplateDep) -> LiftPresetOut:
    if len(user_presets(session, user.id)) >= MAX_PRESETS:
        raise _conflict(f"You can have at most {MAX_PRESETS} presets")
    exercises = _canonical(body, template)
    _check_unique_preset(session, user.id, body.name)
    preset = CustomLiftPreset(user_id=user.id, name=body.name, name_key=name_key(body.name), exercises=exercises)
    session.add(preset)
    session.commit()
    return preset_out(preset)


@router.put("/lift-presets/{preset_id}", operation_id="updateLiftPreset")
def update_preset(
    preset_id: int, body: LiftPresetIn, session: SessionDep, user: UserDep, template: TemplateDep
) -> LiftPresetOut:
    preset = _owned_preset(session, user.id, preset_id)
    exercises = _canonical(body, template)
    _check_unique_preset(session, user.id, body.name, exclude=preset.id)
    preset.name, preset.name_key, preset.exercises = body.name, name_key(body.name), exercises
    session.commit()
    return preset_out(preset)


@router.delete("/lift-presets/{preset_id}", operation_id="deleteLiftPreset", status_code=status.HTTP_204_NO_CONTENT)
def delete_preset(preset_id: int, session: SessionDep, user: UserDep) -> Response:
    session.delete(_owned_preset(session, user.id, preset_id))
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _canonical(body: LiftPresetIn, template: Template) -> list[str]:
    try:
        return body.canonical(template)
    except ValueError as err:
        raise _unprocessable(str(err)) from err


def _owned_preset(session: Session, user_id: int, preset_id: int) -> CustomLiftPreset:
    preset = session.get(CustomLiftPreset, preset_id)
    if preset is None or preset.user_id != user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Preset not found")
    return preset


def _check_unique_preset(session: Session, user_id: int, name: str, exclude: int | None = None) -> None:
    query = select(CustomLiftPreset).where(
        CustomLiftPreset.user_id == user_id, CustomLiftPreset.name_key == name_key(name)
    )
    existing = session.scalars(query).first()
    if existing is not None and existing.id != exclude:
        raise _conflict(f"You already have a preset named {existing.name!r}")
