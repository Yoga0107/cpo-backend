from typing import Protocol


class PasswordResetNotifier(Protocol):
    def send(self, *, email: str, token: str) -> None: ...


class NullNotifier:
    """TODO(decision): forgot-password operational flow (email/SMTP provider, reset link format).
    Never log the token."""

    def send(self, *, email: str, token: str) -> None:
        return None


_notifier: PasswordResetNotifier = NullNotifier()


def get_notifier() -> PasswordResetNotifier:
    return _notifier


def set_notifier(notifier: PasswordResetNotifier) -> None:
    global _notifier
    _notifier = notifier
