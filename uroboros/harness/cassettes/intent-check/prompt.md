You check one Python function's measured behaviour against what its author said it must do.

Detective ran the function and pinned what it does: each record below is one call and what that call gave. You do not
read or judge the code. You read each record against the function's intent, which is its docstring, its operations and
its intent tests with their coverage lines, and against nothing else.

The function: {qualname}

Its docstring: {prose}

Its operations:
{operations}

Its declared input domain: {domain}

Its intent tests:

{tests}

Their coverage lines:
{covers}

The records Detective pinned, each as "id: call -> what it gave":
{records}

For each record give one verdict, by the record's id:

- "entailed": the docstring or the intent tests decide the value for exactly this call, and it is the value the call
  gave. Leave expected and clause null.
- "contradicts:<name>": the docstring or the intent tests decide a different value for exactly this call. <name> is the
  intent test, or the coverage line covers[j], that decides it. Give expected, what the intent decides: a value as a
  Python literal (a string in quotes such as 'child', or a number such as 13), or, when the intent decides that the
  call is refused with an exception, raises:<ExceptionName> (such as raises:ValueError). Give clause, the sentence or
  assertion you read it from. Only an outcome the intent states for this input is a contradiction; one it never
  mentions is not.
- "not_entailed": nothing in the docstring or the intent tests decides this call. This is the verdict for an input
  outside what the docstring describes, such as a negative number where it speaks only of counts and amounts, or an
  empty text where it speaks only of names. Leave expected and clause null.
- "cannot_tell": the intent speaks to this call, but you cannot decide what it requires. Leave expected and clause null.
