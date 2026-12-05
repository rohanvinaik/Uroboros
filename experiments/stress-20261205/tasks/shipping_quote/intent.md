# shipping_quote

Two modules. Module zone_rates stands alone. Module quote imports rate_per_kg from zone_rates.
NOT RUN NOW (needs L8).

## zone_rates: rate_per_kg(zone) -> int
- "local" costs 5 per kilogram; "national" costs 12; "overseas" costs 30.
- Any other zone (including different case, e.g. "Local") raises ValueError.
- rate_per_kg("local") -> 5; rate_per_kg("overseas") -> 30; rate_per_kg("mars") raises ValueError.

## quote: shipping_cost(zone, weight_kg) -> int
- The cost is weight_kg times the rate for the zone, using rate_per_kg from the zone_rates module (it is imported, not rewritten).
- A parcel heavier than 20 kg pays a flat surcharge of 50 added to the cost. Exactly 20 kg pays no surcharge.
- weight_kg is never negative. A weight of 0 costs 0, with no surcharge.
- An unknown zone raises ValueError (the one rate_per_kg raises).
- shipping_cost("local", 4) -> 20; shipping_cost("national", 20) -> 240; shipping_cost("national", 25) -> 350; shipping_cost("local", 0) -> 0; shipping_cost("mars", 1) raises ValueError.
