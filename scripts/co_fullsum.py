import json,glob
for f in sorted(glob.glob('runs/co/full_*.json')):
    r=json.load(open(f)); print(f,r['knobs'],r['glitch'],(r.get('first') or ['no derail'])[0],r['flags'],'alive',r['alive'],'last input',r['last_input_vi'],'star',r['star'],'credits',r['credits'],r['reached'])

