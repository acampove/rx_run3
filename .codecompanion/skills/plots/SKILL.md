---
name       : plots 
description: Skill used to define how plots should be made 
---

# General

- Use the LHCb style for plots, when made from a CLI, e.g.

```python
plt.style.use(mplhep.style.LHCb2)
```

- Use size `15,10` for horizontal plots and `12,10` for vertical ones.
- Add vertical grids to vertical plots and both vertical and horizontal to horizontal plots

# Latex

The following conversions should be followed for latex:

- `q2bin` is $q^2$
- `rk`, `rkst`, `rx` all of them are projects and the latex representation should be taken from the Project enum defined in `rx_common/src/projects.py`

# Saving

- Plots should be saved to PNG format
- When you save anything, print a message with the logger, like:

```
Saving to: /some/directory/plot.png
```

# Colors

- Use colors in this order:

- Blue
- Red
- Green
- Orange

after that, pick whatever is more visible

- Use `alpha = 0.8`

# Data sources

## Pandas

- Use `group_by` to get data categories instead of using constants for the categories
