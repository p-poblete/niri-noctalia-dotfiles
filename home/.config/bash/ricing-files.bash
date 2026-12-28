# Listados interactivos con eza. `command ls` conserva GNU ls.
[[ $- == *i* ]] || return 0
command -v eza >/dev/null 2>&1 || return 0
alias ls='eza --grid --group-directories-first --icons=auto --color=auto'
alias ll='eza --long --all --group-directories-first --icons=auto --color=auto --header --time-style=long-iso'
alias la='eza --grid --all --group-directories-first --icons=auto --color=auto'
alias l='eza --grid --classify=auto --group-directories-first --icons=auto --color=auto'
