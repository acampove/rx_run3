---
name       : bash-design 
description: Skill used to specify how bash scripts should be written
---

- Scripts should provide a help menu using getopts, e.g.:

```bash
#######################################
# Print an error message to STDERR.
# Arguments:
#   Message to print.
# Outputs:
#   Writes the message to STDERR.
#######################################
err() {
  echo "[$(date +'%Y-%m-%dT%H:%M:%S%z')]: $*" >&2
}

#######################################
# Parse the script's command line options.
# Globals:
#   install, purge, type, start, remote, dry, log, kind
# Arguments:
#   The script's options, passed as "$@".
# Outputs:
#   Writes usage and error messages to STDERR on invalid input.
#######################################
get_args() {
  install=0
  purge=0
  type=all
  start=UNSET
  remote=origin
  dry=0
  log=0
  kind=

  local option
  OPTIND=1

  while getopts :hk:i:p:t:s:r:d:l: option; do
    case "${option}" in
      h)
        display_help
        exit 0
        ;;
      k) kind="${OPTARG}" ;;
      i) install="${OPTARG}" ;;
      p) purge="${OPTARG}" ;;
      t) type="${OPTARG}" ;;
      s) start="${OPTARG}" ;;
      r) remote="${OPTARG}" ;;
      d) dry="${OPTARG}" ;;
      l) log="${OPTARG}" ;;
      :)
        err "$0: option -${OPTARG} requires an argument"
        display_help >&2
        exit 1
        ;;
      \?)
        err "$0: invalid option -${OPTARG}"
        display_help >&2
        exit 1
        ;;
    esac
  done
}
```

- Script should use:

```bash
set -e          # exit when a command fails
set -u          # error on unset variables
set -o pipefail # a pipeline fails if any stage fails
```

- Scripts should use `#!/usr/bin/env bash` as a shebang

