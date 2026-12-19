from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Path
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import select
from sqlalchemy.orm import Session

from .auth import Database, current_user
from .db import Resource, ResourcePermission, User

router = APIRouter(prefix="/api/resources")
ResourceId = Annotated[int, Path(ge=1, le=2147483647)]
CurrentUser = Annotated[User, Depends(current_user)]
Permission = Literal["can_read", "can_update", "can_delete"]


class ResourceData(BaseModel):
    content: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class PermissionData(BaseModel):
    login: str = Field(min_length=3, max_length=32)
    can_read: bool = False
    can_update: bool = False
    can_delete: bool = False


def checked_resource(
    db: Session,
    resource_id: int,
    user: User,
    permission: Permission | None,
) -> Resource:
    # Изменения ресурса и его прав выполняются под одной блокировкой.
    resource = db.get(Resource, resource_id, with_for_update=permission != "can_read")
    if resource is None:
        raise HTTPException(404, "Ресурс не найден")
    if resource.owner_id == user.id:
        return resource
    if permission is None:
        raise HTTPException(403, "Права может выдавать только владелец")
    grant = db.get(ResourcePermission, (resource_id, user.id))
    if grant is None or not getattr(grant, permission):
        raise HTTPException(403, "Доступ запрещён")
    return resource


@router.post("", status_code=201)
def create_resource(data: ResourceData, user: CurrentUser, db: Database) -> dict[str, int]:
    resource = Resource(owner_id=user.id, content=data.content)
    db.add(resource)
    db.flush()
    resource_id = resource.id
    db.commit()
    return {"id": resource_id}


@router.get("/{resource_id}")
def read_resource(resource_id: ResourceId, user: CurrentUser, db: Database) -> dict[str, str]:
    resource = checked_resource(db, resource_id, user, "can_read")
    return {"content": resource.content}


@router.put("/{resource_id}")
def update_resource(
    resource_id: ResourceId, data: ResourceData, user: CurrentUser, db: Database
) -> dict[str, str]:
    resource = checked_resource(db, resource_id, user, "can_update")
    resource.content = data.content
    db.commit()
    return {"message": "Ресурс изменён"}


@router.delete("/{resource_id}")
def delete_resource(resource_id: ResourceId, user: CurrentUser, db: Database) -> dict[str, str]:
    db.delete(checked_resource(db, resource_id, user, "can_delete"))
    db.commit()
    return {"message": "Ресурс удалён"}


@router.put("/{resource_id}/permissions")
def set_permissions(
    resource_id: ResourceId, data: PermissionData, user: CurrentUser, db: Database
) -> dict[str, str]:
    checked_resource(db, resource_id, user, None)
    recipient = db.scalar(select(User).where(User.login == data.login))
    if recipient is None:
        raise HTTPException(404, "Пользователь не найден")
    if recipient.id == user.id:
        raise HTTPException(422, "У владельца уже есть все права")

    grant = db.get(ResourcePermission, (resource_id, recipient.id))
    if not any((data.can_read, data.can_update, data.can_delete)):
        if grant is not None:
            db.delete(grant)
        message = "Права отозваны"
    else:
        if grant is None:
            grant = ResourcePermission(resource_id=resource_id, user_id=recipient.id)
            db.add(grant)
        grant.can_read = data.can_read
        grant.can_update = data.can_update
        grant.can_delete = data.can_delete
        message = "Права сохранены"
    db.commit()
    return {"message": message}
