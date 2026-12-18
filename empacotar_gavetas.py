import hashlib, json, pathlib, shutil, uuid, zipfile
from PIL import Image

OUT = pathlib.Path(r'C:\Users\lucas\mc-dev\gavetas-pacote')
PAC = OUT / 'pacote'
BED = OUT / 'bedrock'
shutil.rmtree(PAC, ignore_errors=True)
shutil.rmtree(BED, ignore_errors=True)

def hx(s): return tuple(int(s[i:i+2], 16) for i in (0, 2, 4)) + (255,)
def P(s): return [hx(x) for x in s.split()]

# Paletas Jappa vanilla
WOOD = P('281e0b 493615 684e1e 896727 a67f36 c49b4b')  # 0=preto-marrom, 1=contorno, 2=escuro, 3=base, 4=luz, 5=brilho
STONE = P('181818 3a3a3a 585858 787878 9e9e9e c8c8c8')
TIERS = {
    'ferro':     P('181818 444444 9b9b9b c1c1c1 d8d8d8 ffffff'),
    'ouro':      P('3f2e0e 825d16 c78f10 e9b115 eaee57 fdff76'),
    'diamante':  P('082520 0e3f36 1b8d7a 27b29a 2bc7ac 33ebcb'),
    'esmeralda': P('002d00 005300 007b18 00aa2c 17dd62 82f6ad'),
    'netherite': P('231012 4a2940 3b393b 4f4a4f 5d565d 867b86'),
    'vazio':     P('0d0614 241136 471e6b 6f32a8 9d52e8 d19cff'),
}
GOLD_KEY = P('3f2e0e 825d16 c78f10 e9b115 eaee57 fdff76')
CYAN_ACC = P('082520 1b8d7a 33ebcb')

def draw_grid(grid, cmap):
    im = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
    px = im.load()
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            if ch != '.':
                px[x, y] = cmap[ch]
    return im

# 1) Gaveta Simples (1x1): caixa de madeira com frente entalhada e puxador no centro
DRAWER_1 = [
    "0000000000000000",
    "0444444444444430",
    "0422222222222220",
    "0423333333333220",
    "0423444444443220",
    "0423433333343220",
    "0423433113343220",
    "0423431551343220",
    "0423433113343220",
    "0423433333343220",
    "0423433333343220",
    "0423333333333220",
    "0422222222222220",
    "0322222222222210",
    "0111111111111110",
    "0000000000000000",
]

# 2) Gaveta Quadrupla (2x2): 4 compartimentos simetricos com puxadores
DRAWER_4 = [
    "0000000000000000",
    "0444444004444430",
    "0433332004333220",
    "0431512004315120",
    "0433132004331320",
    "0433332004333220",
    "0422221004222210",
    "0000000000000000",
    "0000000000000000",
    "0444444004444430",
    "0433332004333220",
    "0431512004315120",
    "0433132004331320",
    "0433332004333220",
    "0322221003222210",
    "0000000000000000",
]

# 3) Controlador de Gavetas: bloco de pedra escura + nucleo ciano/dourado
CTRL_GRID = [
    "0000000000000000",
    "0555555555555540",
    "0522222222222220",
    "0523333333333220",
    "0523cCCCCCCc3220",
    "0523C111111C3220",
    "0523C1gggg1C3220",
    "0523C1gGGg1C3220",
    "0523C1gGGg1C3220",
    "0523C1gggg1C3220",
    "0523C111111C3220",
    "0523cCCCCCCc3220",
    "0523333333333220",
    "0522222222222220",
    "0422222222222210",
    "0000000000000000",
]

# 4) Placa de Upgrade (moldura madeira + placa central do tier)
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

# 5) Chave da Gaveta (simetrica na diagonal vanilla!)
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

wood_cmap = {str(i): WOOD[i] for i in range(6)}
ctrl_cmap = {str(i): STONE[i] for i in range(6)}
ctrl_cmap.update({'c': CYAN_ACC[1], 'C': CYAN_ACC[2], 'g': GOLD_KEY[3], 'G': GOLD_KEY[5]})
key_cmap = {str(i): GOLD_KEY[i] for i in range(6)}

items = [
    ('gaveta_simples',    draw_grid(DRAWER_1, wood_cmap)),
    ('gaveta_quadrupla',  draw_grid(DRAWER_4, wood_cmap)),
    ('controlador_gavetas', draw_grid(CTRL_GRID, ctrl_cmap)),
    ('chave_gaveta',      draw_grid(KEY_GRID, key_cmap)),
]
for tid, tpal in TIERS.items():
    uc = {str(i): tpal[i] for i in range(6)}
    uc.update({'w': WOOD[2], 'W': WOOD[4]})
    items.append((f'upgrade_{tid}', draw_grid(UPG_GRID, uc)))

def txt(p, o):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(o, indent=1, ensure_ascii=False), encoding='utf8', newline='\n')

txt(PAC / 'pack.mcmeta', {
    'pack': {
        'description': 'Gavetas (Storage Drawers) - Potatos',
        'pack_format': 97,
        'supported_formats': [34, 200],
        'min_format': 34,
        'max_format': 200,
    }
})

cols = 5
rows = (len(items) + cols - 1) // cols
prev = Image.new('RGBA', (cols * 96, rows * 96), (22, 58, 55, 255))

bed_tex_data = {}
for idx, (name, im) in enumerate(items):
    tp = PAC / f'assets/gavetas/textures/item/{name}.png'
    tp.parent.mkdir(parents=True, exist_ok=True)
    im.save(tp)
    txt(PAC / f'assets/gavetas/models/item/{name}.json', {
        'parent': 'minecraft:item/generated',
        'textures': {'layer0': f'gavetas:item/{name}'},
    })
    txt(PAC / f'assets/gavetas/items/{name}.json', {
        'model': {'type': 'minecraft:model', 'model': f'gavetas:item/{name}'},
    })

    bp = BED / f'textures/items/gavetas/{name}.png'
    bp.parent.mkdir(parents=True, exist_ok=True)
    im.save(bp)
    bed_tex_data[f'gavetas_{name}'] = {'textures': f'textures/items/gavetas/{name}'}

    c, r = idx % cols, idx // cols
    prev.alpha_composite(im.resize((96, 96), Image.NEAREST), (c * 96, r * 96))

# Bedrock pack manifest + item_texture.json
u1 = str(uuid.uuid5(uuid.NAMESPACE_DNS, 'potatos.gavetas.bedrock.header'))
u2 = str(uuid.uuid5(uuid.NAMESPACE_DNS, 'potatos.gavetas.bedrock.module'))
txt(BED / 'manifest.json', {
    'format_version': 2,
    'header': {
        'name': 'Gavetas Potatos (Bedrock)',
        'description': 'Texturas das gavetas de armazenamento',
        'uuid': u1,
        'version': [1, 0, 0],
        'min_engine_version': [1, 21, 0],
    },
    'modules': [{
        'type': 'resources',
        'uuid': u2,
        'version': [1, 0, 0],
    }],
})
txt(BED / 'textures/item_texture.json', {
    'resource_pack_name': 'gavetas_potatos',
    'texture_name': 'atlas.items',
    'texture_data': bed_tex_data,
})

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
prev.save(OUT / 'previa_gavetas.png')
print(f'Gavetas-java.zip ok | {zip_java.stat().st_size} bytes | sha1={sha1}')
print(f'Gavetas-celular.mcpack ok | {zip_bed.stat().st_size} bytes')
