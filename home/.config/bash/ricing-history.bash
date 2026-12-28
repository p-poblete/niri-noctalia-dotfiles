# Ctrl+R para historial local. Adaptado del widget Bash de fzf (licencia MIT).
# No guarda copias del historial ni ejecuta el comando seleccionado.
[[ $- == *i* ]] || return 0
command -v fzf >/dev/null 2>&1 || return 0
command -v perl >/dev/null 2>&1 || return 0
_ricing_history_search() {
    local output script
    script='BEGIN { getc; $/ = "\n\t"; $HISTCOUNT = $ENV{last_hist} + 1 } s/^[ *]//; print $HISTCOUNT - $. . "\t$_" if !$seen{$_}++'
    output=$(
        set +o pipefail
        builtin fc -lnr -2147483648 2>/dev/null |
            last_hist=$(HISTTIMEFORMAT='' builtin history 1) command perl -n -l0 -e "$script" |
            command fzf --read0 --height=60% --layout=reverse --border=rounded \
                --scheme=history --nth=2.. --with-nth=2.. --no-multi \
                --color=border:blue,prompt:blue,pointer:blue,hl:blue,hl+:blue \
                --prompt='Historial ❯ ' \
                --header='Enter: insertar · Esc: cancelar · Ctrl+R: ordenar · Ctrl+P: vista previa' \
                --preview='printf "%s\n" {2..}' --preview-window=down:4:wrap \
                --bind=ctrl-r:toggle-sort,ctrl-p:toggle-preview \
                --query="${READLINE_LINE-}"
    ) || return
    READLINE_LINE=${output#*$'\t'}
    READLINE_POINT=${#READLINE_LINE}
}
bind -m emacs-standard -x '"\C-r": _ricing_history_search'
bind -m vi-insert -x '"\C-r": _ricing_history_search'
bind -m vi-command -x '"\C-r": _ricing_history_search'
