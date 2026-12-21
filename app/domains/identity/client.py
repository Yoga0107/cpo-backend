from datetime import datetime

from app.core.remote import RemoteClient
from app.domains.identity.schemas import UserCreate, UserDTO

_BASE = "/internal/v1/identity/users"


class RemoteIdentityClient(RemoteClient):
    def get_user(self, user_id: str) -> UserDTO | None:
        data = self.call("GET", f"{_BASE}/{user_id}", allow_404=True)
        return UserDTO(**data) if data else None

    def find_by_login(self, identifier: str) -> UserDTO | None:
        data = self.call("GET", f"{_BASE}/lookup", params={"login": identifier}, allow_404=True)
        return UserDTO(**data) if data else None

    def create_user(self, data: UserCreate) -> UserDTO:
        return UserDTO(**self.call("POST", _BASE, json=data.model_dump()))

    def list_users(
        self, *, updated_since: datetime | None = None, after_id: str | None = None, limit: int = 100
    ) -> list[UserDTO]:
        params = {"limit": limit}
        if updated_since:
            params["updated_since"] = updated_since.isoformat()
        if after_id:
            params["after_id"] = after_id
        return [UserDTO(**u) for u in self.call("GET", _BASE, params=params)]
