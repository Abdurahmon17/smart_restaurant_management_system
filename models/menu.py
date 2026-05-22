"""
models/menu.py
BitePlate — MenuItem hierarchy using Inheritance, Polymorphism, Abstraction.
Factory Method pattern is implemented here too (MenuItemFactory).
"""
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List


# ────────────────────────────────────────────────────────────
# Interfaces (Abstraction / Realisation)
# ────────────────────────────────────────────────────────────
class Printable(ABC):
    """Any class that can produce a printed receipt line."""
    @abstractmethod
    def print_receipt_line(self) -> str:
        ...


class Taxable(ABC):
    """Any class whose price is subject to tax calculation."""
    TAX_RATE: float = 0.20

    @abstractmethod
    def get_net_price(self) -> float:
        ...

    def get_tax(self) -> float:
        return round(self.get_net_price() * self.TAX_RATE, 2)

    def get_gross_price(self) -> float:
        return round(self.get_net_price() + self.get_tax(), 2)


# ────────────────────────────────────────────────────────────
# Abstract MenuItem (base of hierarchy)
# ────────────────────────────────────────────────────────────
class MenuItem(Printable, Taxable, ABC):
    """
    Abstract base class for all menu items.
    Demonstrates: Abstraction, Encapsulation, Polymorphism.
    """

    def __init__(self, item_id: str, name: str, base_price: float,
                 description: str = "", allergens: List[str] = None):
        self._item_id = item_id          # Encapsulation: private fields
        self._name = name
        self._base_price = base_price
        self._description = description
        self._allergens: List[str] = allergens or []

    # ── Properties (Encapsulation: controlled access) ────────
    @property
    def item_id(self) -> str:
        return self._item_id

    @property
    def name(self) -> str:
        return self._name

    @property
    def description(self) -> str:
        return self._description

    @property
    def allergens(self) -> List[str]:
        return list(self._allergens)

    # ── Taxable interface ────────────────────────────────────
    def get_net_price(self) -> float:
        return self._base_price

    # ── Abstract: subclasses define their display info ───────
    @abstractmethod
    def get_display_info(self) -> str:
        """Polymorphic display — each type formats itself differently."""
        ...

    @abstractmethod
    def get_category(self) -> str:
        ...

    # ── Printable interface ──────────────────────────────────
    def print_receipt_line(self) -> str:
        return f"  {self._name:<30} £{self.get_net_price():>6.2f}"

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}({self._name!r}, £{self._base_price:.2f})"


# ────────────────────────────────────────────────────────────
# Concrete MenuItem subclasses (Generalisation / Inheritance)
# ────────────────────────────────────────────────────────────
class Starter(MenuItem):
    def __init__(self, item_id, name, base_price, description="",
                 allergens=None, sharing: bool = False):
        super().__init__(item_id, name, base_price, description, allergens)
        self._sharing = sharing   # Extra attribute specific to Starter

    def get_display_info(self) -> str:
        sharing_tag = " [SHARING PLATE]" if self._sharing else ""
        allergen_tag = f" ⚠ Allergens: {', '.join(self._allergens)}" if self._allergens else ""
        return f"[STARTER] {self._name} — £{self._base_price:.2f}{sharing_tag}{allergen_tag}"

    def get_category(self) -> str:
        return "Starter"


class MainCourse(MenuItem):
    def __init__(self, item_id, name, base_price, description="",
                 allergens=None, cuisine_type: str = "British"):
        super().__init__(item_id, name, base_price, description, allergens)
        self._cuisine_type = cuisine_type

    def get_display_info(self) -> str:
        allergen_tag = f" ⚠ Allergens: {', '.join(self._allergens)}" if self._allergens else ""
        return f"[MAIN]    {self._name} ({self._cuisine_type}) — £{self._base_price:.2f}{allergen_tag}"

    def get_category(self) -> str:
        return "Main"


class Dessert(MenuItem):
    def __init__(self, item_id, name, base_price, description="",
                 allergens=None, is_vegan: bool = False):
        super().__init__(item_id, name, base_price, description, allergens)
        self._is_vegan = is_vegan

    def get_display_info(self) -> str:
        vegan_tag = " 🌱 VEGAN" if self._is_vegan else ""
        return f"[DESSERT] {self._name} — £{self._base_price:.2f}{vegan_tag}"

    def get_category(self) -> str:
        return "Dessert"


class Beverage(MenuItem):
    def __init__(self, item_id, name, base_price, description="",
                 allergens=None, temperature: str = "Cold", is_alcoholic: bool = False):
        super().__init__(item_id, name, base_price, description, allergens)
        self._temperature = temperature
        self._is_alcoholic = is_alcoholic

    def get_display_info(self) -> str:
        alc_tag = " 🍺 ALCOHOLIC" if self._is_alcoholic else ""
        return f"[DRINK]   {self._name} [{self._temperature}] — £{self._base_price:.2f}{alc_tag}"

    def get_category(self) -> str:
        return "Beverage"


# ────────────────────────────────────────────────────────────
# Composite Pattern — ComboMeal (Structural)
# Treats a set meal and individual items uniformly.
# ────────────────────────────────────────────────────────────
class ComboMeal(MenuItem):
    """
    Composite Pattern: a ComboMeal contains multiple MenuItems
    and behaves like a single MenuItem for pricing/display.
    """

    def __init__(self, item_id: str, name: str, discount_pct: float = 10.0):
        self._item_id = item_id
        self._name = name
        self._description = "Combo Meal"
        self._allergens: List[str] = []
        self._components: List[MenuItem] = []
        self._discount_pct = discount_pct

    def add_item(self, item: MenuItem):
        self._components.append(item)
        # Merge allergens
        for allergen in item.allergens:
            if allergen not in self._allergens:
                self._allergens.append(allergen)

    def get_net_price(self) -> float:
        total = sum(item.get_net_price() for item in self._components)
        return round(total * (1 - self._discount_pct / 100), 2)

    def get_display_info(self) -> str:
        lines = [f"[COMBO]   {self._name} — £{self.get_net_price():.2f} ({self._discount_pct:.0f}% off)"]
        for item in self._components:
            lines.append(f"            ↳ {item.name}")
        return "\n".join(lines)

    def get_category(self) -> str:
        return "Combo"

    def get_components(self) -> List[MenuItem]:
        return list(self._components)


# ────────────────────────────────────────────────────────────
# Decorator Pattern — Meal Customisation (Structural)
# ────────────────────────────────────────────────────────────
class MenuItemDecorator(MenuItem, ABC):
    """Base Decorator — wraps a MenuItem and delegates calls to it."""

    def __init__(self, wrapped: MenuItem):
        self._wrapped = wrapped
        self._item_id = wrapped.item_id
        self._name = wrapped.name
        self._description = wrapped.description
        self._allergens = wrapped.allergens

    def get_net_price(self) -> float:
        return self._wrapped.get_net_price()

    def get_category(self) -> str:
        return self._wrapped.get_category()

    def get_display_info(self) -> str:
        return self._wrapped.get_display_info()

    def print_receipt_line(self) -> str:
        return self._wrapped.print_receipt_line()


class AllergenFlagDecorator(MenuItemDecorator):
    """Adds a visible allergen warning to any menu item."""

    def __init__(self, wrapped: MenuItem, allergen: str):
        super().__init__(wrapped)
        self._flagged_allergen = allergen
        if allergen not in self._allergens:
            self._allergens = self._allergens + [allergen]

    def get_display_info(self) -> str:
        return self._wrapped.get_display_info() + f" ⚠ ALLERGEN FLAG: {self._flagged_allergen}"


class SpecialPrepDecorator(MenuItemDecorator):
    """Adds a special preparation note (e.g. 'extra spicy', 'gluten-free')."""

    def __init__(self, wrapped: MenuItem, prep_note: str, surcharge: float = 0.0):
        super().__init__(wrapped)
        self._prep_note = prep_note
        self._surcharge = surcharge

    def get_net_price(self) -> float:
        return round(self._wrapped.get_net_price() + self._surcharge, 2)

    def get_display_info(self) -> str:
        surcharge_text = f" (+£{self._surcharge:.2f})" if self._surcharge > 0 else ""
        return self._wrapped.get_display_info() + f" 📝 {self._prep_note}{surcharge_text}"

    def print_receipt_line(self) -> str:
        return f"  {self._wrapped.name} [{self._prep_note}]{'':>10} £{self.get_net_price():>6.2f}"


# ────────────────────────────────────────────────────────────
# Factory Method Pattern — MenuItemFactory (Creational)
# ────────────────────────────────────────────────────────────
class MenuItemFactory:
    """
    Factory Method: centralises creation of MenuItem objects.
    The type string determines which concrete class is instantiated.
    """

    @staticmethod
    def create(item_type: str, item_id: str, name: str,
               base_price: float, **kwargs) -> MenuItem:
        type_map = {
            "starter":  Starter,
            "main":     MainCourse,
            "dessert":  Dessert,
            "beverage": Beverage,
        }
        cls = type_map.get(item_type.lower())
        if cls is None:
            raise ValueError(f"Unknown menu item type: {item_type!r}. "
                             f"Valid types: {list(type_map.keys())}")
        return cls(item_id, name, base_price, **kwargs)
