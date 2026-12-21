from collections.abc import Iterable


class PermissionDerivations:
    """Everything derivable from get_permissions(); shared by local service and remote client."""

    def get_permissions(self, user_id: str) -> set[str]:
        raise NotImplementedError

    def has_permission(self, user_id: str, code: str) -> bool:
        return code in self.get_permissions(user_id)

    @staticmethod
    def module_permission(module_key: str) -> str:
        return f"{module_key}.access"

    def has_module_access(self, user_id: str, module_key: str) -> bool:
        return self.module_permission(module_key) in self.get_permissions(user_id)

    def filter_accessible_modules(self, user_id: str, module_keys: Iterable[str]) -> set[str]:
        perms = self.get_permissions(user_id)
        return {k for k in module_keys if self.module_permission(k) in perms}
