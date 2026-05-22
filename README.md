# BitePlate — Smart Restaurant Management System
### PEARSON BTEC Level 5 HN | Unit 27: Advanced Programming

---

## 📋 Overview

BitePlate is a console-based Python application implementing a Smart Restaurant Management System. It demonstrates core OOP principles and three Gang-of-Four design patterns in a cohesive, real-world scenario.

---

## 🚀 Setup & Run

### Requirements
- Python **3.8+** (no external libraries needed — standard library only)

### Run
```bash
cd biteplates
python main.py
```

### Demo Mode
At the login screen, type `demo` and press ENTER to watch an automated walkthrough demonstrating all three design patterns working together.

### Interactive Mode
Log in with any Staff ID from the list shown at login:

| Staff ID | Name    | Role    |
|----------|---------|---------|
| W001     | Alice   | Waiter  |
| W002     | Bob     | Waiter  |
| C001     | Gordon  | Chef    |
| C002     | Nigella | Chef    |
| CA001    | Charlie | Cashier |
| M001     | Diana   | Manager |

---

## 🗂️ Project Structure

```
biteplates/
├── main.py                  ← Entry point
├── models/
│   ├── menu.py              ← MenuItem hierarchy, Composite, Decorator, Factory Method
│   ├── staff.py             ← Staff hierarchy, Permission Strategy
│   └── table_order.py       ← Table (State), Order, Bill (Facade)
├── patterns/
│   └── __init__.py          ← Command, Singleton, Strategy, Observer
├── services/
│   └── __init__.py          ← MenuService, TableService, StaffService, OrderService
└── ui/
    └── console.py           ← Full interactive console interface
```

---

## 🎨 OOP Concepts Demonstrated

| Concept       | Where Used |
|---------------|-----------|
| Encapsulation | `Bill._subtotal`, `Staff._staff_id` — private fields with property access |
| Polymorphism  | `MenuItem.get_display_info()` — Starter/Main/Dessert/Beverage each respond differently |
| Inheritance   | `Waiter`, `Chef`, `Manager` all extend `Staff` |
| Abstraction   | `ICommand`, `PricingStrategy`, `Printable`, `Taxable` interfaces |
| Constructors  | `Order.__init__` auto-assigns UUID, timestamp, PENDING status |
| Generics      | `deque[ICommand]`, `List[OrderItem]`, `Dict[str, MenuItem]` typed collections |

---

## 🧩 Design Patterns

### 1. Command Pattern — Kitchen Queue
- **Interface:** `ICommand` (`execute()`, `undo()`)
- **Concrete Commands:** `PrepareOrderCommand`, `CancelOrderCommand`, `MarkReadyCommand`
- **Invoker:** `KitchenQueue` — stores history stack, supports undo
- **Receiver:** `Chef`

### 2. Singleton Pattern — Order History Log
- `OrderHistoryLog` — thread-safe, single global instance
- Logs every confirmed order with ID, table, waiter, items, total, timestamp
- Query methods: `get_by_table()`, `get_by_date_range()`, `get_top_items()`

### 3. Strategy Pattern — Pricing Engine
- **Interface:** `PricingStrategy` (`calculate_total()`)
- **Strategies:** `StandardPricing`, `HappyHourPricing` (−20%), `LoyaltyCardPricing` (−10% + free drink), `GroupDiscountPricing` (−10%), `WeekendSurchargePricing` (+15%)
- **Context:** `PricingEngine` — swaps strategies at runtime; `auto_select()` picks by time of day

### Additional Patterns
| Pattern       | Category   | Applied To |
|---------------|-----------|------------|
| Observer      | Behavioural | Order status → notifies Waiter, Kitchen, Manager, Allergen Alert |
| State         | Behavioural | Table lifecycle: Free → Reserved → Occupied → Awaiting Bill → Cleared |
| Decorator     | Structural  | `AllergenFlagDecorator`, `SpecialPrepDecorator` wrap any `MenuItem` |
| Facade        | Structural  | `Bill` hides tax, tip, split logic behind a simple interface |
| Composite     | Structural  | `ComboMeal` treats a set meal as a single `MenuItem` |
| Factory Method| Creational  | `MenuItemFactory.create()` centralises object creation |

---

## 🔐 Security Practices
- All user inputs validated before use (try/except, bounds checks)
- No hardcoded credentials or sensitive values
- Private fields with controlled access via properties
- Permission checks before every privileged action (`staff.require_permission()`)

---

## 📸 Key Features

1. **Interactive menu browsing** — categorised display with allergen info
2. **Table management** — full State-pattern lifecycle with colour-coded status
3. **Order taking** — add multiple items with quantity and special notes
4. **Kitchen queue** — process, undo, and reprioritise commands
5. **Dynamic billing** — Facade + Strategy + Singleton all cooperate
6. **Analytics dashboard** — top items, revenue, per-table query
7. **Role-based access** — each staff role sees and can do different things

---

## ✅ Assessment Criteria Coverage

| Task | Criteria | Evidence |
|------|---------|---------|
| Task 3a | P3 — Core application | All classes from Task 2 UML implemented |
| Task 3b | M3 — Design patterns | Command (kitchen), Singleton (log), Strategy (pricing) |
| Task 3c | D3 — Evaluation | See `EVALUATION.md` |

---

## 🧪 Language & IDE Justification

**Language: Python 3**
Python was chosen for its readability and rapid prototyping capability. Its support for abstract base classes (`abc.ABC`), dataclasses, type hints, and threading makes it fully capable of demonstrating all OOP and design-pattern concepts required by Unit 27. The standard library alone provides everything needed — no dependency management is required, making the project portable and straightforward to assess.

**IDE: VS Code / PyCharm**
Both IDEs provide full Python support, integrated debuggers, and refactoring tools. PyCharm's built-in UML and class diagram tools are particularly useful for verifying the class structure against the Task 2 diagrams.
