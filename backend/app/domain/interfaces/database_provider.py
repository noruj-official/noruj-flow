from abc import ABC, abstractmethod


class DatabaseProvider(ABC):
    @abstractmethod
    def test_connection(self) -> tuple[bool, str]:
        raise NotImplementedError
