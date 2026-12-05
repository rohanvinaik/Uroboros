# min_stack

Class MinStack.

Sequence: push(5); push(3); push(3); size() -> 3; smallest() -> 3; peek() -> 3; pop() -> 3; smallest() -> 3 (one 3 remains); pop() -> 3; smallest() -> 5; pop() -> 5; size() -> 0.
Then pop(), peek() and smallest() each raise IndexError. size() on the empty stack is 0, no exception.
After popping the smallest value, smallest() reflects the remaining values only: on a fresh stack push(2); push(7); pop() -> 7; smallest() -> 2; pop() -> 2; smallest() raises IndexError.
Negative integers are allowed: push(-4); push(1); smallest() -> -4.
No open points.
