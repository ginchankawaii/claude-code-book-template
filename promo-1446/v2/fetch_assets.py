"""Download the CC0 Poly Haven assets used by version 2 (models as .blend, textures/HDRI)."""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'assets')
MODELS = {'modular_electricity_poles':'2k','covered_car':'2k','exterior_aircon_unit':'2k','small_lpg_tank':'1k','plastic_crate_01':'1k',
 'plastic_crate_02':'1k','ocean_buoy':'1k','water_manhole_cover':'1k','utility_box_01':'1k','power_box_01':'1k','modular_metal_gutter':'1k',
 'weed_plant_02':'1k','grass_medium_01':'1k','shrub_03':'1k','fir_sapling_medium':'1k','boombox':'2k','potted_plant_04':'1k','plastic_broom':'1k',
 'metal_trash_can':'1k','rollershutter_window_01':'1k','modular_electric_cables':'1k','rubber_boots':'1k'}
TEX = ['worn_asphalt','cracked_concrete','concrete_block_wall','japanese_cedar_planks','exterior_wall_cladding','worn_corrugated_iron',
 'grey_roof_tiles_02','weathered_plank_siding','worn_plaster_wall','concrete_pavement','tatami_mat','japanese_wooden_wall','concrete_wall_008','brown_mud_leaves_01']
def get(u): return subprocess.run(['curl','-sSL','--fail','-A','Mozilla/5.0',u],capture_output=True,check=True).stdout
def save(u, p):
    if os.path.exists(p): return
    os.makedirs(os.path.dirname(p), exist_ok=True)
    subprocess.run(['curl','-sSL','--fail','-A','Mozilla/5.0','-o',p+'.part',u],check=True); os.replace(p+'.part',p)
rec = {}
for a, r in MODELS.items():
    f = json.loads(get(f'https://api.polyhaven.com/files/{a}')); info = json.loads(get(f'https://api.polyhaven.com/info/{a}'))
    b = f['blend'][r]['blend']; d = os.path.join(OUT, a)
    save(b['url'], os.path.join(d, a+'.blend'))
    for rel, v in b.get('include', {}).items():
        p = os.path.normpath(os.path.join(d, rel)); assert p.startswith(d+os.sep), rel
        save(v['url'], p)
    rec[a] = dict(name=info['name'], authors=list(info['authors']), res=r, url=b['url'], type='model'); print('model', a, flush=True)
for a in TEX:
    f = json.loads(get(f'https://api.polyhaven.com/files/{a}')); info = json.loads(get(f'https://api.polyhaven.com/info/{a}')); d = os.path.join(OUT, a)
    for k, s in (('Diffuse','diff'),('Rough','rough'),('Displacement','disp'),('nor_gl','nor')):
        if k in f: save(f[k]['2k']['jpg']['url'], os.path.join(d, s+'.jpg'))
    rec[a] = dict(name=info['name'], authors=list(info['authors']), res='2k', dims=info.get('dimensions'), type='texture'); print('tex', a, sorted(os.listdir(d)), flush=True)
json.dump(rec, open(os.path.join(OUT,'assets.json'),'w'), indent=1, ensure_ascii=False)
