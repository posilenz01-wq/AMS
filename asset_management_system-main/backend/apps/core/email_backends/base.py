from abc import ABC, abstractmethod


class BaseEmailBackend(ABC):

    def __init__(self, config: dict):
        self.config = config
        self._validate()

    @classmethod
    @abstractmethod
    def required_keys(cls) -> list[str]: ...

    def _validate(self):
        missing = [k for k in self.required_keys() if not self.config.get(k)]
        if missing:
            raise ValueError(
                f"{self.__class__.__name__} config is missing required keys: {missing}"
            )

    @abstractmethod
    def send(
        self,
        to: str | list,
        subject: str,
        html_body: str,
        text_body: str = "",
        reply_to: str | None = None,
    ) -> bool: ...

    @abstractmethod
    def send_bulk(self, messages: list[dict]) -> list[bool]: ...
