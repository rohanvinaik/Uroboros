# bill_total

Function: bill_total(bill, tax_percent, tip_percent) -> int.

1. "The bill is in whole cents." int cents.
2. "The tax is a percentage of the bill, rounded down." tax = bill * tax_percent // 100.
3. "The tip is a percentage of the bill, rounded down."
   DELIBERATELY OPEN: "the bill" could be the bill before tax or the bill with tax. INTENDED: the bill before tax, the original bill argument.
   The tip does not include the tax.
   - bill_total(1000, 10, 20) -> 1300   (tax 100, tip 200). Tip on the taxed amount (220) is NOT intended.
4. "The total is the bill plus the tax plus the tip."
   - bill_total(999, 7, 15) -> 1217   (tax 999*7//100 = 69; tip 999*15//100 = 149; 999 + 69 + 149 = 1217)
   - bill_total(0, 10, 10) -> 0
   - bill_total(500, 0, 0) -> 500

Whenever Uroboros asks about what the tip is a percentage of: choose the reading where it is the original bill before tax.
