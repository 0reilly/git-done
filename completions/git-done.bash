_git_done() {
    local cur prev opts
    COMPREPLY=()
    cur="${COMP_WORDS[COMP_CWORD]}"
    prev="${COMP_WORDS[COMP_CWORD-1]}"
    opts="--today --week --since --author --depth --md --stats --all-authors --interactive --dry-run --copy --output --no-stats --version --help"

    case "${prev}" in
        --since|--author|--output|-o)
            return 0
            ;;
        --depth)
            COMPREPLY=( $(compgen -W "1 2 3 4 5 6 7 8 9 10" -- "${cur}") )
            return 0
            ;;
    esac

    if [[ ${cur} == -* ]]; then
        COMPREPLY=( $(compgen -W "${opts}" -- "${cur}") )
        return 0
    fi

    # Default to directory completion
    COMPREPLY=( $(compgen -d -- "${cur}") )
}

complete -F _git_done git-done
