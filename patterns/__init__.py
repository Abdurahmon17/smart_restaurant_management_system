"""
patterns/__init__.py — all design patterns for BitePlate.

Patterns implemented:
  1. Command    (Behavioural) — Kitchen Action Queue
  2. Singleton  (Creational)  — Order History Log
  3. Strategy   (Behavioural) — Pricing / Discount Engine
  4. Observer   (Behavioural) — Order Status Notifications
"""

# ═══════════════════════════════════════════════════════════════════════
# 1. COMMAND PATTERN — Kitchen Action Queue
# ═══════════════════════════════════════════════════════════════════════
from __future__ import annotations
from abc import ABC, abstractmethod
from collections import deque
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
import threading

from models.table_order import Order, OrderStatus


# ── Command Interface ────────────────────────────────────────────────
class ICommand(ABC):
    """Command interface: every kitchen action must implement execute() and undo()."""

    @abstractmethod
    def execute(self) -> None: ...

    @abstractmethod
    def undo(self) -> None: ...

    @abstractmethod
    def description(self) -> str: ...


# ── Concrete Commands ────────────────────────────────────────────────
class PrepareOrderCommand(ICommand):
    """Encapsulates the 'start preparing an order' action."""

    def __init__(self, order: Order, chef):
        self._order = order
        self._chef = chef
        self._prev_status = order.status

    def execute(self) -> None:
        self._prev_status = self._order.status
        self._order.set_status(OrderStatus.PREPARING)
        self._chef.start_preparation(self._order.order_id)

    def undo(self) -> None:
        self._order.set_status(self._prev_status)
        self._chef.cancel_preparation(self._order.order_id)
        print(f"  ↩ PrepareOrderCommand UNDONE for Order #{self._order.order_id}")

    def description(self) -> str:
        return f"Prepare Order #{self._order.order_id} (Table {self._order.table_number})"


class CancelOrderCommand(ICommand):
    """Encapsulates the 'cancel an order' action."""

    def __init__(self, order: Order):
        self._order = order
        self._prev_status = order.status

    def execute(self) -> None:
        self._prev_status = self._order.status
        self._order.set_status(OrderStatus.CANCELLED)
        print(f"  ✖ Order #{self._order.order_id} CANCELLED.")

    def undo(self) -> None:
        self._order.set_status(self._prev_status)
        print(f"  ↩ CancelOrderCommand UNDONE — Order #{self._order.order_id} restored.")

    def description(self) -> str:
        return f"Cancel Order #{self._order.order_id}"


class MarkReadyCommand(ICommand):
    """Marks an order as ready to serve."""

    def __init__(self, order: Order):
        self._order = order
        self._prev_status = order.status

    def execute(self) -> None:
        self._prev_status = self._order.status
        self._order.set_status(OrderStatus.READY)
        print(f"  ✅ Order #{self._order.order_id} is READY to serve.")

    def undo(self) -> None:
        self._order.set_status(self._prev_status)
        print(f"  ↩ MarkReadyCommand UNDONE for Order #{self._order.order_id}")

    def description(self) -> str:
        return f"Mark Ready Order #{self._order.order_id}"


# ── Invoker: KitchenQueue ────────────────────────────────────────────
class KitchenQueue:
    """
    Invoker in the Command pattern.
    Maintains a queue of pending commands and a history stack for undo.
    Uses a generic Stack[ICommand] — demonstrates Generics.
    """

    def __init__(self):
        self._pending: deque[ICommand] = deque()    # Generic typed collection
        self._history: List[ICommand] = []           # Stack for undo

    def enqueue(self, command: ICommand) -> None:
        self._pending.append(command)
        print(f"  📥 Queued: {command.description()}")

    def process_next(self) -> Optional[ICommand]:
        if not self._pending:
            print("  ⚠ Kitchen queue is empty.")
            return None
        cmd = self._pending.popleft()
        cmd.execute()
        self._history.append(cmd)
        return cmd

    def process_all(self) -> int:
        count = 0
        while self._pending:
            self.process_next()
            count += 1
        return count

    def undo_last(self) -> bool:
        if not self._history:
            print("  ⚠ Nothing to undo.")
            return False
        cmd = self._history.pop()
        cmd.undo()
        return True

    def queue_size(self) -> int:
        return len(self._pending)

    def history_size(self) -> int:
        return len(self._history)

    def show_queue(self):
        if not self._pending:
            print("  (Kitchen queue is empty)")
            return
        print(f"  Kitchen Queue ({len(self._pending)} items):")
        for i, cmd in enumerate(self._pending, 1):
            print(f"    {i}. {cmd.description()}")

    def show_history(self):
        if not self._history:
            print("  (No command history)")
            return
        print(f"  Command History ({len(self._history)} items):")
        for i, cmd in enumerate(self._history, 1):
            print(f"    {i}. {cmd.description()}")


# ═══════════════════════════════════════════════════════════════════════
# 2. SINGLETON PATTERN — Order History Log
# ═══════════════════════════════════════════════════════════════════════
class OrderHistoryLog:
    """
    Singleton Pattern: guarantees exactly one globally accessible log.
    Thread-safe using a lock (addresses the testability trade-off).

    Iterator behaviour provided via get_iterator() method.
    """
    _instance: Optional["OrderHistoryLog"] = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._records: List[Dict[str, Any]] = []
        return cls._instance

    @classmethod
    def get_instance(cls) -> "OrderHistoryLog":
        return cls()

    @classmethod
    def reset_for_testing(cls):
        """Test utility — resets singleton (not for production use)."""
        with cls._lock:
            cls._instance = None

    def add_entry(self, order: Order, total: float, strategy_name: str = "Standard"):
        record = {
            "order_id":     order.order_id,
            "table_number": order.table_number,
            "waiter_id":    order.waiter_id,
            "items":        [(oi.menu_item.name, oi.quantity) for oi in order.items],
            "total":        total,
            "timestamp":    order.timestamp,
            "strategy":     strategy_name,
            "allergens":    order.has_allergens(),
        }
        self._records.append(record)

    # ── Iterator / Query methods ────────────────────────────
    def get_all(self) -> List[Dict]:
        return list(self._records)

    def get_by_table(self, table_number: int) -> List[Dict]:
        return [r for r in self._records if r["table_number"] == table_number]

    def get_by_date_range(self, start: datetime, end: datetime) -> List[Dict]:
        return [r for r in self._records if start <= r["timestamp"] <= end]

    def get_top_items(self, n: int = 10) -> List[tuple]:
        """Returns top-n most ordered items as (name, count) tuples."""
        counts: Dict[str, int] = {}
        for record in self._records:
            for name, qty in record["items"]:
                counts[name] = counts.get(name, 0) + qty
        sorted_items = sorted(counts.items(), key=lambda x: x[1], reverse=True)
        return sorted_items[:n]

    def get_total_revenue(self) -> float:
        return round(sum(r["total"] for r in self._records), 2)

    def get_average_spend(self) -> float:
        if not self._records:
            return 0.0
        return round(self.get_total_revenue() / len(self._records), 2)

    def get_today_orders(self) -> List[Dict]:
        today = datetime.now().date()
        return [r for r in self._records if r["timestamp"].date() == today]

    def count(self) -> int:
        return len(self._records)

    def show_summary(self):
        print(f"\n  ┌─ Order History Log — {self.count()} records")
        print(f"  │  Total Revenue:   £{self.get_total_revenue():.2f}")
        print(f"  │  Average Spend:   £{self.get_average_spend():.2f}")
        top = self.get_top_items(3)
        if top:
            print(f"  │  Top Items:")
            for name, count in top:
                print(f"  │    • {name}: {count} orders")
        print(f"  └─")


# ═══════════════════════════════════════════════════════════════════════
# 3. STRATEGY PATTERN — Pricing / Discount Engine
# ═══════════════════════════════════════════════════════════════════════
class PricingStrategy(ABC):
    """Strategy interface — every pricing mode implements this."""

    @abstractmethod
    def calculate_total(self, subtotal: float) -> float: ...

    @abstractmethod
    def strategy_name(self) -> str: ...

    @abstractmethod
    def description(self) -> str: ...


class StandardPricing(PricingStrategy):
    def calculate_total(self, subtotal: float) -> float:
        return round(subtotal, 2)

    def strategy_name(self) -> str:
        return "Standard"

    def description(self) -> str:
        return "Full price — no discount applied."


class HappyHourPricing(PricingStrategy):
    DISCOUNT = 0.20

    def calculate_total(self, subtotal: float) -> float:
        return round(subtotal * (1 - self.DISCOUNT), 2)

    def strategy_name(self) -> str:
        return "Happy Hour"

    def description(self) -> str:
        return "20% off all items (15:00–17:00)."


class LoyaltyCardPricing(PricingStrategy):
    DISCOUNT = 0.10

    def calculate_total(self, subtotal: float) -> float:
        # 10% off; free drink represented as flat £3.50 credit
        return round(subtotal * (1 - self.DISCOUNT) - 3.50, 2)

    def strategy_name(self) -> str:
        return "Loyalty Card"

    def description(self) -> str:
        return "10% off + free drink (£3.50 credit)."


class WeekendSurchargePricing(PricingStrategy):
    SURCHARGE = 0.15

    def calculate_total(self, subtotal: float) -> float:
        return round(subtotal * (1 + self.SURCHARGE), 2)

    def strategy_name(self) -> str:
        return "Weekend Surcharge"

    def description(self) -> str:
        return "15% surcharge applied (Saturday evenings)."


class GroupDiscountPricing(PricingStrategy):
    """10% group discount for parties of 8 or more."""
    DISCOUNT = 0.10

    def calculate_total(self, subtotal: float) -> float:
        return round(subtotal * (1 - self.DISCOUNT), 2)

    def strategy_name(self) -> str:
        return "Group Discount"

    def description(self) -> str:
        return "10% off for groups of 8 or more."


# ── Context: PricingEngine ───────────────────────────────────────────
class PricingEngine:
    """
    Context in the Strategy pattern.
    Holds a reference to the active PricingStrategy and can swap it at runtime.
    The Bill class delegates all price calculations to this engine.
    """

    def __init__(self, strategy: PricingStrategy = None):
        self._strategy: PricingStrategy = strategy or StandardPricing()

    def set_strategy(self, strategy: PricingStrategy):
        old = self._strategy.strategy_name()
        self._strategy = strategy
        print(f"  💰 Pricing strategy changed: {old} → {strategy.strategy_name()}")

    def calculate(self, subtotal: float) -> float:
        return self._strategy.calculate_total(subtotal)

    @property
    def current_strategy(self) -> PricingStrategy:
        return self._strategy

    def auto_select(self):
        """Automatically selects a strategy based on current time and day."""
        now = datetime.now()
        hour = now.hour
        weekday = now.weekday()  # 5=Saturday, 6=Sunday

        if weekday == 5 and hour >= 18:
            self.set_strategy(WeekendSurchargePricing())
        elif 15 <= hour < 17:
            self.set_strategy(HappyHourPricing())
        else:
            self.set_strategy(StandardPricing())


# ═══════════════════════════════════════════════════════════════════════
# 4. OBSERVER PATTERN — Order Status Notifications
# ═══════════════════════════════════════════════════════════════════════
class IOrderObserver(ABC):
    """Observer interface — all notification targets implement this."""

    @abstractmethod
    def update(self, order: Order) -> None: ...


class WaiterNotifier(IOrderObserver):
    """Notifies the assigned waiter when their order status changes."""

    def __init__(self, waiter_name: str):
        self._waiter_name = waiter_name

    def update(self, order: Order) -> None:
        if order.status in (OrderStatus.READY, OrderStatus.CANCELLED):
            print(f"  🔔 [Waiter: {self._waiter_name}] "
                  f"Order #{order.order_id} (Table {order.table_number}): "
                  f"{order.status.value}")


class KitchenDisplayNotifier(IOrderObserver):
    """Updates the kitchen display screen."""

    def update(self, order: Order) -> None:
        if order.status in (OrderStatus.SENT, OrderStatus.PREPARING):
            print(f"  🖥  [Kitchen Display] "
                  f"Order #{order.order_id} → {order.status.value}")


class ManagerDashboardNotifier(IOrderObserver):
    """Notifies manager dashboard of all status changes."""

    def __init__(self, manager_name: str):
        self._manager_name = manager_name

    def update(self, order: Order) -> None:
        print(f"  📊 [Manager Dashboard: {self._manager_name}] "
              f"Order #{order.order_id} | Table {order.table_number} "
              f"| Status: {order.status.value}")


class AllergenAlertNotifier(IOrderObserver):
    """Fires an alert if the order contains allergens."""

    def update(self, order: Order) -> None:
        allergens = order.has_allergens()
        if allergens and order.status == OrderStatus.SENT:
            print(f"  ⚠  [ALLERGEN ALERT] Order #{order.order_id} "
                  f"(Table {order.table_number}) contains: {', '.join(allergens)}")
            print(f"     → Kitchen, Waiter, and Manager have been notified.")
