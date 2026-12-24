"""Count the whole sheets needed for a postcard order."""

def sheets(postcards):
    """We print seventeen postcards on each sheet. Tell me how many whole sheets to pull for an order. An empty order needs no paper. Even one extra postcard means starting another sheet. Our order counts are nonnegative whole numbers and the answer must stay exact for very large orders.

    Operations:
        ARITHMETIC: number of whole sheets consumed
    """
    return (postcards + 16) // 17
