# Templates

Templates define the content. Python supplies the data.

Use Python's standard-library `string.Template` with `$variable` placeholders. Supply values using `Template.substitute()`.

Do not use regular expressions to parse or rewrite template content, discover placeholders, or perform substitutions.

# Negative Constraints

Agents are strictly forbidden from using regular expressions unless explicitly authorized by the human.
