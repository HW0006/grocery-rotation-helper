"""Grocery Rotation Helper: a local MCP server.
It reads and writes one file on this computer and never contacts a store."""
import json
from datetime import date, timedelta
from pathlib import Path
from typing import Literal
from urllib.parse import quote_plus

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

DATA = Path.home() / ".grocery-rotation-helper" / "plan.json"
SAMPLE = Path(__file__).with_name("sample.json")
mcp = FastMCP("grocery-rotation-helper")


def tool(title, read_only=False, destructive=False):
    return mcp.tool(title=title, annotations=ToolAnnotations(
        title=title, readOnlyHint=read_only, destructiveHint=destructive, openWorldHint=False))


def sample_plan():
    plan = json.loads(SAMPLE.read_text(encoding="utf-8"))
    plan["first_order"] = (date.today() + timedelta(days=2)).isoformat()
    return plan


def load():
    if not DATA.exists():
        save(sample_plan())
    return json.loads(DATA.read_text(encoding="utf-8"))


def save(plan):
    DATA.parent.mkdir(parents=True, exist_ok=True)
    DATA.write_text(json.dumps(plan, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def next_order(plan, today):
    """Date and basket of the next order on or after `today`."""
    first, step = date.fromisoformat(plan["first_order"]), plan["every_days"]
    names = list(plan["baskets"])
    n = max(0, -((first - today).days // step))
    return first + timedelta(days=n * step), names[n % len(names)]


def get_basket(plan, name):
    for key, basket in plan["baskets"].items():
        if key.lower() == name.lower():
            return key, basket
    raise ValueError(f"No basket called '{name}'. Baskets: {', '.join(plan['baskets']) or 'none yet'}")


def find(items, name):
    """Find one item by full name or an unambiguous part of it."""
    hits = [i for i in items if name.lower() in i["name"].lower()]
    hits = [i for i in hits if i["name"].lower() == name.lower()] or hits
    if len(hits) != 1:
        names = ", ".join(i["name"] for i in hits or items)
        raise ValueError(f"'{name}' matches {len(hits)} items. Choose one of: {names}")
    return hits[0]


def check(qty=None, price=None):
    if (qty is not None and qty <= 0) or (price is not None and price < 0):
        raise ValueError("Quantity must be above 0 and price can't be negative.")


def cost(items):
    return round(sum(i["qty"] * i["price"] for i in items), 2)


def removals(basket, limit):
    """Take items off in remove_first order until the cost fits `limit`."""
    items = [dict(i) for i in basket["items"]]
    removed = []
    for name in basket["remove_first"]:
        if cost(items) <= limit:
            break
        item = find(items, name)
        if item["unit"] == "ct" and item["qty"] > 1:
            item["qty"] -= 1
            removed.append(f"1 of the {name}")
        else:
            items.remove(item)
            removed.append(name)
    return removed, cost(items)


@tool("Show grocery order", read_only=True)
def get_order(basket: str = "", fees_and_tip: float = 0) -> str:
    """Show the next grocery order: date, basket, checklist, and cost against the budget.
    Leave basket empty for the next scheduled one. Pass fees_and_tip (fees + tax + tip) if known.
    This is a planner: the user places the order with the store themselves."""
    plan = load()
    if not plan["baskets"]:
        return "The plan is empty. Add items with add_item to create the first basket."
    when, due = next_order(plan, date.today())
    name, chosen = get_basket(plan, basket or due)
    lines = [f"Store: {plan['store']}", f"Next order: {when:%a, %b %d, %Y} = {due}",
             f"Showing: {name} (all baskets: {', '.join(plan['baskets'])})", ""]
    for i in chosen["items"]:
        label = i["name"]
        if plan["search_url"]:
            label = f"[{label}]({plan['search_url'].replace('{item}', quote_plus(i['name']))})"
        lines.append(f"- [ ] {i['qty']:g} {i['unit']} {label} ${i['qty'] * i['price']:.2f}"
                     + (f" (backup: {i['backup']})" if i["backup"] else ""))
    items, budget = cost(chosen["items"]), plan["budget"]
    total = round(items + fees_and_tip, 2)
    lines += ["", f"Items at last known prices: ${items:.2f}",
              "Fees, tax and tip: " + (f"${fees_and_tip:.2f}" if fees_and_tip else "not included"),
              f"Total: ${total:.2f} of ${budget:.2f}"]
    if total > budget:
        removed, left = removals(chosen, round(budget - fees_and_tip, 2))
        new_total = round(left + fees_and_tip, 2)
        lines.append(f"Over by ${total - budget:.2f}. Remove: {', '.join(removed) or 'nothing chosen yet'}."
                     f" New total: ${new_total:.2f}" + (" (still over)" if new_total > budget else ""))
    if plan["delivery"]:
        lines.append(f"Delivery: {plan['delivery']}")
    return "\n".join(lines)


@tool("Update grocery item")
def update_item(basket: str, name: str, qty: float | None = None,
                price: float | None = None, backup: str | None = None) -> str:
    """Change an item's quantity, price (per ct or per lb) or backup. Part of the name is enough."""
    check(qty, price)
    plan = load()
    key, chosen = get_basket(plan, basket)
    item = find(chosen["items"], name)
    item.update({k: v for k, v in {"qty": qty, "price": price, "backup": backup}.items() if v is not None})
    save(plan)
    return f"{key}: {item['qty']:g} {item['unit']} {item['name']} at ${item['price']:.2f} each"


@tool("Add grocery item")
def add_item(basket: str, name: str, price: float, qty: float = 1,
             unit: Literal["ct", "lb"] = "ct", backup: str = "") -> str:
    """Add an item. Price is per ct or per lb. A new basket name creates that basket at the end of the rotation."""
    check(qty, price)
    plan = load()
    key = next((k for k in plan["baskets"] if k.lower() == basket.lower()), basket)
    chosen = plan["baskets"].setdefault(key, {"items": [], "remove_first": []})
    if any(i["name"].lower() == name.lower() for i in chosen["items"]):
        raise ValueError(f"{name} is already in {key}. Use update_item.")
    chosen["items"].append({"name": name, "qty": qty, "unit": unit, "price": price, "backup": backup})
    save(plan)
    return f"Added {name} to {key}"


@tool("Remove grocery item", destructive=True)
def remove_item(basket: str, name: str) -> str:
    """Remove an item for good. Removing the last item also removes the basket."""
    plan = load()
    key, chosen = get_basket(plan, basket)
    item = find(chosen["items"], name)
    chosen["items"].remove(item)
    chosen["remove_first"] = [n for n in chosen["remove_first"] if n != item["name"]]
    if not chosen["items"]:
        del plan["baskets"][key]
    save(plan)
    return f"Removed {item['name']} from {key}"


@tool("Choose what to remove first")
def set_remove_first(basket: str, names: list[str]) -> str:
    """Set which items to drop, in order, when a basket is over budget."""
    plan = load()
    key, chosen = get_basket(plan, basket)
    chosen["remove_first"] = list(dict.fromkeys(find(chosen["items"], n)["name"] for n in names))
    save(plan)
    return f"{key}, remove first: {', '.join(chosen['remove_first']) or 'nothing'}"


@tool("Update grocery settings")
def update_settings(store: str | None = None, budget: float | None = None, first_order: date | None = None,
                    every_days: int | None = None, delivery: str | None = None,
                    search_url: str | None = None) -> str:
    """Change the store name, budget, first order date, days between orders or delivery preference.
    search_url is optional: an https search link with {item} where the item name goes, or "" for no links."""
    if (budget is not None and budget <= 0) or (every_days is not None and every_days < 1):
        raise ValueError("Budget must be above 0 and every_days must be at least 1.")
    if search_url and not (search_url.startswith("https://") and "{item}" in search_url):
        raise ValueError("search_url must start with https:// and contain {item}.")
    plan = load()
    changes = {"store": store, "budget": budget, "first_order": first_order and first_order.isoformat(),
               "every_days": every_days, "delivery": delivery, "search_url": search_url}
    plan.update({k: v for k, v in changes.items() if v is not None})
    save(plan)
    return "\n".join(f"{k}: {plan[k]}" for k in changes)


@tool("Reset grocery plan", destructive=True)
def reset_plan(start_with: Literal["sample", "empty"]) -> str:
    """Erase the whole plan and start with the sample baskets or with none. Confirm with the user first."""
    plan = sample_plan()
    if start_with == "empty":
        plan.update(store="My store", baskets={})
    save(plan)
    return f"Plan reset ({start_with})."


if __name__ == "__main__":
    mcp.run()
