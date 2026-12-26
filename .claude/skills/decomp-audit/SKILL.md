---
name: decomp-audit
description: Audit N64 decomp source for one class of exploitable bug, such as stale pointers, unchecked indexes, bad casts or missing clamps. Use when looking for new glitch candidates in code.
argument-hint: [bug-class] [file-or-subsystem]
---
Audit for: $ARGUMENTS
1. Take one bug class and one subsystem at a time.
2. List every candidate site as file:line. Do not filter yet.
3. For each site, record what the player controls, what guards exist, and which game states reach it.
4. Drop sites that input cannot reach. Say why for each.
5. For survivors, read the matching build's assembly and the .map file. Record what is next to the affected memory.
6. Output a table: site, player control, effect, reachability, cheapest test. Open an L1 hypothesis for the top three at most.
