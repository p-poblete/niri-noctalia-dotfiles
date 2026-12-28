# Navegación aprendida: z y selector zi. cd se conserva.
[[ $- == *i* ]] || return 0
command -v zoxide >/dev/null 2>&1 || return 0
# No sobrescribir opciones personales del selector si ya existen.
if [[ -z ${_ZO_FZF_OPTS+x} ]]; then
    export _ZO_FZF_OPTS="--height=60% --layout=reverse --border=rounded --color=border:blue,prompt:blue,pointer:blue,hl:blue,hl+:blue --prompt='Carpetas ❯ '"
fi
eval "$(zoxide init bash)"
