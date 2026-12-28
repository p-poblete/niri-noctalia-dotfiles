# Editor sencillo para herramientas de terminal.
[[ $- == *i* ]] || return 0
if command -v micro >/dev/null 2>&1; then
    export EDITOR=micro
    export VISUAL=micro
fi
