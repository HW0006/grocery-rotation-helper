# Grocery Rotation Helper

A Claude connector for people who buy the same groceries in rotation. Ask Claude what's next, whether it fits your budget, and what to remove if it doesn't.

**It plans. You place the order.** It never logs in to a store, fills a cart, buys anything or looks up live prices. Your plan is one file on your computer: `.grocery-rotation-helper/plan.json` in your home folder. What you ask about it is part of your Claude chat, like anything else you type.

Not affiliated with any grocery store.

## Install (Claude desktop app)

1. Download `grocery-rotation-helper.mcpb`.
2. In Claude, open **Settings > Desktop app**, then click **Manage** next to Extensions. In some versions this is **Settings > Extensions**.
3. Drag the file onto that page and click **Install**.
4. Start a new chat and ask: **"What's my next grocery order?"**

The first start needs internet so Claude can set up Python for it.

## Make it yours

It starts with made-up baskets. Tell Claude:

- "Reset my grocery plan to empty."
- "My store is Corner Market, my budget is $80, and I shop every 7 days starting Friday."
- "Add 2 oat milks at $4.99 to Basket A."
- "If Basket A is over budget, remove the oat milk first."

## Develop

    python3 -m venv .venv
    .venv/bin/pip install "mcp>=1.10,<2"
    .venv/bin/python tests/test_server.py

Package it again after a change:

    rm -f grocery-rotation-helper.mcpb
    zip -X grocery-rotation-helper.mcpb manifest.json pyproject.toml icon.png README.md src/server.py src/sample.json
