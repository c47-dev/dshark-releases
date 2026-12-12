#!/usr/bin/env bash
release_ref() {
  local version="$1" requested="$2"
  case "$requested" in
    ''|"release/$version") printf 'release/%s\n' "$version" ;;
    "release/$version-beta."*)
      [[ ${requested#"release/$version-beta."} =~ ^[1-9][0-9]*$ ]] || return 1
      printf '%s\n' "$requested"
      ;;
    "release/$version-hotfix."*)
      [[ ${requested#"release/$version-hotfix."} =~ ^[1-9][0-9]*$ ]] || return 1
      printf '%s\n' "$requested"
      ;;
    *) return 1 ;;
  esac
}
