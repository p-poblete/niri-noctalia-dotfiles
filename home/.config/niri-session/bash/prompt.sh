# Liquid Glass: prompt al estilo del Terminal de macOS, en una línea:
#   usuario@equipo carpeta (rama) %
# Sustituye solo en este tema a _ricing_prompt_update (~/.config/bash/ricing-prompt.bash),
# conservando rama de git, «%» rojo si el último comando falló y título de ventana.
_ricing_prompt_update() {
    local previous_status=$?
    local branch=''
    _ricing_prompt_branch=''
    if command -v git >/dev/null 2>&1; then
        branch=$(git symbolic-ref --quiet --short HEAD 2>/dev/null) ||
            branch=$(git rev-parse --short HEAD 2>/dev/null) || branch=''
        [[ -n $branch ]] && _ricing_prompt_branch=" ($branch)"
    fi
    local mark='\[\e[0m\]'
    (( previous_status != 0 )) && mark='\[\e[31m\]'
    PS1='\[\e[90m\]\u@\h\[\e[0m\] \[\e[1;34m\]\W\[\e[0m\]\[\e[35m\]${_ricing_prompt_branch}\[\e[0m\]'
    PS1+=" ${mark}"'%\[\e[0m\] '
    case $TERM in
        xterm*|rxvt*|alacritty) PS1='\[\e]0;\u@\h: \w\a\]'"$PS1" ;;
    esac
    return "$previous_status"
}
