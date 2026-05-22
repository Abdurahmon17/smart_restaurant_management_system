"""
models/table_order.py
BitePlate — Table (State pattern), Order, OrderItem, Bill (Facade + Singleton-adjacent).
"""
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from typing import List, Optional
import uuid

from models.menu import MenuItem


# ────────────────────────────────────────────────────────────
# State Pattern — Table Lifecycle
# ────────────────────────────────────────────────────────────
class TableState(ABC):
    """Abstract state — each state defines allowed transitions."""

    @abstractmethod
    def state_name(self) -> str: ...

    def seat_customer(self, table: "Table"):
        print(f"  ⚠ Cannot seat customer: table is {self.state_name()}.")

    def make_reservation(self, table: "Table"):
        print(f"  ⚠ Cannot reserve: table is {self.state_name()}.")

    def place_order(self, table: "Table"):
        print(f"  ⚠ Cannot place order: table is {self.state_name()}.")

    def request_bill(self, table: "Table"):
        print(f"  ⚠ Cannot request bill: table is {self.state_name()}.")

    def clear_table(self, table: "Table"):
        print(f"  ⚠ Cannot clear: table is {self.state_name()}.")


class FreeState(TableState):
    def state_name(self) -> str: return "Free"

    def seat_customer(self, table: "Table"):
        table._set_state(OccupiedState())
        print(f"  ✔ Table {table.table_number} is now Occupied.")

    def make_reservation(self, table: "Table"):
        table._set_state(ReservedState())
        print(f"  ✔ Table {table.table_number} is now Reserved.")


class ReservedState(TableState):
    def state_name(self) -> str: return "Reserved"

    def seat_customer(self, table: "Table"):
        table._set_state(OccupiedState())
        print(f"  ✔ Table {table.table_number}: reservation honoured → Occupied.")

    def clear_table(self, table: "Table"):
        table._set_state(FreeState())
        print(f"  ✔ Table {table.table_number}: reservation cancelled → Free.")


class OccupiedState(TableState):
    def state_name(self) -> str: return "Occupied"

    def place_order(self, table: "Table"):
        print(f"  ✔ Order can be placed at Table {table.table_number}.")

    def request_bill(self, table: "Table"):
        table._set_state(AwaitingBillState())
        print(f"  ✔ Table {table.table_number} is Awaiting Bill.")


class AwaitingBillState(TableState):
    def state_name(self) -> str: return "Awaiting Bill"

    def clear_table(self, table: "Table"):
        table._set_state(ClearedState())
        print(f"  ✔ Table {table.table_number} Cleared (bill settled).")


class ClearedState(TableState):
    def state_name(self) -> str: return "Cleared"

    def clear_table(self, table: "Table"):
        table._set_state(FreeState())
        print(f"  ✔ Table {table.table_number} reset to Free.")


# ────────────────────────────────────────────────────────────
# Table (holds Orders via Aggregation)
# ────────────────────────────────────────────────────────────
class Table:
    """
    Table manages its lifecycle via the State pattern.
    Aggregates Order objects (Orders can exist without the Table).
    """

    def __init__(self, table_number: int, capacity: int = 4):
        self._table_number = table_number
        self._capacity = capacity
        self._state: TableState = FreeState()
        self._orders: List["Order"] = []         # Aggregation
        self._current_waiter: Optional[str] = None

    @property
    def table_number(self) -> int:
        return self._table_number

    @property
    def capacity(self) -> int:
        return self._capacity

    @property
    def status(self) -> str:
        return self._state.state_name()

    def _set_state(self, state: TableState):
        self._state = state

    # Delegate state transitions to the state object
    def seat_customer(self): self._state.seat_customer(self)
    def make_reservation(self): self._state.make_reservation(self)
    def place_order(self): self._state.place_order(self)
    def request_bill(self): self._state.request_bill(self)
    def clear_table(self): self._state.clear_table(self)

    def add_order(self, order: "Order"):
        self._orders.append(order)

    def get_orders(self) -> List["Order"]:
        return list(self._orders)

    def assign_waiter(self, staff_id: str):
        self._current_waiter = staff_id

    @property
    def assigned_waiter(self) -> Optional[str]:
        return self._current_waiter

    def __repr__(self):
        return f"Table({self._table_number}, cap={self._capacity}, status={self.status})"


# ────────────────────────────────────────────────────────────
# OrderItem (Composition inside Order)
# ────────────────────────────────────────────────────────────
@dataclass
class OrderItem:
    """
    Represents one line of an order.
    Composition: OrderItem cannot exist outside an Order.
    """
    menu_item: MenuItem
    quantity: int = 1
    notes: str = ""

    @property
    def line_total(self) -> float:
        return round(self.menu_item.get_net_price() * self.quantity, 2)

    def __repr__(self):
        return f"OrderItem({self.menu_item.name!r} x{self.quantity})"


# ────────────────────────────────────────────────────────────
# Order Status
# ────────────────────────────────────────────────────────────
class OrderStatus(Enum):
    PENDING    = "Pending"
    SENT       = "Sent to Kitchen"
    PREPARING  = "Preparing"
    READY      = "Ready"
    SERVED     = "Served"
    CANCELLED  = "Cancelled"


# ────────────────────────────────────────────────────────────
# Order
# ────────────────────────────────────────────────────────────
class Order:
    """
    Represents a customer order.
    Demonstrates: Constructors, Composition (OrderItems),
    Observer Subject (order status changes notify observers).
    """

    def __init__(self, table_number: int, waiter_id: str):
        # Constructor auto-initialises all required fields
        self._order_id: str = str(uuid.uuid4())[:8].upper()
        self._table_number = table_number
        self._waiter_id = waiter_id
        self._items: List[OrderItem] = []          # Composition
        self._status: OrderStatus = OrderStatus.PENDING
        self._timestamp: datetime = datetime.now()
        self._observers: list = []                  # Observer pattern

    # ── Properties ──────────────────────────────────────────
    @property
    def order_id(self) -> str:
        return self._order_id

    @property
    def table_number(self) -> int:
        return self._table_number

    @property
    def waiter_id(self) -> str:
        return self._waiter_id

    @property
    def status(self) -> OrderStatus:
        return self._status

    @property
    def timestamp(self) -> datetime:
        return self._timestamp

    @property
    def items(self) -> List[OrderItem]:
        return list(self._items)

    # ── Observer registration ────────────────────────────────
    def add_observer(self, observer):
        self._observers.append(observer)

    def _notify_observers(self):
        for obs in self._observers:
            obs.update(self)

    # ── Order management ─────────────────────────────────────
    def add_item(self, menu_item: MenuItem, quantity: int = 1, notes: str = ""):
        if self._status != OrderStatus.PENDING:
            raise ValueError(f"Cannot add items: order is {self._status.value}.")
        self._items.append(OrderItem(menu_item, quantity, notes))

    def remove_item(self, index: int):
        if self._status != OrderStatus.PENDING:
            raise ValueError(f"Cannot remove items: order is {self._status.value}.")
        if 0 <= index < len(self._items):
            removed = self._items.pop(index)
            print(f"  ✔ Removed: {removed.menu_item.name}")
        else:
            raise IndexError("Invalid item index.")

    def set_status(self, new_status: OrderStatus):
        old = self._status
        self._status = new_status
        self._notify_observers()
        print(f"  📋 Order #{self._order_id}: {old.value} → {new_status.value}")

    def get_subtotal(self) -> float:
        return round(sum(item.line_total for item in self._items), 2)

    def has_allergens(self) -> List[str]:
        allergens = []
        for oi in self._items:
            for a in oi.menu_item.allergens:
                if a not in allergens:
                    allergens.append(a)
        return allergens

    def display(self):
        print(f"\n  ┌─ Order #{self._order_id} | Table {self._table_number} "
              f"| Waiter: {self._waiter_id} | {self._status.value}")
        print(f"  │  Time: {self._timestamp.strftime('%H:%M:%S')}")
        for i, item in enumerate(self._items):
            print(f"  │  {i+1}. {item.menu_item.name:<28} x{item.quantity}"
                  f"  £{item.line_total:.2f}"
                  + (f"  ({item.notes})" if item.notes else ""))
        allergens = self.has_allergens()
        if allergens:
            print(f"  │  ⚠ Allergens: {', '.join(allergens)}")
        print(f"  └─ Subtotal: £{self.get_subtotal():.2f}")

    def __repr__(self):
        return f"Order(#{self._order_id}, table={self._table_number}, {self._status.value})"


# ────────────────────────────────────────────────────────────
# BillLineItem (Composition inside Bill)
# ────────────────────────────────────────────────────────────
@dataclass
class BillLineItem:
    """
    One line on the bill.
    Composition: BillLineItem has no meaning without a Bill.
    """
    description: str
    amount: float
    is_discount: bool = False


# ────────────────────────────────────────────────────────────
# Bill (Facade Pattern — hides billing complexity)
# ────────────────────────────────────────────────────────────
class Bill:
    """
    Facade Pattern: exposes a simple interface over complex
    tax calculation, tip handling, and split-bill logic.
    Composed of BillLineItems (Composition).
    """
    TAX_RATE = 0.20

    def __init__(self, order: Order):
        self._bill_id = str(uuid.uuid4())[:8].upper()
        self._order = order
        self._line_items: List[BillLineItem] = []   # Composition
        self._tip: float = 0.0
        self._discount_pct: float = 0.0
        self._is_closed = False
        self._build_from_order()

    def _build_from_order(self):
        for oi in self._order.items:
            self._line_items.append(BillLineItem(
                description=f"{oi.menu_item.name} x{oi.quantity}",
                amount=oi.line_total
            ))

    @property
    def bill_id(self) -> str:
        return self._bill_id

    def apply_discount(self, pct: float):
        if self._is_closed:
            raise ValueError("Bill is already closed.")
        self._discount_pct = pct
        discount_amount = round(self._order.get_subtotal() * pct / 100, 2)
        # Remove old discount line if any
        self._line_items = [li for li in self._line_items if not li.is_discount]
        self._line_items.append(BillLineItem(
            description=f"Discount ({pct:.0f}%)",
            amount=-discount_amount,
            is_discount=True
        ))

    def add_tip(self, tip: float):
        self._tip = max(0.0, tip)

    def get_subtotal(self) -> float:
        return round(sum(li.amount for li in self._line_items), 2)

    def get_tax(self) -> float:
        return round(self.get_subtotal() * self.TAX_RATE, 2)

    def get_total(self) -> float:
        return round(self.get_subtotal() + self.get_tax() + self._tip, 2)

    def split(self, num_guests: int) -> float:
        if num_guests <= 0:
            raise ValueError("Number of guests must be > 0.")
        return round(self.get_total() / num_guests, 2)

    def close(self):
        self._is_closed = True

    def print_receipt(self) -> str:
        """Implements Printable behaviour."""
        lines = [
            "=" * 44,
            f"  BitePlate Restaurant — Receipt #{self._bill_id}",
            f"  Order #{self._order.order_id} | Table {self._order.table_number}",
            f"  {datetime.now().strftime('%d %b %Y, %H:%M')}",
            "-" * 44,
        ]
        for li in self._line_items:
            prefix = "  " if not li.is_discount else "  "
            lines.append(f"{prefix}{li.description:<32} £{li.amount:>6.2f}")
        lines += [
            "-" * 44,
            f"  {'Subtotal':<32} £{self.get_subtotal():>6.2f}",
            f"  {'VAT (20%)':<32} £{self.get_tax():>6.2f}",
        ]
        if self._tip > 0:
            lines.append(f"  {'Tip':<32} £{self._tip:>6.2f}")
        lines += [
            "=" * 44,
            f"  {'TOTAL':<32} £{self.get_total():>6.2f}",
            "=" * 44,
        ]
        return "\n".join(lines)

    def __repr__(self):
        return f"Bill(#{self._bill_id}, total=£{self.get_total():.2f})"
