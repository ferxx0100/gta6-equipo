#!/usr/bin/env bash
# Envoltura: imita «blender -b … -P escena.py -- args» con el módulo bpy (Linux sin Blender).
args=("$@"); esc=""; rest=()
for ((i=0;i<${#args[@]};i++)); do
  case "${args[i]}" in -P) esc="${args[i+1]}"; i=$((i+1));; --) rest=("${args[@]:i}"); break;; esac
done
exec ${PY:?define PY} -c 'import sys,runpy,bpy; e=sys.argv[1]; sys.argv=[e]+sys.argv[2:]; runpy.run_path(e, run_name="__main__")' "$esc" "${rest[@]}"
