# 60-second demo

**Before you record:** start a new chat in the Claude desktop app and type "Reset my grocery plan to the sample." Then start another new chat, so the recording begins clean. Press Shift + Command + 5 to record your screen.

Claude's wording will vary, but the numbers should match.

| Time | Type this | What you should see | Say this |
|---|---|---|---|
| 0:00 | (nothing yet) | An empty chat | "I buy the same groceries in rotation, and I keep going over budget. So I built a Claude connector for it." |
| 0:10 | What's my next grocery order? | Basket A, a checklist, $50.00 of $60 | "It knows which basket is next and what it costs." |
| 0:25 | Fees and tip are $12. Am I under budget? | $62.00, over by $2. Remove one lentil soup, new total $58.00 | "It tells me exactly what to take out." |
| 0:40 | Avocados are $2 now in Basket A. What's my total with the $12? | $63.50, or $59.50 after removing one lentil soup | "I tell it when a price changes, and it remembers." |
| 0:52 | (nothing) | The answer stays on screen | "Claude plans. I place the order. It never touches my store account." |

## If someone asks

- **Why doesn't it order for you?** Stores can restrict automated use of customer accounts, and I want a person to approve spending.
- **Where is the data?** The plan is one file on your computer. What you ask about it is part of your Claude chat.
- **How does it work?** It's a small MCP server in Python with seven tools. Claude picks the tool, and the code does the math.
