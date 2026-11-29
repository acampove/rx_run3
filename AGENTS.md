# Project Instructions

## Temporary files

- Leave temporary/intermediate files in `./pi/tmp/`. This includes:
    - Summaries of code reviews
    - Error messages

do not leave them in the root of the package.

## Interaction with user

- When the user starts its interaction with `Q:`, the user expects and answer, i.e.

```markdown
Q: What time is it?
LLM: It is 3:23
```
The output is a string, ideally a short and simple string. You won't call any tool.

- The replies have to be short. Avoid one page replies when one sentence is enough.
- When the user asks a question, the user expects a reply, e.g:

```markdown
User: Why did you write a function to coerce that type? Won't pydantic do the coertion automatically?
```

do:

```markdown
Agent: Because I thought pydantic did not coerce types automatically
```

Do not do:

```markdown
Agent: **No reply, just show a code diff**
```

or:

```markdown
Agent: **Shows 10 pages of text, most of it irrelevant**
```

the responses need to:

- Address the question
- Be short
- Be relevant
## Generic code design guidelines

- Write tests for new functionality.
- Do not use magic numbers or magic strings, whenever a
non-trivial value (non-zero, not one, etc) is needed

## Skills

- There are language specific skills available that you should consult before
changing existing code, e.g.:

| Skill | Description |
|---|---|
| `python-*` | Specifies formatting and generic design guidelines for Python code. |
| `bash-design` | Specifies generic Bash script design guidelines. |
|`yaml-design` | Guidelines for how to create `yaml` files |
- Do not use existing code as a standard for new code, use the skills.

# Agents

The agents are in `.pi/agents/*.md` and they are meant to be used, unless told otherwise. e.g.

```markdown
User: Can you do code review?
Agent: Use the `reviewer.md` agent.
```


## Workflow
- Before editting any piece of code, run pyrefly and ruff on it with the configuration
in `pyrefly.toml` and `ruff.toml`. Store the diagnostics.
- Once the changes have been approved, look for comments starting with `REVIEW:`. 
Those are meant to contain instructions for further changes in the code. 
    - Implement those changes
    - Remove the review comments
    - present the updated code for further approval
- After editting any piece of code, run pyrefly and ruff on it with the configuration
in `pyrefly.toml` and `ruff.toml`. Diff with the diagnostics stored originally in order
to find breaking changes.
- Do not attempt fixing static type checker errors that were already present.
- Remove unused imports if any was found.
- Run relevant tests after modifying code.

## Code navigation and editing

- All the code that you need to acces is inside this project. NEVER attempt to read
code outside the project.
- To inspect a dependency, run it in the project environment, e.g.
```bash
pixi run python -c "import pydantic; print(pydantic.__file__)"
```
  instead of searching the filesystem.
- Use `rg` (ripgrep) instead of `grep` for text and code search.
- Use `fd` instead of `find`
- When grepping over the repository execute:
```bash
git grep -n "string" -- "*.{EXTENSION}"
```
which will show you only files that are tracked with git of a given extension.
- Do not read entire files when a symbol overview or a 
  single symbol body is enough.
