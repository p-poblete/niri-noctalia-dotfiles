# ff: buscar archivos; Ctrl+T: insertar ruta en la línea actual.
[[ $- == *i* ]] || return 0
command -v fd >/dev/null 2>&1 || return 0
command -v fzf >/dev/null 2>&1 || return 0
_ricing_file_picker() {
    command fd --type f --hidden --exclude .git --exclude node_modules \
        --exclude .cache --exclude __pycache__ --exclude target --exclude build \
        --exclude dist --exclude .venv --exclude venv --color=never --print0 . . |
        command fzf --read0 --print0 --no-multi --height=70% --layout=reverse \
            --border=rounded --color=border:blue,prompt:blue,pointer:blue,hl:blue,hl+:blue \
            --prompt='Archivos ❯ ' --query="${1-}" \
            --header='Enter: elegir · Esc: cancelar · Ctrl+P: vista previa' \
            --preview='python3 "$HOME/.local/share/ricing-terminal/file-preview.py" {}' \
            --preview-window=right:55%:wrap --bind=ctrl-p:toggle-preview
}
ff() {
    local selected
    IFS= read -r -d '' selected < <(_ricing_file_picker "$*") || return
    printf '%q\n' "$selected"
}
_ricing_file_insert() {
    local selected quoted
    IFS= read -r -d '' selected < <(_ricing_file_picker) || return
    printf -v quoted '%q' "$selected"
    READLINE_LINE="${READLINE_LINE:0:READLINE_POINT}${quoted} ${READLINE_LINE:READLINE_POINT}"
    ((READLINE_POINT+=${#quoted}+1))
    return 0
}
bind -m emacs-standard -x '"\C-t": _ricing_file_insert'
bind -m vi-insert -x '"\C-t": _ricing_file_insert'
bind -m vi-command -x '"\C-t": _ricing_file_insert'
