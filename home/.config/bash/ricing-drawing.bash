# Conserva Fastfetch nativo para consultas; aplica selección al mostrarlo.
fastfetch() {
    case "${1-}" in
        -h|--help|--version|--list-*|--gen-config*) /usr/bin/fastfetch "$@" ;;
        *) "$HOME/.local/bin/dibujo" --render "$@" ;;
    esac
}
# .bashrc muestra Fastfetch antes de añadir ~/.local/bin al PATH.
# La función permite abrir el selector también en esa fase.
dibujo() { "$HOME/.local/bin/dibujo" "$@"; }
