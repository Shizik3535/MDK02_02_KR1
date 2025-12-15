from dataclasses import dataclass


@dataclass
class UserDTO:
    id: int
    username: str
    first_name: str
    last_name: str
    patronymic: str
    phone: str
    role_id: int
    role_name: str

