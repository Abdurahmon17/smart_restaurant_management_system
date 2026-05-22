"""
ui/console.py — BitePlate Console Interface
Full interactive terminal application.
"""
from __future__ import annotations
import os
import sys
from typing import Optional

from models.table_order import Order, OrderStatus
from models.staff import Action
from services import MenuService, TableService, StaffService, OrderService
from patterns import (
    KitchenQueue, PricingEngine,
    StandardPricing, HappyHourPricing, LoyaltyCardPricing,
    GroupDiscountPricing, WeekendSurchargePricing,
    OrderHistoryLog,
)


def clear():
    os.system('cls' if os.name == 'nt' else 'clear')


def hr(char="─", width=55):
    print("  " + char * width)


def banner(text: str, char="═", width=55):
    print("\n  " + char * width)
    print(f"  {text.center(width)}")
    print("  " + char * width)


def prompt(msg: str) -> str:
    return input(f"\n  ➤  {msg}: ").strip()


def press_enter():
    input("\n  Press ENTER to continue...")


class BitePlateApp:
    """Main console application — ties all services together."""

    def __init__(self):
        self.menu_svc    = MenuService()
        self.table_svc   = TableService(num_tables=10)
        self.staff_svc   = StaffService()
        self.kitchen     = KitchenQueue()
        self.pricing     = PricingEngine(StandardPricing())
        self.order_svc   = OrderService(self.kitchen, self.pricing, self.staff_svc)
        self.history_log = OrderHistoryLog.get_instance()

        self._current_staff = None   # Logged-in staff member

    # ─────────────────────────────────────────────────────────
    # Entry point
    # ─────────────────────────────────────────────────────────
    def run(self):
        self._login_screen()
        self._main_loop()

    # ─────────────────────────────────────────────────────────
    # Login
    # ─────────────────────────────────────────────────────────
    def _login_screen(self):
        clear()
        banner("B I T E P L A T E", "═", 55)
        print("  Smart Restaurant Management System")
        print("  Unit 27 — Advanced Programming Portfolio\n")
        hr()
        print("  Available Staff IDs:")
        for s in self.staff_svc.get_all().values():
            print(f"    [{s.staff_id}] {s.name} — {s.role}")
        hr()

        while True:
            sid = prompt("Enter your Staff ID to log in (or 'demo' for auto-demo)")
            if sid.lower() == "demo":
                self._run_demo()
                return
            staff = self.staff_svc.get(sid.upper())
            if staff:
                staff.clock_in()
                self._current_staff = staff
                print(f"\n  Welcome, {staff.name}! Role: {staff.role}")
                press_enter()
                return
            else:
                print(f"  ⚠ Staff ID '{sid}' not found. Try again.")

    # ─────────────────────────────────────────────────────────
    # Main menu loop
    # ─────────────────────────────────────────────────────────
    def _main_loop(self):
        while True:
            clear()
            banner(f"MAIN MENU  [{self._current_staff.name} — {self._current_staff.role}]")
            options = [
                ("1", "View Menu"),
                ("2", "View Tables"),
                ("3", "Seat Customer & Take Order"),
                ("4", "View Active Orders"),
                ("5", "Kitchen Queue"),
                ("6", "Generate Bill"),
                ("7", "Pricing Strategy"),
                ("8", "Order History & Analytics"),
                ("9", "Staff Management"),
                ("0", "Logout / Exit"),
            ]
            for key, label in options:
                print(f"    [{key}] {label}")

            choice = prompt("Select an option")
            if   choice == "1": self._view_menu()
            elif choice == "2": self._view_tables()
            elif choice == "3": self._seat_and_order()
            elif choice == "4": self._view_active_orders()
            elif choice == "5": self._kitchen_menu()
            elif choice == "6": self._billing_menu()
            elif choice == "7": self._pricing_menu()
            elif choice == "8": self._analytics_menu()
            elif choice == "9": self._staff_menu()
            elif choice == "0":
                self._current_staff.clock_out()
                print("\n  Goodbye! 👋\n")
                sys.exit(0)
            else:
                print("  ⚠ Invalid option.")
                press_enter()

    # ─────────────────────────────────────────────────────────
    # 1. View Menu
    # ─────────────────────────────────────────────────────────
    def _view_menu(self):
        clear()
        self.menu_svc.display_menu()
        press_enter()

    # ─────────────────────────────────────────────────────────
    # 2. View Tables
    # ─────────────────────────────────────────────────────────
    def _view_tables(self):
        clear()
        banner("TABLE STATUS")
        self.table_svc.show_tables()
        press_enter()

    # ─────────────────────────────────────────────────────────
    # 3. Seat Customer & Take Order
    # ─────────────────────────────────────────────────────────
    def _seat_and_order(self):
        try:
            self._current_staff.require_permission(Action.TAKE_ORDER)
        except PermissionError as e:
            print(f"\n  {e}")
            press_enter()
            return

        clear()
        banner("SEAT CUSTOMER & TAKE ORDER")
        self.table_svc.show_tables()

        # Choose table
        free = self.table_svc.get_free_tables()
        if not free:
            print("  ⚠ No free tables available!")
            press_enter()
            return

        raw = prompt("Enter table number to seat customer")
        try:
            tnum = int(raw)
        except ValueError:
            print("  ⚠ Invalid table number.")
            press_enter()
            return

        table = self.table_svc.get_table(tnum)
        if not table:
            print(f"  ⚠ Table {tnum} not found.")
            press_enter()
            return
        if table.status != "Free":
            print(f"  ⚠ Table {tnum} is {table.status}.")
            press_enter()
            return

        table.seat_customer()
        table.assign_waiter(self._current_staff.staff_id)

        # Create order
        order = self.order_svc.create_order(table, self._current_staff.staff_id)

        # Add items loop
        self._add_items_to_order(order)

        # Send to kitchen?
        if order.items:
            send = prompt("Send order to kitchen? (y/n)").lower()
            if send == "y":
                chefs = self.staff_svc.get_chefs()
                chef_id = chefs[0].staff_id if chefs else "C001"
                self.order_svc.send_to_kitchen(order, chef_id)
                print(f"\n  ✔ Order #{order.order_id} sent to kitchen.")
        else:
            print("  ⚠ No items added to order.")

        press_enter()

    def _add_items_to_order(self, order: Order):
        print("\n  ── Add Items to Order ──────────────────────")
        self.menu_svc.display_menu()
        while True:
            item_id = prompt("Enter Item ID to add (or 'done' to finish, 'view' to see order)")
            if item_id.lower() == "done":
                break
            if item_id.lower() == "view":
                order.display()
                continue

            item = self.menu_svc.get_item(item_id.upper())
            if not item:
                print(f"  ⚠ Item ID '{item_id}' not found.")
                continue

            raw_qty = prompt(f"Quantity for {item.name}")
            try:
                qty = int(raw_qty)
                if qty <= 0:
                    raise ValueError()
            except ValueError:
                print("  ⚠ Invalid quantity. Must be a positive integer.")
                continue

            notes = prompt("Any special notes? (press ENTER to skip)")
            order.add_item(item, qty, notes)
            print(f"  ✔ Added: {item.name} x{qty}  £{item.get_net_price() * qty:.2f}")

        order.display()

    # ─────────────────────────────────────────────────────────
    # 4. View Active Orders
    # ─────────────────────────────────────────────────────────
    def _view_active_orders(self):
        clear()
        banner("ACTIVE ORDERS")
        orders = self.order_svc.get_active_orders()
        if not orders:
            print("  (No active orders)")
        else:
            for order in orders.values():
                order.display()
                print()
        press_enter()

    # ─────────────────────────────────────────────────────────
    # 5. Kitchen Queue
    # ─────────────────────────────────────────────────────────
    def _kitchen_menu(self):
        try:
            self._current_staff.require_permission(Action.VIEW_KITCHEN)
        except PermissionError as e:
            print(f"\n  {e}")
            press_enter()
            return

        while True:
            clear()
            banner("KITCHEN QUEUE")
            self.kitchen.show_queue()
            print()
            self.kitchen.show_history()
            print()
            print("    [1] Process next item")
            print("    [2] Process all items")
            print("    [3] Undo last action")
            print("    [4] Mark order as Ready")
            print("    [0] Back")

            choice = prompt("Select")
            if choice == "1":
                self.order_svc.process_kitchen_item()
                press_enter()
            elif choice == "2":
                n = self.kitchen.process_all()
                print(f"  ✔ Processed {n} items.")
                press_enter()
            elif choice == "3":
                self.order_svc.undo_last_kitchen_action()
                press_enter()
            elif choice == "4":
                oid = prompt("Enter Order ID to mark ready")
                order = self.order_svc.get_order(oid.upper())
                if order:
                    self.order_svc.mark_order_ready(order)
                else:
                    print("  ⚠ Order not found.")
                press_enter()
            elif choice == "0":
                break

    # ─────────────────────────────────────────────────────────
    # 6. Billing
    # ─────────────────────────────────────────────────────────
    def _billing_menu(self):
        try:
            self._current_staff.require_permission(Action.VIEW_BILL)
        except PermissionError as e:
            print(f"\n  {e}")
            press_enter()
            return

        clear()
        banner("BILLING")
        orders = self.order_svc.get_active_orders()
        billable = {oid: o for oid, o in orders.items()
                    if o.status not in (OrderStatus.CANCELLED,)}
        if not billable:
            print("  (No orders to bill)")
            press_enter()
            return

        for order in billable.values():
            order.display()
            print()

        oid = prompt("Enter Order ID to generate bill")
        order = self.order_svc.get_order(oid.upper())
        if not order:
            print("  ⚠ Order not found.")
            press_enter()
            return

        # Discount
        discount = 0.0
        if self._current_staff.can_perform(Action.APPLY_DISCOUNT):
            raw = prompt("Apply discount %? (0 for none)")
            try:
                discount = float(raw)
            except ValueError:
                discount = 0.0

        # Tip
        raw_tip = prompt("Add tip amount £? (0 for none)")
        try:
            tip = float(raw_tip)
        except ValueError:
            tip = 0.0

        print(f"\n  Active pricing: {self.pricing.current_strategy.strategy_name()}")
        print(f"  {self.pricing.current_strategy.description()}")

        bill = self.order_svc.generate_bill(order, discount, tip)
        print("\n" + bill.print_receipt())

        # Split?
        split = prompt("Split bill between guests? Enter number of guests (1 = no split)")
        try:
            guests = int(split)
            if guests > 1:
                per_person = bill.split(guests)
                print(f"\n  💳 Split {guests} ways: £{per_person:.2f} per person")
        except ValueError:
            pass

        # Close bill → clear table
        close = prompt("Close bill and clear table? (y/n)").lower()
        if close == "y":
            bill.close()
            table = self.table_svc.get_table(order.table_number)
            if table:
                table.request_bill()
                table.clear_table()
            print(f"  ✔ Bill #{bill.bill_id} closed. Table {order.table_number} cleared.")

        press_enter()

    # ─────────────────────────────────────────────────────────
    # 7. Pricing Strategy
    # ─────────────────────────────────────────────────────────
    def _pricing_menu(self):
        clear()
        banner("PRICING STRATEGY")
        strategies = {
            "1": ("Standard",         StandardPricing()),
            "2": ("Happy Hour (20% off)",     HappyHourPricing()),
            "3": ("Loyalty Card (10% off)",   LoyaltyCardPricing()),
            "4": ("Group Discount (10% off)", GroupDiscountPricing()),
            "5": ("Weekend Surcharge (15%)",  WeekendSurchargePricing()),
            "6": ("Auto-select by time",      None),
        }

        print(f"  Current strategy: {self.pricing.current_strategy.strategy_name()}")
        print(f"  {self.pricing.current_strategy.description()}\n")

        for k, (label, _) in strategies.items():
            print(f"    [{k}] {label}")

        choice = prompt("Select strategy")
        if choice in strategies:
            label, strat = strategies[choice]
            if strat is None:
                self.pricing.auto_select()
            else:
                self.pricing.set_strategy(strat)
            print(f"  ✔ Strategy set: {self.pricing.current_strategy.strategy_name()}")
        else:
            print("  ⚠ Invalid choice.")

        press_enter()

    # ─────────────────────────────────────────────────────────
    # 8. Analytics
    # ─────────────────────────────────────────────────────────
    def _analytics_menu(self):
        try:
            self._current_staff.require_permission(Action.VIEW_REPORTS)
        except PermissionError as e:
            print(f"\n  {e}")
            press_enter()
            return

        clear()
        banner("ORDER HISTORY & ANALYTICS")

        log = self.history_log
        print(f"\n  Total orders logged:  {log.count()}")
        print(f"  Total revenue:        £{log.get_total_revenue():.2f}")
        print(f"  Average spend:        £{log.get_average_spend():.2f}")

        print("\n  ── Top Ordered Items ──────────────────────")
        top = log.get_top_items(5)
        if top:
            for i, (name, count) in enumerate(top, 1):
                print(f"    {i}. {name:<30} {count} orders")
        else:
            print("    (No data yet)")

        print("\n  ── Recent Orders ──────────────────────────")
        all_records = log.get_all()
        if all_records:
            for rec in all_records[-5:]:
                print(f"    Order #{rec['order_id']} | Table {rec['table_number']} "
                      f"| £{rec['total']:.2f} | {rec['strategy']} "
                      f"| {rec['timestamp'].strftime('%H:%M')}")
        else:
            print("    (No orders in log yet)")

        print("\n  ── Query by Table ─────────────────────────")
        raw = prompt("Enter table number to query (or ENTER to skip)")
        if raw:
            try:
                tnum = int(raw)
                recs = log.get_by_table(tnum)
                print(f"\n  Orders for Table {tnum}: {len(recs)}")
                for r in recs:
                    print(f"    #{r['order_id']} | £{r['total']:.2f} | {r['timestamp'].strftime('%d/%m %H:%M')}")
            except ValueError:
                pass

        press_enter()

    # ─────────────────────────────────────────────────────────
    # 9. Staff Management
    # ─────────────────────────────────────────────────────────
    def _staff_menu(self):
        clear()
        banner("STAFF MANAGEMENT")
        self.staff_svc.show_staff()

        if self._current_staff.can_perform(Action.MANAGE_STAFF):
            print("\n    [1] Clock staff in/out")
            print("    [0] Back")
            choice = prompt("Select")
            if choice == "1":
                sid = prompt("Enter Staff ID")
                s = self.staff_svc.get(sid.upper())
                if s:
                    if s.is_clocked_in:
                        s.clock_out()
                    else:
                        s.clock_in()
                else:
                    print("  ⚠ Staff not found.")
                press_enter()
        else:
            press_enter()

    # ─────────────────────────────────────────────────────────
    # Demo Mode — runs an automatic walkthrough
    # ─────────────────────────────────────────────────────────
    def _run_demo(self):
        clear()
        banner("DEMO MODE — AUTOMATED WALKTHROUGH")
        print("  This demo runs a full BitePlate session automatically.")
        print("  It demonstrates all 3 design patterns working together.\n")
        press_enter()

        # ── Step 1: Setup ────────────────────────────────────
        print("\n[1] STAFF LOGIN")
        waiter = self.staff_svc.get("W001")
        waiter.clock_in()
        manager = self.staff_svc.get("M001")
        manager.clock_in()
        self._current_staff = waiter

        # ── Step 2: Seat customer ────────────────────────────
        print("\n[2] SEAT CUSTOMER AT TABLE 3")
        table = self.table_svc.get_table(3)
        table.seat_customer()
        table.assign_waiter("W001")

        # ── Step 3: Create order ─────────────────────────────
        print("\n[3] CREATE ORDER")
        order = self.order_svc.create_order(table, "W001")

        # ── Step 4: Add items ────────────────────────────────
        print("\n[4] ADD ITEMS (with allergen-flagged dish)")
        burger = self.menu_svc.get_item("M001")    # Beef Burger (has allergens)
        soup   = self.menu_svc.get_item("S002")    # Soup of the Day
        cola   = self.menu_svc.get_item("B002")    # Coca-Cola
        choc   = self.menu_svc.get_item("D001")    # Chocolate Brownie

        order.add_item(soup, 2)
        order.add_item(burger, 2, notes="one medium-rare")
        order.add_item(cola, 2)
        order.add_item(choc, 1)
        order.display()

        # ── Step 5: Send to kitchen (Command + Observer) ─────
        print("\n[5] SEND TO KITCHEN (Command Pattern + Observer Notifications)")
        self.order_svc.send_to_kitchen(order, "C001")
        press_enter()

        # ── Step 6: Process kitchen ──────────────────────────
        print("\n[6] KITCHEN PROCESSES ORDER (Command Pattern)")
        self.kitchen.show_queue()
        self.order_svc.process_kitchen_item()
        press_enter()

        # ── Step 7: Mark as ready ────────────────────────────
        print("\n[7] MARK ORDER AS READY")
        self.order_svc.mark_order_ready(order)
        press_enter()

        # ── Step 8: Undo demo ────────────────────────────────
        print("\n[8] UNDO LAST KITCHEN ACTION (Command Undo)")
        self.order_svc.undo_last_kitchen_action()
        press_enter()

        # ── Step 9: Switch pricing strategy ──────────────────
        print("\n[9] SWITCH TO HAPPY HOUR PRICING (Strategy Pattern)")
        self.pricing.set_strategy(HappyHourPricing())

        # ── Step 10: Generate bill ────────────────────────────
        print("\n[10] GENERATE BILL (Facade + Strategy + Singleton)")
        bill = self.order_svc.generate_bill(order, discount_pct=0, tip=5.00)
        print("\n" + bill.print_receipt())
        press_enter()

        # ── Step 11: Analytics ────────────────────────────────
        print("\n[11] ORDER HISTORY LOG (Singleton Pattern)")
        self.history_log.show_summary()
        press_enter()

        # ── Step 12: Second order for analytics ───────────────
        print("\n[12] ADDING SECOND ORDER FOR ANALYTICS DEMO")
        table2 = self.table_svc.get_table(5)
        table2.seat_customer()
        order2 = self.order_svc.create_order(table2, "W002")
        order2.add_item(self.menu_svc.get_item("M003"), 1)  # Pizza
        order2.add_item(self.menu_svc.get_item("B004"), 2)  # Wine
        order2.add_item(self.menu_svc.get_item("D002"), 1)  # Cheesecake
        self.pricing.set_strategy(StandardPricing())
        bill2 = self.order_svc.generate_bill(order2)
        print(bill2.print_receipt())

        print("\n[13] UPDATED ANALYTICS")
        self.history_log.show_summary()
        press_enter()

        print("\n  ✅ DEMO COMPLETE!")
        print("  All three patterns demonstrated:")
        print("    • Command Pattern: kitchen queue with undo")
        print("    • Singleton Pattern: single global order history log")
        print("    • Strategy Pattern: pricing switched at runtime")
        print("\n  Entering interactive mode now...\n")
        press_enter()

        # Hand off to interactive mode
        self._current_staff = waiter
