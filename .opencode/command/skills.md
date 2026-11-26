---
description: Verfügbare Skills auflisten (Projekt und global)
---
Verfügbare Skills:

!`find .opencode/skills ~/.claude/skills -name SKILL.md 2>/dev/null | awk -F/ '{print $(NF-1)"|"(($0 ~ /^\.opencode/) ? "projekt" : "global")}' | sort -u | awk -F'|' '{printf "%-24s %s\n", $1, $2}'`

Filter: $ARGUMENTS

Passt ein Filter, lies die zugehörige SKILL.md und lade den Skill über das `skill`-Tool.
Ohne Filter nur die Liste ausgeben, einzeilig pro Skill mit Pfad.
