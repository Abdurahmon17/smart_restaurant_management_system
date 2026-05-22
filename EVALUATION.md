# EVALUATION.md — Task 3c: Design Pattern Evaluation
### Unit 27 Advanced Programming | BitePlate SRMS

---

## Were the three chosen patterns the best fit?

### Command Pattern — Kitchen Queue
The Command pattern was the strongest fit for the kitchen queue. The core requirement was an action queue that supports undo — and Command is the only GoF pattern specifically designed for this. By encapsulating each kitchen action as an independent object (`PrepareOrderCommand`, `CancelOrderCommand`, `MarkReadyCommand`), the queue (`KitchenQueue`) can store a history stack and reverse any action without knowing its internal logic. The alternative considered was a simple list of lambda functions, but lambdas cannot carry undo logic as cleanly as a dedicated class with two symmetric methods (`execute` / `undo`). Another alternative was the Chain of Responsibility pattern, which is suited to routing a request through a sequence of handlers — it handles *dispatching*, not *reversibility*, so it was rejected. Command was the correct choice.

### Singleton Pattern — Order History Log
The Singleton was appropriate for the Order History Log because the system has a genuine requirement for exactly one globally accessible record. Any duplication would produce incomplete audit data. The main trade-off is testability: a true Singleton cannot be easily replaced with a mock in unit tests. This was mitigated by implementing a `reset_for_testing()` class method that clears the instance — a pragmatic concession. Thread-safety was addressed using `threading.Lock` in `__new__`, preventing race conditions if two threads call `get_instance()` simultaneously before the instance exists. An alternative was the Monostate (Borg) pattern, which allows multiple instances but shares state. Monostate was rejected because it is less explicit — developers reading the code cannot immediately see the uniqueness constraint — whereas Singleton makes the intent unmistakable.

### Strategy Pattern — Pricing Engine
The Strategy pattern was ideal for the pricing engine because the requirement explicitly called for runtime algorithm swapping. The `PricingEngine` context holds a reference to any `PricingStrategy` implementation and delegates calculation to it. Adding a new pricing mode (for example, `StudentNightPricing`) requires only a new class — no changes to `Bill`, `PricingEngine`, or any existing strategy. The alternative considered was a chain of `if/elif` statements inside the `Bill` class. This would have violated the Open/Closed Principle — every new pricing mode would require modifying `Bill` — and would have made unit testing difficult since it is impossible to isolate a single pricing rule without running the full conditional block. Strategy was clearly superior.

---

## What are the trade-offs of the Singleton implementation?

**Testability:** A Singleton introduces global mutable state. Unit tests that rely on a clean log cannot simply instantiate a new `OrderHistoryLog` — they must call `reset_for_testing()`. This is a real limitation; in a production codebase, a Dependency Injection container would be preferred, allowing a mock log to be injected into `OrderService` during tests.

**Thread Safety:** The current implementation uses a module-level `threading.Lock` in `__new__`. This is sufficient for a single-process application. In a multi-threaded web server context (e.g. Django with multiple worker threads), the lock prevents double-instantiation but does not prevent concurrent writes to the `_records` list from producing interleaved entries. A production implementation would wrap `add_entry()` in a lock as well.

---

## How would the design change at scale (50 restaurants)?

If BitePlate scaled to a chain of 50 restaurants sharing a central database, three design decisions would need to change:

1. **Singleton → Distributed Repository:** The in-memory `OrderHistoryLog` cannot be shared across 50 separate server processes. It would need to be replaced with a database-backed repository (e.g. PostgreSQL) accessed through a repository interface. The Singleton would become a connection pool wrapper, and the `add_entry()` / query methods would issue SQL rather than append to a list.

2. **Strategy → Configuration-Driven Pricing:** With 50 locations each potentially running different pricing rules (franchise agreements, local promotions), hardcoded strategy classes would be insufficient. The pricing engine would need to load strategy parameters from a central configuration service, and strategies would become data-driven (a `DiscountRule` table in the database) rather than hardcoded subclasses.

3. **Command Queue → Message Broker:** The in-process `KitchenQueue` (a `deque`) would need to be replaced with a durable message broker (e.g. RabbitMQ or AWS SQS). This ensures that kitchen commands survive a server restart, can be consumed by multiple kitchen display stations, and can be audited centrally. The `ICommand` interface would remain, but commands would be serialised to JSON and pushed to the broker rather than held in memory.

The OOP interfaces (`ICommand`, `PricingStrategy`, `Printable`) would survive this transition unchanged — which demonstrates the value of programming to abstractions rather than concrete implementations.
