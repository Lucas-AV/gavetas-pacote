import base64, hashlib, io, json, math, pathlib, shutil, uuid, zipfile
from PIL import Image, ImageDraw

OUT = pathlib.Path(r'C:\Users\lucas\mc-dev\gavetas-pacote')
PAC = OUT / 'pacote'
BED = OUT / 'bedrock'
shutil.rmtree(PAC, ignore_errors=True)
shutil.rmtree(BED, ignore_errors=True)

def hx(s): return tuple(int(s[i:i+2], 16) for i in (0, 2, 4)) + (255,)
def P(s): return [hx(x) for x in s.split()]

# Paletas Jappa vanilla
OAK    = P('281e0b 493615 684e1e 896727 a67f36 c49b4b')
SPRUCE = P('1d1208 382311 52351b 6d4726 865a34 9e6e44')
TRIM   = P('181818 3a3a3a 585858 787878 9e9e9e c8c8c8')
IRON   = P('181818 444444 9b9b9b c1c1c1 d8d8d8 ffffff')
GOLD   = P('3f2e0e 825d16 c78f10 e9b115 eaee57 fdff76')
CYAN   = P('082520 0e3f36 1b8d7a 27b29a 2bc7ac 33ebcb')

TIERS = {
    'ferro':     IRON,
    'ouro':      GOLD,
    'diamante':  CYAN,
    'esmeralda': P('002d00 005300 007b18 00aa2c 17dd62 82f6ad'),
    'netherite': P('231012 4a2940 3b393b 4f4a4f 5d565d 867b86'),
    'vazio':     P('0d0614 241136 471e6b 6f32a8 9d52e8 d19cff'),
}

def make_plank_tex(pal, dark_border=True):
    im = Image.new('RGBA', (16, 16), pal[3])
    px = im.load()
    for y in range(16):
        for x in range(16):
            if y in (0, 4, 8, 12):
                px[x, y] = pal[2]
            elif y in (1, 5, 9, 13):
                px[x, y] = pal[4] if (x + y) % 3 else pal[3]
            else:
                px[x, y] = pal[3] if (x * 7 + y * 3) % 5 else pal[2]
    if dark_border:
        for i in range(16):
            px[i, 0] = pal[1]; px[i, 15] = pal[0]
            px[0, i] = pal[1]; px[15, i] = pal[0]
    return im

def make_face_tex(pal):
    im = make_plank_tex(pal, dark_border=False)
    px = im.load()
    for y in range(16):
        for x in range(16):
            # Painel frontal mais escuro e limpo para dar contraste ao item + numero
            px[x, y] = pal[2] if (x + y * 3) % 4 else pal[1]
    for i in range(16):
        px[i, 0] = pal[0]; px[i, 15] = pal[0]
        px[0, i] = pal[0]; px[15, i] = pal[0]
    return im

def make_ctrl_tex():
    im = Image.new('RGBA', (16, 16), TRIM[2])
    px = im.load()
    for y in range(16):
        for x in range(16):
            if x in (0, 15) or y in (0, 15):
                px[x, y] = TRIM[0]
            elif x in (1, 14) or y in (1, 14):
                px[x, y] = TRIM[4] if (x == 1 or y == 1) else TRIM[1]
            else:
                px[x, y] = TRIM[2] if (x + y) % 2 else TRIM[3]
    return im

def make_solid_tex(col_mid, col_hi, col_dark):
    im = Image.new('RGBA', (16, 16), col_mid)
    px = im.load()
    for i in range(16):
        px[i, 0] = col_hi; px[0, i] = col_hi
        px[i, 15] = col_dark; px[15, i] = col_dark
    return im

def box(name, f, t, tex_key):
    """Cria cubo 3D em coordenadas Blockbench/Minecraft (0..16). Frente = -Z (north) ou +Z (south)?
    Em ItemDisplay FIXED no Minecraft, frente (+Z local) aponta para o observador quando yaw acompanha frente!"""
    return {'name': name, 'from': f, 'to': t, 'tex': tex_key}

# ==============================================================================
# Geometria 3D das Gavetas (frente = face +Z, Z=16)
# Recuo frontal em Z=14.5 para o item/texto ficar encaixado DENTRO da moldura!
# ==============================================================================

def geom_gaveta_simples():
    return [
        # Corpo cobre 100% o bloco base (0..16) sem deixar madeira vanilla vazar
        box('corpo',        [0, 0, 0],       [16, 16, 16.0], 'body'),
        # Painel frontal interno ligeiramente a frente de 16.0 (evita z-fighting com o bloco)
        box('painel',       [1.5, 1.5, 16.0], [14.5, 14.5, 16.2], 'face'),
        # Moldura externa 3D saliente (16.0..17.0) formando o recuo real da gaveta
        box('borda_topo',   [0, 14.5, 15.8], [16, 16, 17.0], 'frame'),
        box('borda_base',   [0, 0, 15.8],    [16, 1.5, 17.0], 'frame'),
        box('borda_esq',    [0, 1.5, 15.8],  [1.5, 14.5, 17.0], 'frame'),
        box('borda_dir',    [14.5, 1.5, 15.8], [16, 14.5, 17.0], 'frame'),
        # Puxador metalico fino no topo da gaveta (acima do item, sem sobrepor)
        box('puxador',      [6.0, 13.0, 16.2], [10.0, 14.0, 17.0], 'metal'),
    ]

def geom_gaveta_quadrupla():
    return [
        box('corpo',        [0, 0, 0],       [16, 16, 16.0], 'body'),
        box('painel',       [1.2, 1.2, 16.0], [14.8, 14.8, 16.2], 'face'),
        box('borda_topo',   [0, 14.8, 15.8], [16, 16, 17.0], 'frame'),
        box('borda_base',   [0, 0, 15.8],    [16, 1.2, 17.0], 'frame'),
        box('borda_esq',    [0, 1.2, 15.8],  [1.2, 14.8, 17.0], 'frame'),
        box('borda_dir',    [14.8, 1.2, 15.8], [16, 14.8, 17.0], 'frame'),
        # Cruz divisoria central em relevo 3D
        box('div_vert',     [7.4, 1.2, 16.0], [8.6, 14.8, 16.9], 'frame'),
        box('div_horiz',    [1.2, 7.4, 16.0], [14.8, 8.6, 16.9], 'frame'),
        # 4 micro-puxadores no topo de cada quadrante
        box('pux_tl',       [3.3, 13.8, 16.2], [5.3, 14.5, 16.8], 'metal'),
        box('pux_tr',       [10.7, 13.8, 16.2], [12.7, 14.5, 16.8], 'metal'),
        box('pux_bl',       [3.3, 6.4, 16.2], [5.3, 7.1, 16.8], 'metal'),
        box('pux_br',       [10.7, 6.4, 16.2], [12.7, 7.1, 16.8], 'metal'),
    ]

def geom_controlador():
    return [
        box('corpo',        [0, 0, 0],       [16, 16, 16.0], 'body'),
        box('borda_topo',   [0, 14, 15.8],   [16, 16, 17.0], 'frame'),
        box('borda_base',   [0, 0, 15.8],    [16, 2, 17.0], 'frame'),
        box('borda_esq',    [0, 2, 15.8],    [2, 14, 17.0], 'frame'),
        box('borda_dir',    [14, 2, 15.8],   [16, 14, 17.0], 'frame'),
        box('anel_t',       [3, 12, 16.0],   [13, 13, 16.7], 'cyan'),
        box('anel_b',       [3, 3, 16.0],    [13, 4, 16.7], 'cyan'),
        box('anel_l',       [3, 4, 16.0],    [4, 12, 16.7], 'cyan'),
        box('anel_r',       [12, 4, 16.0],   [13, 12, 16.7], 'cyan'),
        box('nucleo',       [6, 6, 16.0],    [10, 10, 17.0], 'gold'),
    ]

def export_bbmodel(path, name, boxes, tex_imgs):
    """Exporta arquivo .bbmodel valido (Blockbench 4.10 java_block)."""
    textures = []
    tex_idx = {}
    for idx, (k, im) in enumerate(tex_imgs.items()):
        buf = io.BytesIO()
        im.save(buf, format='PNG')
        b64 = base64.b64encode(buf.getvalue()).decode('ascii')
        textures.append({
            'id': str(idx),
            'name': f'{name}_{k}.png',
            'folder': 'block',
            'namespace': 'gavetas',
            'width': 16, 'height': 16,
            'uv_width': 16, 'uv_height': 16,
            'source': f'data:image/png;base64,{b64}',
            'visible': True, 'saved': True, 'mode': 'bitmap',
            'uuid': str(uuid.uuid5(uuid.NAMESPACE_DNS, f'gavetas.tex.{name}.{k}')),
        })
        tex_idx[k] = idx

    elements = []
    outliner = []
    for b in boxes:
        uid = str(uuid.uuid5(uuid.NAMESPACE_DNS, f'gavetas.el.{name}.{b["name"]}'))
        ti = tex_idx[b['tex']]
        f, t = b['from'], b['to']
        faces = {}
        for side in ('north', 'east', 'south', 'west', 'up', 'down'):
            faces[side] = {'uv': [0, 0, 16, 16], 'texture': ti}
        elements.append({
            'name': b['name'],
            'box_uv': False,
            'rescale': False,
            'locked': False,
            'from': f, 'to': t,
            'autouv': 0,
            'origin': [8, 8, 8],
            'faces': faces,
            'type': 'cube',
            'uuid': uid,
        })
        outliner.append(uid)

    bb = {
        'meta': {'format_version': '4.10', 'model_format': 'java_block', 'box_uv': False},
        'name': name,
        'model_identifier': f'gavetas:{name}',
        'resolution': {'width': 16, 'height': 16},
        'elements': elements,
        'outliner': outliner,
        'textures': textures,
    }
    path.write_text(json.dumps(bb, indent=2), encoding='utf8', newline='\n')

def export_java_model(name, boxes, tex_keys):
    tex_map = {k: f'gavetas:block/{name}_{k}' for k in tex_keys}
    tex_map['particle'] = f'gavetas:block/{name}_body'
    elements = []
    for b in boxes:
        f, t = b['from'], b['to']
        tk = f'#{b["tex"]}'
        elements.append({
            'from': f, 'to': t,
            'faces': {
                'north': {'uv': [0, 0, 16, 16], 'texture': tk},
                'south': {'uv': [0, 0, 16, 16], 'texture': tk},
                'east':  {'uv': [0, 0, 16, 16], 'texture': tk},
                'west':  {'uv': [0, 0, 16, 16], 'texture': tk},
                'up':    {'uv': [0, 0, 16, 16], 'texture': tk},
                'down':  {'uv': [0, 0, 16, 16], 'texture': tk},
            }
        })
    return {
        'textures': tex_map,
        'elements': elements,
        'display': {
            'gui':                   {'rotation': [30, 135, 0], 'translation': [0, 0, 0], 'scale': [0.625, 0.625, 0.625]},
            'ground':                {'rotation': [0, 0, 0], 'translation': [0, 3, 0], 'scale': [0.25, 0.25, 0.25]},
            'fixed':                 {'rotation': [0, 0, 0], 'translation': [0, 0, 0], 'scale': [1.0, 1.0, 1.0]},
            'thirdperson_righthand': {'rotation': [75, 45, 0], 'translation': [0, 2.5, 0], 'scale': [0.375, 0.375, 0.375]},
            'firstperson_righthand': {'rotation': [0, 135, 0], 'translation': [0, 0, 0], 'scale': [0.4, 0.4, 0.4]},
        }
    }

def render_iso_preview(boxes, tex_imgs, size=256):
    """Render isometrico simples com Z-buffer por face (mostra o relevo 3D real da gaveta)."""
    im = Image.new('RGBA', (size, size), (22, 58, 55, 255))
    dr = ImageDraw.Draw(im)
    # Camera olhando para frente (+Z), direita (+X), cima (+Y)
    ang = math.radians(32)
    pitch = math.radians(26)
    ca, sa = math.cos(ang), math.sin(ang)
    cp, sp = math.cos(pitch), math.sin(pitch)
    sc = size / 28.0
    cx, cy = size / 2.0, size / 2.0 + 6

    def proj(x, y, z):
        x -= 8; y -= 8; z -= 8
        rx = x * ca - z * sa
        rz = x * sa + z * ca
        ry = y * cp - rz * sp
        depth = y * sp + rz * cp
        return (cx + rx * sc, cy - ry * sc, depth)

    def avg_col(img, shade):
        px = img.load()
        r = g = b = n = 0
        for yy in range(0, 16, 2):
            for xx in range(0, 16, 2):
                pr, pg, pb, pa = px[xx, yy]
                if pa > 128:
                    r += pr; g += pg; b += pb; n += 1
        return (int(r / n * shade), int(g / n * shade), int(b / n * shade), 255)

    polys = []
    for bx in boxes:
        x0, y0, z0 = bx['from']
        x1, y1, z1 = bx['to']
        img = tex_imgs[bx['tex']]
        # Faces visiveis: +Z (frente), +X (direita), +Y (topo)
        faces = [
            ([(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)], 1.00),
            ([(x1,y0,z0),(x1,y0,z1),(x1,y1,z1),(x1,y1,z0)], 0.78),
            ([(x0,y1,z0),(x1,y1,z0),(x1,y1,z1),(x0,y1,z1)], 1.12),
        ]
        for pts, sh in faces:
            pp = [proj(*p) for p in pts]
            depth = sum(p[2] for p in pp) / 4.0
            c = avg_col(img, min(1.0, sh))
            polys.append((depth, [(p[0], p[1]) for p in pp], c))

    polys.sort(key=lambda t: t[0])
    for _, pts, c in polys:
        dr.polygon(pts, fill=c, outline=(20, 16, 12, 180))
    return im

# Itens 2D (chave e upgrades)
UPG_GRID = [
    "................",
    "..000000000000..",
    ".0wWWWWWwWWWWW0.",
    ".0W0000000000w0.",
    ".0W0555555540w0.",
    ".0W0544333200w0.",
    ".0W0543443200w0.",
    ".0W0533443200w0.",
    ".0W0533332200w0.",
    ".0W0432222100w0.",
    ".0W0322111100w0.",
    ".0W0000000000w0.",
    ".0wwwwwwwwwwww0.",
    "..000000000000..",
    "................",
    "................",
]
KEY_GRID = [
    "................",
    "..........0000..",
    ".........055430.",
    "........05400320",
    "........05400210",
    "........0432210.",
    ".......0432100..",
    "......043210....",
    ".....043210.....",
    "....0432100.....",
    "...043210320....",
    "..043210.010....",
    "..032100........",
    "..0210320.......",
    "...00.00........",
    "................",
]

def draw_grid(grid, cmap):
    im = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
    px = im.load()
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            if ch != '.': px[x, y] = cmap[ch]
    return im

def txt(p, o):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(o, indent=1, ensure_ascii=False), encoding='utf8', newline='\n')

txt(PAC / 'pack.mcmeta', {
    'pack': {
        'description': 'Gavetas 3D (Storage Drawers) - Potatos',
        'pack_format': 97,
        'supported_formats': [34, 200],
        'min_format': 34,
        'max_format': 200,
    }
})

# 1) Modelos 3D (.bbmodel + Java JSON + preview)
models_3d = [
    ('gaveta_simples', geom_gaveta_simples(), {
        'body': make_plank_tex(OAK),
        'frame': make_plank_tex(SPRUCE),
        'face': make_face_tex(OAK),
        'metal': make_solid_tex(GOLD[3], GOLD[5], GOLD[1]),
    }),
    ('gaveta_quadrupla', geom_gaveta_quadrupla(), {
        'body': make_plank_tex(SPRUCE),
        'frame': make_plank_tex(OAK),
        'face': make_face_tex(SPRUCE),
        'metal': make_solid_tex(IRON[3], IRON[5], IRON[1]),
    }),
    ('controlador_gavetas', geom_controlador(), {
        'body': make_ctrl_tex(),
        'frame': make_solid_tex(TRIM[1], TRIM[3], TRIM[0]),
        'cyan': make_solid_tex(CYAN[4], CYAN[5], CYAN[2]),
        'gold': make_solid_tex(GOLD[3], GOLD[5], GOLD[1]),
    }),
]

prev3d = Image.new('RGBA', (3 * 256, 256), (22, 58, 55, 255))
bed_tex = {}

for i, (mname, boxes, timgs) in enumerate(models_3d):
    export_bbmodel(OUT / f'{mname}.bbmodel', mname, boxes, timgs)
    for k, im in timgs.items():
        tp = PAC / f'assets/gavetas/textures/block/{mname}_{k}.png'
        tp.parent.mkdir(parents=True, exist_ok=True)
        im.save(tp)
    txt(PAC / f'assets/gavetas/models/item/{mname}.json', export_java_model(mname, boxes, list(timgs.keys())))
    txt(PAC / f'assets/gavetas/items/{mname}.json', {'model': {'type': 'minecraft:model', 'model': f'gavetas:item/{mname}'}})
    iso = render_iso_preview(boxes, timgs, 256)
    prev3d.alpha_composite(iso, (i * 256, 0))
    # Icone 16x16 pro Bedrock
    bp = BED / f'textures/items/gavetas/{mname}.png'
    bp.parent.mkdir(parents=True, exist_ok=True)
    iso.resize((32, 32), Image.NEAREST).save(bp)
    bed_tex[f'gavetas_{mname}'] = {'textures': f'textures/items/gavetas/{mname}'}

prev3d.save(OUT / 'previa_gavetas_3d.png')

# 2) Itens 2D (chave e upgrades)
items_2d = [('chave_gaveta', draw_grid(KEY_GRID, {str(i): GOLD[i] for i in range(6)}))]
for tid, tpal in TIERS.items():
    uc = {str(i): tpal[i] for i in range(6)}
    uc.update({'w': OAK[2], 'W': OAK[4]})
    items_2d.append((f'upgrade_{tid}', draw_grid(UPG_GRID, uc)))

for name, im in items_2d:
    tp = PAC / f'assets/gavetas/textures/item/{name}.png'
    tp.parent.mkdir(parents=True, exist_ok=True)
    im.save(tp)
    txt(PAC / f'assets/gavetas/models/item/{name}.json', {'parent': 'minecraft:item/generated', 'textures': {'layer0': f'gavetas:item/{name}'}})
    txt(PAC / f'assets/gavetas/items/{name}.json', {'model': {'type': 'minecraft:model', 'model': f'gavetas:item/{name}'}})
    bp = BED / f'textures/items/gavetas/{name}.png'
    bp.parent.mkdir(parents=True, exist_ok=True)
    im.save(bp)
    bed_tex[f'gavetas_{name}'] = {'textures': f'textures/items/gavetas/{name}'}

u1 = str(uuid.uuid5(uuid.NAMESPACE_DNS, 'potatos.gavetas.bedrock.header'))
u2 = str(uuid.uuid5(uuid.NAMESPACE_DNS, 'potatos.gavetas.bedrock.module'))
txt(BED / 'manifest.json', {
    'format_version': 2,
    'header': {
        'name': 'Gavetas 3D Potatos (Bedrock)',
        'description': 'Modelos e texturas das gavetas de armazenamento',
        'uuid': u1, 'version': [1, 1, 0], 'min_engine_version': [1, 21, 0],
    },
    'modules': [{'type': 'resources', 'uuid': u2, 'version': [1, 1, 0]}],
})
txt(BED / 'textures/item_texture.json', {'resource_pack_name': 'gavetas_potatos', 'texture_name': 'atlas.items', 'texture_data': bed_tex})

zip_java = OUT / 'Gavetas-java.zip'
with zipfile.ZipFile(zip_java, 'w', zipfile.ZIP_DEFLATED) as z:
    for f in sorted(PAC.rglob('*')):
        if f.is_file():
            z.writestr(zipfile.ZipInfo(f.relative_to(PAC).as_posix(), (2026, 1, 1, 0, 0, 0)), f.read_bytes(), zipfile.ZIP_DEFLATED)

zip_bed = OUT / 'Gavetas-celular.mcpack'
with zipfile.ZipFile(zip_bed, 'w', zipfile.ZIP_DEFLATED) as z:
    for f in sorted(BED.rglob('*')):
        if f.is_file():
            z.writestr(zipfile.ZipInfo(f.relative_to(BED).as_posix(), (2026, 1, 1, 0, 0, 0)), f.read_bytes(), zipfile.ZIP_DEFLATED)

sha1 = hashlib.sha1(zip_java.read_bytes()).hexdigest()
print(f'Gavetas-java.zip ok | {zip_java.stat().st_size} bytes | sha1={sha1}')
print(f'Gavetas-celular.mcpack ok | {zip_bed.stat().st_size} bytes')
