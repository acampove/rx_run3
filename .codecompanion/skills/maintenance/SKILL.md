---
name       : maintenance 
description: Skill used to run project maintenance
---

# Hooks

- When instructed to update hooks, run:

```bash
pre-commit autoupdate
```

and then run:

```bash
pre-commit validate-config && pre-commit install
```

- When instructed to add a hook, first check if the hook
already exists that does the job. Otherwise start writting the code. 
The custom project hooks are in `.hooks`

