from collections.abc import Iterable


class PermissionDerivations:
    def get_permissions(self, user_id: str, plant_id: str | None = None) -> set[str]:
        raise NotImplementedError

    def get_user_plants(self, user_id: str) -> list[str]:
        raise NotImplementedError

    def has_permission(self, user_id: str, code: str, plant_id: str | None = None) -> bool:
        return code in self.get_permissions(user_id, plant_id)

    @staticmethod
    def module_permission(module_key: str) -> str:
        return f"{module_key}.access"

    def has_module_access(self, user_id: str, module_key: str, plant_id: str | None = None) -> bool:
        return self.module_permission(module_key) in self.get_permissions(user_id, plant_id)

    def filter_accessible_modules(
        self, user_id: str, module_keys: Iterable[str], plant_id: str | None = None
    ) -> set[str]:
        perms = self.get_permissions(user_id, plant_id)
        return {k for k in module_keys if self.module_permission(k) in perms}

    def is_member(self, user_id: str, plant_id: str) -> bool:
        return plant_id in self.get_user_plants(user_id)
