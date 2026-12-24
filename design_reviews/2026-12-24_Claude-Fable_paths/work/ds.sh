#!/bin/bash
# ds.sh FILE.txt [grep-pattern]  : print a data sheet's text, page-numbered, blanks squeezed
f="$1"; shift
awk 'BEGIN{p=1} {n=gsub(/\f/,""); if(n) p+=n; gsub(/[ \t]+/," "); if ($0 !~ /^ *$/) print "p" p ": " $0}' "$f" | if [ -n "$1" ]; then grep -i -E "$@"; else cat; fi
