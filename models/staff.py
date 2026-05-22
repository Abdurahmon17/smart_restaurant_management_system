"""
models/staff.py
BitePlate — Staff hierarchy.
Demonstrates: Inheritance, Encapsulation, Strategy (permissions).
"""
from __future__ import annotations
from abc import ABC, abstractmethod
from enum import Enum, auto
from typing import Set


class Action(Enum):
    """All system actions that require permission checks."""
    VIEW_MENU         = auto()
    TAKE_ORDER        = auto()
    MODIFY_ORDER      = auto()
    CANCEL_ORDER      = auto()
    VIEW_KITCHEN      = auto()
    MANAGE_KITCHEN    = auto()
    VIEW_BILL         = auto()
    CLOSE_BILL        = auto()
    APPLY_DISCOUNT    = auto()
    VIEW_REPORTS      = auto()
    MANAGE_STAFF      = auto()
    OVERRIDE_PRICE    = auto()


# ────────────────────────────────────────────────────────────
# Permission Strategy (Behavioural — Strategy Pattern)
# ────────────────────────────────────────────────────────────
class PermissionStrategy(ABC):
    @abstractmethod
    def can_perform(self, action: Action) -> bool: ...

    @abstractmethod
    def role_name(self) -> str: ...


class WaiterPermissions(PermissionStrategy):
    _ALLOWED: Set[Action] = {
        Action.VIEW_MENU, Action.TAKE_ORDER,
        Action.MODIFY_ORDER, Action.VIEW_BILL,
    }

    def can_perform(self, action: Action) -> bool:
        return action in self._ALLOWED

    def role_name(self) -> str:
        return "Waiter"


class CashierPermissions(PermissionStrategy):
    _ALLOWED: Set[Action] = {
        Action.VIEW_MENU, Action.VIEW_BILL,
        Action.CLOSE_BILL, Action.APPLY_DISCOUNT,
    }

    def can_perform(self, action: Action) -> bool:
        return action in self._ALLOWED

    def role_name(self) -> str:
        return "Cashier"


class ChefPermissions(PermissionStrategy):
    _ALLOWED: Set[Action] = {
        Action.VIEW_MENU, Action.VIEW_KITCHEN,
        Action.MANAGE_KITCHEN, Action.CANCEL_ORDER,
    }

    def can_perform(self, action: Action) -> bool:
        return action in self._ALLOWED

    def role_name(self) -> str:
        return "Chef"


class ManagerPermissions(PermissionStrategy):
    def can_perform(self, action: Action) -> bool:
        return True   # Manager can do everything

    def role_name(self) -> str:
        return "Manager"


# ────────────────────────────────────────────────────────────
# Staff base class (Encapsulation + Abstraction)
# ────────────────────────────────────────────────────────────
class Staff:
    """
    Base Staff class — common attributes and behaviour.
    Subclasses extend this via Inheritance.
    """

    def __init__(self, staff_id: str, name: str,
                 permission_strategy: PermissionStrategy):
        self._staff_id = staff_id
        self._name = name
        self._clocked_in = False
        self._permissions = permission_strategy   # Composition

    # ── Properties ──────────────────────────────────────────
    @property
    def staff_id(self) -> str:
        return self._staff_id

    @property
    def name(self) -> str:
        return self._name

    @property
    def role(self) -> str:
        return self._permissions.role_name()

    @property
    def is_clocked_in(self) -> bool:
        return self._clocked_in

    # ── Shared behaviour ────────────────────────────────────
    def clock_in(self):
        self._clocked_in = True
        print(f"  ✔ {self._name} ({self.role}) clocked IN.")

    def clock_out(self):
        self._clocked_in = False
        print(f"  ✔ {self._name} ({self.role}) clocked OUT.")

    def can_perform(self, action: Action) -> bool:
        return self._permissions.can_perform(action)

    def require_permission(self, action: Action):
        """Raises PermissionError if the staff member lacks the required permission."""
        if not self.can_perform(action):
            raise PermissionError(
                f"❌ {self._name} ({self.role}) does not have permission "
                f"to perform: {action.name}"
            )

    def __repr__(self) -> str:
        return f"{self.role}({self._name!r}, ID={self._staff_id!r})"


# ────────────────────────────────────────────────────────────
# Concrete Staff subclasses (Generalisation)
# ────────────────────────────────────────────────────────────
class Waiter(Staff):
    def __init__(self, staff_id: str, name: str):
        super().__init__(staff_id, name, WaiterPermissions())
        self._assigned_tables: list = []

    def assign_table(self, table_number: int):
        if table_number not in self._assigned_tables:
            self._assigned_tables.append(table_number)

    def get_assigned_tables(self) -> list:
        return list(self._assigned_tables)


class Chef(Staff):
    def __init__(self, staff_id: str, name: str, station: str = "Hot"):
        super().__init__(staff_id, name, ChefPermissions())
        self._station = station   # "Hot", "Cold", "Dessert"

    @property
    def station(self) -> str:
        return self._station

    def start_preparation(self, order_id: str):
        print(f"  🍳 Chef {self._name} [{self._station} station] started: Order #{order_id}")

    def cancel_preparation(self, order_id: str):
        print(f"  ✖ Chef {self._name} [{self._station} station] cancelled: Order #{order_id}")


class Cashier(Staff):
    def __init__(self, staff_id: str, name: str):
        super().__init__(staff_id, name, CashierPermissions())


class Manager(Staff):
    def __init__(self, staff_id: str, name: str):
        super().__init__(staff_id, name, ManagerPermissions())

    def override_discount(self, new_pct: float) -> float:
        """Manager-only: override any discount percentage."""
        print(f"  🔑 Manager {self._name} applied override discount: {new_pct:.0f}%")
        return new_pct
