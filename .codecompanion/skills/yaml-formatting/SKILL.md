---
name       : yaml-formatting
description: Rules used to format yaml files
---

# Anchors and aliases

- When multiple fields are identical use anchors, i.e. do not do:

```yaml
a:
    alpha: 1
    beta : 2
b:
    alpha: 1
    beta : 2
c:
    alpha: 1
    beta : 2
```

instead do:

```yaml
a: &a
    alpha: 1
    beta : 2
b:
    <<: *a
c:
    <<: *a
```

- Whenever you find anchors declared at top level, replace them, i.e. when you see:

```yaml
generic: &a
    alpha: 1
    beta : 2

a:
    <<: *a
b:
    <<: *a
c:
    <<: *a
```

replace it with:

```yaml
a: &a
    alpha: 1
    beta : 2
b:
    <<: *a
c:
    <<: *a
```

Because these configuration will be loaded with pydantic with `extra='ignore'`

# Readability

- Use alignment to increase redability, e.g. do not do:

```yaml
alpha: 1
beta: 2
upsilon: 3
eta: 4
```

do:

```yaml
alpha  : 1
beta   : 2
upsilon: 3
eta    : 4
```

