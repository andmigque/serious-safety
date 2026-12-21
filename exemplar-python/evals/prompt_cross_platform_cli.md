```markdown
# Task

Write a complete, runnable Python file for the input I provide, guided by the `exemplar-python` skill in your context.

- **If no input is included in this message**: Briefly confirm you are ready and ask for my input and expected behavior without writing code yet.
- **If an input is included in this message (or once I share it in the next turn)**: Proceed directly to writing the Python solution.

## Guidelines

- **Design from the input**: Build a clean CLI script tailored to the input using `exemplar-python`, defaulting to the Python standard library unless external packages are necessary.
- **Handle ambiguity explicitly**: If the input leaves edge cases, validation rules, or output formatting open, choose sensible defaults and list those assumptions briefly rather than stalling on minor questions.
- **Output format**: Return the complete, runnable Python script in a single Python code block, followed by a command-line example running it against the input.

Think before answering (take time to reason through this carefully).

***

Assumed: The `exemplar-python` skill is already in context, both the Linux and Windows versions of `system_usage_cli.py` already exist in context, you may either include your input in the same message as this prompt or send it in the next message, and you want a single-file standard-library Python CLI script as the output.

## Input

Combine the Windows and Linux `system_usage_cli.py` implementations:
- Keep the same entry point method names, common inputs and outputs, and a unified return interface across both platforms.
- Put a fast OS check branch at the very start of each method's executable path that routes to `_method_name_windows` and `_method_name_linux`.
- Include IDE-completion-ready docstrings on private methods as well.

Begin.

```
