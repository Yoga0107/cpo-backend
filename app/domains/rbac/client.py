from app.core.remote import RemoteClient
from app.domains.rbac.derived import PermissionDerivations

_BASE = "/internal/v1/rbac/users"


class RemoteRbacClient(RemoteClient, PermissionDerivations):
    def get_permissions(self, user_id: str, plant_id: str | None = None) -> set[str]:
        params = {"plant_id": plant_id} if plant_id else None
        return set(self.call("GET", f"{_BASE}/{user_id}/permissions", params=params)["permissions"])

    def get_user_plants(self, user_id: str) -> list[str]:
        return list(self.call("GET", f"{_BASE}/{user_id}/plants")["plant_ids"])

    def set_user_plant_access(
        self, user_id: str, assignments: dict[str, list[str]], actor_id: str | None = None
    ) -> None:
        self.call("PUT", f"{_BASE}/{user_id}/plant-access",
                  json={"assignments": assignments, "actor_id": actor_id})

    def get_user_access(self, user_ids: list[str]) -> dict[str, dict[str, list[str]]]:
        return self.call("POST", f"{_BASE}/access", json={"user_ids": user_ids})["access"]
