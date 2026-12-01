from dataclasses import dataclass


@dataclass
class Result:
    ok: bool
    message: str
    log: str = ""