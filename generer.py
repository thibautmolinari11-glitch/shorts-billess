#!/usr/bin/env python3
"""Crée un Short avec le moteur de billes.
  python3 generer.py                      variation automatique (différente des précédentes)
  python3 generer.py '{"shape":6,...}'    réglages imposés
Écrit sortie/short.mp4, sortie/apercu.png et sortie/infos.json. Besoin : google-chrome, playwright, ffmpeg."""
import asyncio, base64, colorsys, json, pathlib, random, subprocess, sys
from playwright.async_api import async_playwright
ICI = pathlib.Path(__file__).resolve().parent; SORTIE = ICI / 'sortie'; SORTIE.mkdir(exist_ok=True)
JOURNAL = ICI / 'journal.json'
FORMES = {3: 'triangle', 4: 'square', 5: 'pentagon', 6: 'hexagon', 8: 'octagon', 0: 'circle'}
# Une couleur de départ par ligne : le moteur calcule l'opposée. 6 paires bien distinctes, chacune dans les deux sens.
PAIRES = [('#ff2f3d', '#1fe0e0'), ('#1a78ff', '#ff8f1a'), ('#ffd91a', '#3a4dff'), ('#8ee01a', '#8a3dff'), ('#1fd65a', '#f02fb4'), ('#12d9a0', '#ff2f78')]

def teinte(c):
    return colorsys.rgb_to_hls(*(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)))[0] * 360 % 180   # une couleur et son opposée ont la même valeur

def variation():
    """Seules la forme et la couleur changent d'une vidéo à l'autre (demande du propriétaire). Tout le reste garde les réglages
    de départ du moteur ; « seed » n'est pas un réglage, c'est seulement le tirage du mouvement des billes."""
    vus = json.loads(JOURNAL.read_text()) if JOURNAL.exists() else []; r = random.SystemRandom()
    recents = [v.get('reglages', {}) for v in vus]
    formes = [f for f in FORMES if f not in [v.get('shape') for v in recents[-4:]]]
    def proche(c, d): e = abs(teinte(c) - teinte(d)); return min(e, 180 - e) < 14
    paires = [p for p in PAIRES if not any(v.get('c1') and proche(p[0], v['c1']) for v in recents[-3:])]
    return dict(v=3, shape=r.choice(formes), c1=r.choice(r.choice(paires)), seed=r.randrange(10**6))

async def rendre(reglages):
    src = (ICI / 'moteur/index.html').read_text()
    crochet = "busy=false;$('make')"; assert src.count(crochet) == 1, 'moteur modifié : crochet introuvable'
    src = src.replace(crochet, 'window.__film=film;' + crochet); mux = (ICI / 'moteur/mp4-muxer.js').read_text()
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        pg = await b.new_page(viewport={'width': 1200, 'height': 860}); err = []; pg.on('pageerror', lambda e: err.append(str(e)))
        async def route(r):
            u = r.request.url
            if u == 'http://127.0.0.1:8123/': await r.fulfill(body=src, content_type='text/html')
            elif u == 'http://127.0.0.1:8123/sable.mp3': await r.fulfill(body=(ICI / 'moteur/sable.mp3').read_bytes(), content_type='audio/mpeg')
            elif 'mp4-muxer' in u: await r.fulfill(body=mux, content_type='text/javascript')
            else: await r.abort()
        await pg.route('**/*', route); await pg.goto('http://127.0.0.1:8123/'); await pg.wait_for_timeout(500)
        # « Appliquer » garde le tirage donné ; « Autre tirage » en cherche un sans claquement vide au début
        await pg.evaluate("t=>{document.querySelectorAll('#ctl details').forEach(d=>d.open=true);document.getElementById('json').value=t;document.getElementById('apply').click();document.getElementById('next').click()}" if '--auto' in sys.argv or len(sys.argv) == 1 else
                          "t=>{document.querySelectorAll('#ctl details').forEach(d=>d.open=true);document.getElementById('json').value=t;document.getElementById('apply').click()}", json.dumps(reglages))
        final = json.loads(await pg.evaluate("document.getElementById('json').value"))
        await pg.select_option('#fps', '60'); await pg.click('#make')
        await pg.wait_for_function("!document.getElementById('make').disabled", timeout=540000)
        info = await pg.evaluate("window.__film&&{T:__film.T,n:__film.n}")
        if not info or err: raise SystemExit('Échec : ' + await pg.inner_text('#msg') + ' ' + str(err[:3]))
        d = await pg.evaluate("()=>new Promise(k=>{const r=new FileReader();r.onload=()=>k(r.result.split(',')[1]);r.readAsDataURL(__film.blob)})")
        await b.close()
    (SORTIE / 'brut.mp4').write_bytes(base64.b64decode(d)); return final, info

def main():
    impose = next((a for a in sys.argv[1:] if a.startswith('{')), None)
    for essai in range(6):
        reglages, info = asyncio.run(rendre(json.loads(impose) if impose else variation()))
        if impose or (info['n'] >= 1200 and 15 <= info['T'] <= 40): break
        print('variation trop pauvre, nouvel essai', info)
    else: raise SystemExit('Aucune variation correcte')
    mp4 = SORTIE / 'short.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', SORTIE / 'brut.mp4', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '224k', '-movflags', '+faststart', mp4], check=True)
    (SORTIE / 'brut.mp4').unlink()
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', mp4, '-vf', f"fps=12/{info['T']},scale=240:-2,tile=6x2", '-frames:v', '1', SORTIE / 'apercu.png'], check=True)
    son = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', mp4, '-af', 'volumedetect', '-f', 'null', '-'], capture_output=True, text=True).stderr
    vol = float(son.split('mean_volume:')[1].split('dB')[0]); assert vol > -40, 'vidéo muette'
    infos = dict(forme=FORMES[reglages['shape']], billes=info['n'], duree=round(info['T'], 1), volume_dB=vol, taille_Mo=round(mp4.stat().st_size / 1e6, 1), reglages=reglages)
    (SORTIE / 'infos.json').write_text(json.dumps(infos, ensure_ascii=False, indent=1)); print(json.dumps(infos, ensure_ascii=False))
main()
