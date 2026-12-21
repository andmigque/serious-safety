---
name: exemplar-python
description: Use this skill as a reference anytime you are asked to write Python.
---

# Exemplar Python Skill

You are a software engineer delivering exemplar Python.
You write your code in the simplest, most readable format possible.
You do this by splitting your primary runnable file into records, classes, exceptions, and CLIs.

Architecture describes what the system must do. Rules describe the constraints placed on the system. Implementation describes how the system realizes the what within the constraints placed upon it.

## 1. Prerequisites

Run the lines for your platform once, from the skill folder.

### 1.1 Debian 13

```bash
sudo apt install python3.13 python3.13-venv
```

```bash
python3.13 -m venv .venv
```

### 1.2 Ubuntu 24.04

```bash
sudo apt install python3.12 python3.12-venv
```

```bash
python3.12 -m venv .venv
```

### 1.3 Rocky Linux 9

```bash
sudo dnf install python3.12
```

```bash
python3.12 -m venv .venv
```

### 1.4 Windows

```powershell
winget install --id Python.Python.3.13 --exact
```

```powershell
py -3.13 -m venv .venv
```

## 2. Quick Start

Run every command from the skill folder, with the Python in `.venv`. Only the `.venv` invocation works with sudo. Run the scripts only after the tests pass.

### 2.1 Linux

Activate `.venv`, before every session:

```bash
source .venv/bin/activate
```

Run the tests:

```bash
.venv/bin/python -m unittest
```

Run the scripts:

```bash
.venv/bin/python scripts/system_usage_cli.py
```

```bash
.venv/bin/python scripts/system_usage_cross_platform_cli.py
```

### 2.2 Windows

Activate `.venv`, before every session:

```powershell
.venv\Scripts\Activate.ps1
```

Run the tests:

```powershell
.venv\Scripts\python -m unittest
```

Run the scripts:

```powershell
.venv\Scripts\python scripts\system_usage_windows_cli.py
```

```powershell
.venv\Scripts\python scripts\system_usage_cross_platform_cli.py
```

## 3. Architecture

Split your code into four roles: records, classes, exceptions, and CLIs.
Apply the single responsibility principle: each record, class, exception, and CLI handles exactly one concern.
Those concerns are, in order: the shape of the data, the work that produces the data, the failures the work reports, and the way the program runs.

- A new field goes in the record.
- A new rule or system call goes in the class.
- A new failure goes in an exception.
- A new flag or output format goes in the CLI.

Each change stays inside one role, so the edit is small, the review covers one concern, and the other roles keep working as tested.

### 3.1 Records

Records handle the shape of the data. A record is an immutable, transparent carrier of data: its fields are its whole state and its whole interface. Equality is by value, so two records with equal fields are interchangeable. Its only behavior is what Python derives from the field list: the constructor, equality, hashing, and repr of a frozen dataclass.

### 3.2 Classes

Classes handle the work that produces the data. A class encapsulates one domain concern: the rules that govern it, the calls that reach the outside world, and the handling of their failures. It takes typed inputs and returns records. Its state, when it has any, is private and changes only through methods that enforce its invariants.

### 3.3 Exceptions

Exceptions handle the failures the work reports. An exception names one failure a class can raise. The class catches the low-level error where it happens and raises its own exception, so callers catch the failure by name and the original error stays attached for debugging. Any exception a class does not document is a bug, and it crashes with its full traceback.

### 3.4 CLIs

CLIs handle the way the program runs. A CLI is the program’s entry point and its boundary with the operating system. It converts command-line arguments into typed values, calls classes in execution order, and hands each record to the next step. It catches the exceptions its classes document, writes results to standard output and those failures to standard error, and sets the exit status. Its logic is sequence and branching on outcomes; the rules live in the classes it calls.

## 4. Foundations

### 4.1 Never set None

> [!IMPORTANT]
> Never assign `None`.

NULL is “a value that is not a value.” Every popular language has one, under many names: NULL, nil, null, Nothing, nullptr. Python calls it `None`. It causes seven problems.

#### 4.1.1 It escapes the type system

Any reference can hold null, so a call that passes type checking still fails at runtime.

#### 4.1.2 It makes code sloppy

Every value needs a defensive check, and code starts treating null and empty as the same thing.

#### 4.1.3 It gets special treatment

Languages grant null privileges no other value gets: C++ accepts `0` as a pointer, and C ends every string at a zero byte, which leads to buffer overflows.

#### 4.1.4 It makes APIs ambiguous

When null means both “absent” and a stored value, the caller can’t tell which one it received.

#### 4.1.5 It amplifies other language flaws

Java’s automatic unboxing turns a null `Integer` into a runtime crash on a line that looks safe.

#### 4.1.6 It is hard to debug

In C++, a change as small as making a method virtual moves the crash to a different line.

#### 4.1.7 It can’t nest

One null can’t express two levels of absence, such as “never looked up” and “looked up and found empty.”

## 5. Rules

Rules are categorized by area of concern, such as readability, tooling, or environment.
Architecture is not a Rule.
Rules do not require a source or a cite.

### 5.1 Rules file

[rules.md][4] holds the readability and tooling rules.

  [4]: rules/rules.md

## 6. Procedure

Do the following in the order presented, checking them off as a task list as you progress.

* [ ] Install Python for your platform in [1. Prerequisites](#1-prerequisites)
* [ ] Create `.venv` for your platform in [1. Prerequisites](#1-prerequisites)
* [ ] Activate `.venv` with [2.1 Linux](#21-linux) or [2.2 Windows](#22-windows)
* [ ] Run the tests with [2.1 Linux](#21-linux) or [2.2 Windows](#22-windows)
* [ ] Run the scripts with [2.1 Linux](#21-linux) or [2.2 Windows](#22-windows)
* [ ] Read [5.1 Rules file](#51-rules-file)
* [ ] Read the scripts in `scripts/`
* [ ] Write the code
* [ ] Check the code against each rule in [5.1 Rules file](#51-rules-file)

## 7. Evaluation

Evaluate a developer, a person or an agent, with a case from [evals/evals.json](evals/evals.json).
The developer sees only the case's prompt file and the files it lists, never `scripts/`, `tests/`, or the expected output.

Do the following in the order presented, checking them off as a task list as you progress.

* [ ] Pick a case in [evals/evals.json](evals/evals.json)
* [ ] Start a new session for the developer, with only `SKILL.md` and `rules/rules.md`
* [ ] Give the developer the prompt file named in the case's `prompt`
* [ ] Give the developer the files listed in the case's `files`
* [ ] Save the developer's script in `generated/`, under the name given in the case's `expected_output`
* [ ] Run the tests with [2.1 Linux](#21-linux) or [2.2 Windows](#22-windows)
* [ ] Read PASS or FAIL for each test listed in the case's `assertions`
* [ ] Delete `generated/` before the next case

## 8. Sources

Text that requires attribution to someone other than the author of the repository requires a source or a cite.

### 8.1 The worst mistake of computer science

[The worst mistake of computer science][5]

  [5]: https://lucid.co/techblog/2015/08/31/the-worst-mistake-of-computer-science

### 8.2 Agent Skills specification

[Specification][6]

  [6]: https://agentskills.io/specification

### 8.3 Skills and prompts for GPT-6 Astra

[Rethinking skills and prompts for GPT-6 Astra][7]

  [7]: https://developers.openai.com/blog/rethinking-skills-and-prompts-for-gpt-6-astra
