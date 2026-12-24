"""Reusable record handling for the convoy toll."""


def parse_record(text):
    parts = text.split(",")
    if len(parts) != 2:
        raise ValueError("record")
    route, vehicles = parts
    if not route or not (
        1 <= len(vehicles) <= 3 and vehicles.isascii() and vehicles.isdecimal()
    ):
        raise ValueError("record")
    return route, int(vehicles)


def toll_for(text):
    route, vehicles = parse_record(text)
    return vehicles * len(route)
