"""Make a self-contained browser replay from recorded terminal lines."""
import json
from pathlib import Path
import sys

if sys.argv[1:] not in ([], ["codec"]):
    raise SystemExit("usage: python3 trees/play.py [codec]")
codec = len(sys.argv) > 1
out = Path(__file__).resolve().parents[1] / "evidence" / ("tree-codec" if codec else "ordering")
events = json.loads((out / "demo.json").read_text())
page = """<!doctype html>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Verified Git · TITLE</title>
<style>
body{margin:5% auto;padding:0 4%;max-width:1020px;background:#101820;color:#edf3f6;font:16px system-ui}
h1{font-size:clamp(23px,4vw,34px);letter-spacing:-.04em;margin-bottom:6px}
p,output{color:#b9cbd5}button,select{font:inherit;color:inherit;background:#243a47;border:0;border-radius:6px;padding:8px 14px}
nav{display:flex;align-items:center;gap:10px;flex-wrap:wrap}input{flex:1;min-width:80px;accent-color:#61e4b8}
pre{border-top:1px solid #395061;padding-top:18px;font:clamp(12px,1.45vw,16px)/1.55 monospace;white-space:pre-wrap;overflow-wrap:anywhere}
b{color:#68e0bb}i{color:#ffc17b;font-style:normal}strong{color:#8acafd}
</style>
<h1>Verified Git · TITLE</h1>
<p>Recorded Rattle and Git output · selected lines · original seconds at left · idle gaps shortened</p>
<nav><button id="toggle">Pause</button><input aria-label="Replay seconds" type="range" min="0" step=".01">
<select aria-label="Playback speed"><option selected>1</option><option>2</option><option>4</option><option>8</option></select>×
<output></output></nav>
<h2></h2>
<pre></pre>
<script>
const lines=EVENTS, get=s=>document.querySelector(s);
let end=0, prev=0;
for(const row of lines){
  end=Math.round(100*(end+Math.min(2.4,Math.max(.55,row[0]-prev))))/100;
  prev=row[0];
  row.push(end);
}
const slider=get('input'), btn=get('button'), pane=get('pre');
let t=0, playing=true, last=performance.now(), shown=-1;
slider.max=end;
function draw(){
  slider.value=t;
  get('output').textContent=t.toFixed(1)+' / '+end.toFixed(1)+' s';
  const current=lines.filter(row=>row[2]<=t);
  if(shown===current.length)return;
  shown=current.length;
  const seen=prefix=>current.some(row=>row[1].startsWith(prefix));
  get('h2').textContent=seen('Done')?'All tree checks passed':
    seen('Mutation:')?(
      seen('Comparing')?'Check both directions against Git':
      seen('Expected')?'Restore the decoder and check both binaries':
      'Would a decoder that always fails pass the proof?'):
    seen('Comparing')?'Compare order, bytes and IDs with Git':
    seen('Expected')?'Restore the guard and verify the executable':
    seen('$ bash')?'Remove the name check and watch the proof fail':
    'Can two entries named “a” hide in a sorted tree?';
  pane.replaceChildren();
  for(const [at,line] of current.slice(-14)){
    const tag=line.startsWith('$')?'strong':/^(error|ERROR|Expected)/.test(line)?'i':/^(PASS|Done|INFO: Build completed)/.test(line)?'b':'span';
    const node=document.createElement(tag);
    const label=line.replace(/^([a-f0-9]{16})[a-f0-9]{48}  /,'$1…  ');
    node.textContent=at.toFixed(1).padStart(6)+'  '+label+'\\n';
    pane.append(node);
  }
}
function playback(active){playing=active;btn.textContent=active?'Pause':t>=end?'Replay':'Play'}
btn.onclick=()=>{if(t>=end)t=0;playback(!playing);draw()};
slider.oninput=()=>{t=Number(slider.value);playback(false);draw()};
function tick(now){
  if(playing){t=Math.min(end,t+(now-last)*Number(get('select').value)/1000);draw();if(t>=end)playback(false)}
  last=now;requestAnimationFrame(tick);
}
draw();requestAnimationFrame(tick);
</script>
"""
title = "Tree body round trips" if codec else "Tree serialization"
page = page.replace("TITLE", title)
(out / "demo.html").write_text(page.replace("EVENTS", json.dumps(events).replace("<", r"\u003c")))
