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

    def count_plant_members(self, plant_ids: list[str]) -> dict[str, int]:
        if not plant_ids:
            return {}
        return self.call("POST", "/internal/v1/rbac/plants/member-counts", json={"plant_ids": plant_ids})["counts"]

    def get_plant_access(self, plant_id: str) -> dict[str, list[str]]:
        return self.call("GET", f"/internal/v1/rbac/plants/{plant_id}/access")["access"]

    def get_user_access(self, user_ids: list[str]) -> dict[str, dict[str, list[str]]]:
        return self.call("POST", f"{_BASE}/access", json={"user_ids": user_ids})["access"]
