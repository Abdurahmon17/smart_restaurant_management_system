"""
services/__init__.py — Application service layer.
Provides high-level operations used by the UI.
"""
from __future__ import annotations
from typing import Dict, List, Optional

from models.menu import MenuItem, MenuItemFactory, ComboMeal
from models.staff import Staff, Waiter, Chef, Cashier, Manager
from models.table_order import Table, Order, OrderStatus, Bill
from patterns import (
    KitchenQueue, PrepareOrderCommand, CancelOrderCommand, MarkReadyCommand,
    OrderHistoryLog, PricingEngine,
    WaiterNotifier, KitchenDisplayNotifier, ManagerDashboardNotifier, AllergenAlertNotifier,
    StandardPricing, HappyHourPricing, LoyaltyCardPricing, GroupDiscountPricing, WeekendSurchargePricing,
)


class MenuService:
    """Manages the restaurant menu — the single source of truth for items."""

    def __init__(self):
        self._items: Dict[str, MenuItem] = {}
        self._seed_default_menu()

    def _seed_default_menu(self):
        data = [
            ("S001", "starter",  "Garlic Bread",          3.50, {"allergens": ["gluten"]}),
            ("S002", "starter",  "Soup of the Day",        4.50, {"allergens": ["dairy"]}),
            ("S003", "starter",  "Prawn Cocktail",         6.00, {"allergens": ["shellfish"]}),
            ("S004", "starter",  "Bruschetta",             4.00, {"allergens": ["gluten"]}),
            ("M001", "main",     "Beef Burger",            12.00, {"allergens": ["gluten", "dairy"], "cuisine_type": "American"}),
            ("M002", "main",     "Grilled Salmon",         14.50, {"allergens": ["fish"], "cuisine_type": "British"}),
            ("M003", "main",     "Margherita Pizza",       11.00, {"allergens": ["gluten", "dairy"], "cuisine_type": "Italian"}),
            ("M004", "main",     "Chicken Tikka Masala",   13.00, {"allergens": ["dairy"], "cuisine_type": "Indian"}),
            ("M005", "main",     "Vegan Buddha Bowl",      10.50, {"allergens": [], "cuisine_type": "Modern"}),
            ("D001", "dessert",  "Chocolate Brownie",       5.50, {"allergens": ["gluten", "dairy", "eggs"]}),
            ("D002", "dessert",  "Cheesecake",              5.00, {"allergens": ["dairy", "gluten", "eggs"]}),
            ("D003", "dessert",  "Vegan Sorbet",            4.00, {"allergens": [], "is_vegan": True}),
            ("B001", "beverage", "Still Water",             1.50, {"temperature": "Cold"}),
            ("B002", "beverage", "Coca-Cola",               2.50, {"temperature": "Cold"}),
            ("B003", "beverage", "Coffee",                  2.80, {"temperature": "Hot"}),
            ("B004", "beverage", "House Wine (Glass)",      4.50, {"temperature": "Ambient", "is_alcoholic": True}),
            ("B005", "beverage", "Craft Beer",              4.00, {"temperature": "Cold", "is_alcoholic": True}),
        ]
        for item_id, itype, name, price, kwargs in data:
            item = MenuItemFactory.create(itype, item_id, name, price, **kwargs)
            self._items[item_id] = item

        # Combo meal example
        combo = ComboMeal("C001", "Sunday Roast Deal", discount_pct=12)
        combo.add_item(self._items["S002"])
        combo.add_item(self._items["M001"])
        combo.add_item(self._items["D001"])
        self._items["C001"] = combo

    def get_item(self, item_id: str) -> Optional[MenuItem]:
        return self._items.get(item_id)

    def get_all(self) -> Dict[str, MenuItem]:
        return dict(self._items)

    def display_menu(self):
        categories = {}
        for item in self._items.values():
            cat = item.get_category()
            categories.setdefault(cat, []).append(item)

        order_map = ["Starter", "Main", "Dessert", "Beverage", "Combo"]
        print("\n" + "═" * 55)
        print("  B I T E P L A T E   —   M E N U")
        print("═" * 55)
        for cat in order_map:
            items_in_cat = categories.get(cat, [])
            if not items_in_cat:
                continue
            print(f"\n  ── {cat.upper()}S {'─'*(40-len(cat))}")
            for item in items_in_cat:
                print(f"  [{item.item_id}] {item.get_display_info()}")
        print("═" * 55)


class TableService:
    """Manages all tables in the restaurant."""

    def __init__(self, num_tables: int = 10):
        self._tables: Dict[int, Table] = {
            i: Table(i, capacity=4 if i <= 6 else 8)
            for i in range(1, num_tables + 1)
        }

    def get_table(self, number: int) -> Optional[Table]:
        return self._tables.get(number)

    def get_all(self) -> Dict[int, Table]:
        return dict(self._tables)

    def show_tables(self):
        print("\n  ┌" + "─" * 50)
        print("  │  TABLE STATUS")
        print("  ├" + "─" * 50)
        for t in self._tables.values():
            bar = "🟢" if t.status == "Free" else "🔴" if t.status == "Occupied" else "🟡"
            print(f"  │  {bar} Table {t.table_number:<3} | Cap: {t.capacity} | Status: {t.status}")
        print("  └" + "─" * 50)

    def get_free_tables(self) -> List[Table]:
        return [t for t in self._tables.values() if t.status == "Free"]


class StaffService:
    """Manages staff roster."""

    def __init__(self):
        self._staff: Dict[str, Staff] = {}
        self._seed_staff()

    def _seed_staff(self):
        roster = [
            Waiter("W001", "Alice"),
            Waiter("W002", "Bob"),
            Chef("C001", "Gordon", station="Hot"),
            Chef("C002", "Nigella", station="Dessert"),
            Cashier("CA001", "Charlie"),
            Manager("M001", "Diana"),
        ]
        for s in roster:
            self._staff[s.staff_id] = s

    def get(self, staff_id: str) -> Optional[Staff]:
        return self._staff.get(staff_id)

    def get_all(self) -> Dict[str, Staff]:
        return dict(self._staff)

    def show_staff(self):
        print("\n  ┌" + "─" * 45)
        print("  │  STAFF ROSTER")
        print("  ├" + "─" * 45)
        for s in self._staff.values():
            status = "✔ IN" if s.is_clocked_in else "✖ OUT"
            print(f"  │  [{s.staff_id}] {s.name:<15} {s.role:<10} {status}")
        print("  └" + "─" * 45)

    def get_chefs(self) -> List:
        from models.staff import Chef as ChefModel
        return [s for s in self._staff.values() if isinstance(s, ChefModel)]


class OrderService:
    """
    Core order management — coordinates Order, KitchenQueue,
    PricingEngine, OrderHistoryLog, and Observers.
    Demonstrates all three patterns working together.
    """

    def __init__(self, kitchen_queue: KitchenQueue,
                 pricing_engine: PricingEngine,
                 staff_service: StaffService):
        self._kitchen_queue = kitchen_queue
        self._pricing_engine = pricing_engine
        self._staff_service = staff_service
        self._history_log = OrderHistoryLog.get_instance()
        self._active_orders: Dict[str, Order] = {}

    def create_order(self, table: Table, waiter_id: str,
                     manager_name: str = "Diana") -> Order:
        """Creates a new Order and wires up observers."""
        table.place_order()
        order = Order(table.table_number, waiter_id)

        # Register observers (Observer pattern)
        waiter = self._staff_service.get(waiter_id)
        if waiter:
            order.add_observer(WaiterNotifier(waiter.name))
        order.add_observer(KitchenDisplayNotifier())
        order.add_observer(ManagerDashboardNotifier(manager_name))
        order.add_observer(AllergenAlertNotifier())

        self._active_orders[order.order_id] = order
        table.add_order(order)
        print(f"  ✔ Created Order #{order.order_id} for Table {table.table_number}")
        return order

    def send_to_kitchen(self, order: Order, chef_id: str = "C001"):
        """Sends an order to the kitchen queue (Command pattern)."""
        if order.status != OrderStatus.PENDING:
            print(f"  ⚠ Order #{order.order_id} is not in Pending state.")
            return
        if not order.items:
            print(f"  ⚠ Order #{order.order_id} has no items.")
            return

        order.set_status(OrderStatus.SENT)

        chef = self._staff_service.get(chef_id)
        if chef is None:
            from models.staff import Chef as ChefModel
            chef = ChefModel(chef_id, "Chef")

        cmd = PrepareOrderCommand(order, chef)
        self._kitchen_queue.enqueue(cmd)

    def process_kitchen_item(self):
        self._kitchen_queue.process_next()

    def mark_order_ready(self, order: Order):
        cmd = MarkReadyCommand(order)
        self._kitchen_queue.enqueue(cmd)
        self._kitchen_queue.process_next()

    def cancel_order(self, order: Order):
        cmd = CancelOrderCommand(order)
        self._kitchen_queue.enqueue(cmd)
        self._kitchen_queue.process_next()

    def undo_last_kitchen_action(self):
        self._kitchen_queue.undo_last()

    def generate_bill(self, order: Order, discount_pct: float = 0.0,
                      tip: float = 0.0) -> Bill:
        """
        Generates and logs a Bill. Integrates:
          - Strategy pattern (pricing engine)
          - Singleton (order history log)
          - Facade (Bill class)
        """
        subtotal = self._pricing_engine.calculate(order.get_subtotal())
        bill = Bill(order)
        if discount_pct > 0:
            bill.apply_discount(discount_pct)
        if tip > 0:
            bill.add_tip(tip)

        # Log to Singleton (Strategy + Singleton working together)
        self._history_log.add_entry(
            order,
            total=bill.get_total(),
            strategy_name=self._pricing_engine.current_strategy.strategy_name()
        )
        return bill

    def get_active_orders(self) -> Dict[str, Order]:
        return dict(self._active_orders)

    def get_order(self, order_id: str) -> Optional[Order]:
        return self._active_orders.get(order_id)
