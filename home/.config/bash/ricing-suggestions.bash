# Sugerencias de historial con ble.sh. Mantiene prompt y buscador propios.
[[ $- == *i* && -z ${BLE_VERSION-} ]] || return 0
[[ -r $HOME/.local/share/blesh/ble.sh ]] || return 0
source "$HOME/.local/share/blesh/ble.sh" --noattach || return
bleopt complete_auto_complete=1
bleopt complete_auto_complete_opts=syntax-disabled
bleopt complete_auto_delay=200
bleopt complete_auto_menu=
bleopt highlight_syntax=1 highlight_filename=1 highlight_variable=1
ble-face auto_complete=fg=8
# Resaltado con colores ANSI de la terminal, sin fondos añadidos.
ble-face syntax_command=fg=2
ble-face command_builtin_dot=fg=2
ble-face command_builtin=fg=2
ble-face command_alias=fg=2
ble-face command_function=fg=2
ble-face command_file=fg=2
ble-face command_keyword=fg=4
ble-face command_jobs=fg=2
ble-face command_directory=fg=4,underline
ble-face syntax_error=fg=1,underline
ble-face syntax_quoted=fg=3
ble-face syntax_quotation=fg=3
ble-face syntax_escape=fg=5
ble-face syntax_expr=fg=5
ble-face syntax_varname=fg=6
ble-face syntax_param_expansion=fg=6
ble-face syntax_history_expansion=fg=5
ble-face syntax_function_name=fg=2
ble-face syntax_comment=fg=8
ble-face syntax_glob=fg=5
ble-face syntax_brace=fg=5
ble-face syntax_tilde=fg=4
ble-face syntax_document=fg=3
ble-face syntax_document_begin=fg=3
ble-face filename_directory=fg=4,underline
ble-face filename_link=fg=6,underline
ble-face filename_executable=fg=2,underline
ble-face filename_warning=fg=1,underline
ble-face filename_orphan=fg=1,underline
ble-face filename_url=fg=4,underline
ble-face argument_option=fg=6
ble-face argument_error=fg=1,underline
# El widget -x de ble.sh suspende/restaura la edición al abrir fzf.
# Equivale al mecanismo usado por su integración oficial fzf-key-bindings.
ble-bind -m emacs -x C-r _ricing_history_search
ble-bind -m vi_imap -x C-r _ricing_history_search
ble-bind -m vi_nmap -x C-r _ricing_history_search
if declare -F _ricing_file_insert >/dev/null; then
    ble-bind -m emacs -x C-t _ricing_file_insert
    ble-bind -m vi_imap -x C-t _ricing_file_insert
    ble-bind -m vi_nmap -x C-t _ricing_file_insert
fi
ble-attach
