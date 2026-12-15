from dataclasses import dataclass


@dataclass
class User:
    user_id: int
    first_name: str
    last_name: str
    email: str
    password_hash: str
    role: str

    def __post_init__(self):
        self.email = self.email.strip().lower()

    def show_data(self):
        return f'{self.user_id} | {self.first_name} {self.last_name} | {self.email} | {self.role}'