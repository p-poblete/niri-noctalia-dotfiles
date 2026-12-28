# Prompt de dos líneas; colores ANSI de la terminal.
_ricing_prompt_update() {
    local previous_status=$?
    local branch
    _ricing_prompt_branch=''
    if command -v git >/dev/null 2>&1; then
        branch=$(git symbolic-ref --quiet --short HEAD 2>/dev/null) ||
            branch=$(git rev-parse --short HEAD 2>/dev/null) || branch=''
        if [[ -n $branch ]]; then
            _ricing_prompt_branch=" ·  $branch"
        fi
    fi
    local indicator='\[\e[34m\]'
    if (( previous_status != 0 )); then
        indicator='\[\e[31m\]'
    fi
    PS1='\n\[\e[34m\] \u\[\e[0m\] ·  \w\[\e[34m\]${_ricing_prompt_branch}\[\e[0m\]\n'
    PS1+="${indicator}"'╰─ ❯\[\e[0m\] '
    case $TERM in
        xterm*|rxvt*|alacritty)
            PS1='\[\e]0;\u@\h: \w\a\]'"$PS1" ;;
    esac
    return "$previous_status"
}
# Conservar hooks anteriores y evitar duplicarlos al recargar .bashrc.
if [[ ${PROMPT_COMMAND@a} == *a* ]]; then
    if [[ " ${PROMPT_COMMAND[*]} " != *'_ricing_prompt_update'* ]]; then
        PROMPT_COMMAND=(_ricing_prompt_update "${PROMPT_COMMAND[@]}")
    fi
elif [[ ${PROMPT_COMMAND-} != *'_ricing_prompt_update'* ]]; then
    PROMPT_COMMAND="_ricing_prompt_update${PROMPT_COMMAND:+; $PROMPT_COMMAND}"
fi
