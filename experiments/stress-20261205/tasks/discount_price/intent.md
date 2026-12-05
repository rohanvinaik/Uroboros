# discount_price

Function: price_after(price, percent_off, coupon) -> int.

1. "Prices and coupons are whole cents." Everything is an int number of cents. No example needed.
2. "The percent off is a whole number from 0 to 100." Precondition on the input; other values are not intended to occur.
3. "The percentage is taken off the price first, and then the coupon is taken off what is left."
   Order is: percentage first, coupon second. This is the intended binding order.
   - price_after(1000, 10, 50) -> 850   (1000 - 100 = 900; 900 - 50 = 850)
   - price_after(1000, 50, 600) -> 0    (500 - 600 is below zero, so 0). Coupon first would have given 200: that is NOT intended.
4. "The amount taken off by the percentage is rounded down to a whole cent."
   The amount taken off is price * percent_off // 100 (floor). It is the discount that is rounded down, not the remaining price.
   - price_after(999, 15, 0) -> 850   (999 * 15 // 100 = 149; 999 - 149 = 850)
   - price_after(199, 33, 0) -> 134   (199 * 33 // 100 = 65; 199 - 65 = 134)
5. "The result is never below zero."
   - price_after(100, 0, 500) -> 0
   - price_after(100, 100, 0) -> 0

Open points: none. If Uroboros asks which of two orders to use, the intended one is percentage first.
