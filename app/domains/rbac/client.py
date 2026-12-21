from app.core.remote import RemoteClient
from app.domains.rbac.derived import PermissionDerivations


class RemoteRbacClient(RemoteClient, PermissionDerivations):
    def get_permissions(self, user_id: str) -> set[str]:
        data = self.call("GET", f"/internal/v1/rbac/users/{user_id}/permissions")
        return set(data["permissions"])
