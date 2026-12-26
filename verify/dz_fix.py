import pathlib
R=pathlib.Path("research")
def fix(n,reps):
    p=R/n; t=p.read_text(encoding="utf-8")
    for a,b in reps: assert t.count(a)==1,(a,t.count(a)); t=t.replace(a,b)
    p.write_text(t,encoding="utf-8",newline="\n"); print("ok",n)
fix("S-13-direct-ending.md",[("with five pictures and in both sound buffers","with six pictures and in both sound buffers"),("My tests add 11 plays with five pictures,","My tests add 11 plays (9 different input lists, six pictures),")])
fix("S-14-console-odds.md",[("18 of 43 for five files (I count 18 of 44 machines, one file misses a machine).","18 of 44 for five files and 2 of 44 for h602_13 (the page says 43; the log has 44 machines for every file)."),
("No run reads between 4 and 8 MB, so the Expansion Pak makes no difference there (L1, from the traces).","The traces show no access between 4 and 8 MB, but they keep only one address per instruction, so an effect of the Expansion Pak is not ruled out.")])
