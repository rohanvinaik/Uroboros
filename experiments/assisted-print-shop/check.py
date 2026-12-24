"""Independent acceptance. A sheet count is correct exactly when it covers the order and one fewer cannot."""
import importlib.util
import sys

spec = importlib.util.spec_from_file_location("press", sys.argv[1])
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
function = getattr(module, sys.argv[2])
orders = sorted(set(range(4097)) | {17 * 2**k + delta for k in (53, 64, 128, 1024) for delta in (-1, 0, 1)})
for order in orders:
    count = function(order)
    assert type(count) is int and count >= 0
    assert order <= 17 * count
    assert count == 0 or 17 * (count - 1) < order
print(f"{len(orders)} orders passed")
