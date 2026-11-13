---
name       : toy plot configs 
description: Skill controlling how to build configuration files for plotting toys 
---

# Skill: Adding Fit Parameter Plots to rk_central.yaml

This skill documents the procedure to add new variables (yields, scales, and combinatorial background parameters) from a fit `result.json` into the toys plotting configuration file `src/fitter/src/fitter_data/toys/plots/rk_central.yaml`.

## Steps

1. **Identify parameters from fit results:**
   Inspect `/home/acampove/RX/fits/data/nll_rk/nominal/default_default_all/rare/central/result.json` for target parameters (such as yields `yld_*`, scales `s_*`, and combinatorial background parameters like `ap_hypexp_*`, `bt_hypexp_*`, `c_exp_*`).

2. **Determine binning ranges:**
   Calculate appropriate ranges based on the parameter `value` and its `error` (e.g., around `value ± 5 * error` or appropriately fitted bounds).

3. **Format LaTeX labels:**
   - Yields for $ee$ vs $\mu\mu$: `$N_{\text{comb}, ee}^{R_K}$`, `$N_{\text{comb}, \mu\mu}^{R_K}$`, etc.
   - Scales: `$s_{\text{decay latex}}$` using component definitions.
   - Combinatorial background parameters: `$\alpha_{\text{comb}, ee}$`, `$\beta_{\text{comb}, ee}$`, `$c_{\text{comb}, \mu\mu}$`.
   - The latex describing different components lives in `components.py`

4. **Update `rk_central.yaml`:**
   - Under `plots`: Add `{param}_val` with `binning`, `yscale: 'linear'`, and `labels`.
   - Under `plugin: pulls`: Add `{param}_pul: {}`.
   - Under `summary: pulls`: Add `- {param}_pul`.
   - Under `summary: median`: Add `- {param}_val`.
