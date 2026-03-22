from dataclasses import dataclass


@dataclass(frozen=True)
class AdminBootstrapInput:
    email: str
    full_name: str
    password: str
