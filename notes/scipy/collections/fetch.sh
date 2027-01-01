#!/bin/sh
# Download the problem collections at fixed versions: fetch.sh FOLDER
set -e
mkdir -p "$1"
get() {
  [ -d "$1/$2" ] && return
  git init -q "$1/$2"
  git -C "$1/$2" fetch -q --depth 1 "https://github.com/$3" "$4"
  git -C "$1/$2" checkout -q FETCH_HEAD
}
get "$1" S2MPJ GrattonToint/S2MPJ fea6a70048eaad28b13a08703ddbfdbf65cd9c30
get "$1" BenDFO POptUS/BenDFO 88a80f7982d966351e7c9b22042c18a6208a2938
get "$1" fitbenchmarking fitbenchmarking/fitbenchmarking 67bbc42a6722781a6c17cdaf3681b41cd4f2f451
