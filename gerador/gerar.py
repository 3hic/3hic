"""Gera os SVGs do perfil 3hic: tela de iPhone escura, azul fria, com vidro líquido (iOS 26).

Todos os quadros são pedaços do mesmo papel de parede (quase preto, brilhos azuis e ondas finas, 波紋).
As peças de vidro ficam por cima, como no site 3hic.pages.dev: o vidro desfoca e clareia o que está
atrás, entorta o fundo perto da borda (lente) e tem um aro que pega luz em cima, à esquerda.

Letras: Inter (SIL OFL 1.1), a fonte livre mais parecida com a SF Pro do iPhone (a SF não pode ir junto:
a licença da Apple não deixa), e Zen Kaku Gothic New (SIL OFL 1.1) no japonês. As letras viram desenho
(contorno) dentro do SVG, só as usadas: aparecem iguais em qualquer aparelho e em qualquer tema do GitHub.
Cantos contínuos da Apple (squircle) e concêntricos: canto de fora = canto de dentro + espaço.

Uso:  py gerador/gerar.py        (só biblioteca padrão; gerador/fonte.py lê as fontes)
Na primeira vez as fontes são baixadas do google/fonts para gerador/.fontes (fora do git).
"""
import html
import math
import urllib.request
from pathlib import Path

from fonte import Fonte, caminho_svg

AQUI = Path(__file__).resolve().parent
ASSETS = AQUI.parent / 'assets'
CACHE = AQUI / '.fontes'
GOOGLE = 'https://github.com/google/fonts/raw/main/ofl/'
ARQUIVOS = {'Inter.ttf': GOOGLE + 'inter/Inter%5Bopsz,wght%5D.ttf',
            'ZenKakuGothicNew-Regular.ttf': GOOGLE + 'zenkakugothicnew/ZenKakuGothicNew-Regular.ttf'}

EMAIL = 'icizim8@gmail.com'
DISCORD = 'naturalismos'

BRANCO = '#FFFFFF'
CINZA = '#EBEBF5'      # texto secundário do iOS escuro (com opacidade .6)
CLAUDE = '#D97757'     # a cor do Claude, a única quente da página

LARGURA, CARTAO_W, R = 720, 358, 32     # quadro inteiro, cartão lado a lado (358 + vão + 358 = 720), canto
# onde cada quadro fica no papel de parede comum: o papel continua de um quadro para o outro
POS = {'hero': (0, 0), 'projeto': (0, 276), 'stack': (362, 276), 'ia': (0, 536),
       'contato-gmail': (0, 672), 'contato-discord': (362, 672)}
ALTURA_TOTAL = 768
BRILHOS = [(150, 30, 380, '#2F6BFF', .46), (650, 250, 360, '#5B4CFF', .28),     # x, y, raio, cor, força
           (210, 600, 400, '#1BA3FF', .2), (610, 770, 320, '#2F6BFF', .22)]
ONDAS = (560, 330, range(70, 820, 62))   # centro e raios das ondas finas (波紋)


def baixar(nome):
    destino = CACHE / nome
    if not destino.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        print('baixando', nome)
        with urllib.request.urlopen(ARQUIVOS[nome], timeout=180) as r:
            destino.write_bytes(r.read())
    return destino


INTER = Fonte(baixar('Inter.ttf'))
ZEN = Fonte(baixar('ZenKakuGothicNew-Regular.ttf'))


def esc(s):
    return html.escape(s, quote=True)


def n(v, casas=2):
    """Número curto para o SVG."""
    if isinstance(v, int):
        return str(v)
    s = f'{v:.{casas}f}'.rstrip('0').rstrip('.')
    return '0' if s in ('', '-0') else s


# ---------------------------------------------------------------- formas

def squircle(x, y, w, h, r, suav=.6):
    """Retângulo com os cantos contínuos da Apple: a curva entra aos poucos, sem quina onde o arco começa.
    Mesma conta do figma-squircle, com suavização 0.6 (a do iOS)."""
    orcamento = min(w, h) / 2
    r = min(r, orcamento)
    if r <= 0:
        return f'M{n(x)} {n(y)}h{n(w)}v{n(h)}h{n(-w)}Z'
    suav = max(0.0, min(suav, orcamento / r - 1))
    p = min((1 + suav) * r, orcamento)
    arco = 90 * (1 - suav)
    trecho = math.sin(math.radians(arco / 2)) * r * math.sqrt(2)
    p3p4 = r * math.tan(math.radians((90 - arco) / 4))
    beta = math.radians(45 * suav)
    c = p3p4 * math.cos(beta)
    d = c * math.tan(beta)
    b = (p - trecho - c - d) / 3
    a = 2 * b
    t, abc, bc = trecho, a + b + c, b + c
    N = n
    return (f'M{N(x + w - p)} {N(y)}c{N(a)} 0 {N(a + b)} 0 {N(abc)} {N(d)}a{N(r)} {N(r)} 0 0 1 {N(t)} {N(t)}'
            f'c{N(d)} {N(c)} {N(d)} {N(bc)} {N(d)} {N(abc)}L{N(x + w)} {N(y + h - p)}'
            f'c0 {N(a)} 0 {N(a + b)} {N(-d)} {N(abc)}a{N(r)} {N(r)} 0 0 1 {N(-t)} {N(t)}'
            f'c{N(-c)} {N(d)} {N(-bc)} {N(d)} {N(-abc)} {N(d)}L{N(x + p)} {N(y + h)}'
            f'c{N(-a)} 0 {N(-(a + b))} 0 {N(-abc)} {N(-d)}a{N(r)} {N(r)} 0 0 1 {N(-t)} {N(-t)}'
            f'c{N(-d)} {N(-c)} {N(-d)} {N(-bc)} {N(-d)} {N(-abc)}L{N(x)} {N(y + p)}'
            f'c0 {N(-a)} 0 {N(-(a + b))} {N(d)} {N(-abc)}a{N(r)} {N(r)} 0 0 1 {N(t)} {N(-t)}'
            f'c{N(c)} {N(-d)} {N(bc)} {N(-d)} {N(abc)} {N(-d)}Z')


def forma_svg(f, extra=''):
    """f: ('ret', x, y, w, h, r) cápsula ou retângulo comum | ('sq', ...) canto contínuo | ('circ', cx, cy, r)."""
    if f[0] == 'circ':
        return f'<circle cx="{n(f[1])}" cy="{n(f[2])}" r="{n(f[3])}"{extra}/>'
    _, x, y, w, h, r = f
    if f[0] == 'ret':
        return f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" rx="{n(r)}"{extra}/>'
    return f'<path d="{squircle(x, y, w, h, r)}"{extra}/>'


def encolher(f, i):
    if f[0] == 'circ':
        return ('circ', f[1], f[2], f[3] - i)
    t, x, y, w, h, r = f
    return (t, x + i, y + i, w - 2 * i, h - 2 * i, max(0, r - i))


def caixa(f):
    if f[0] == 'circ':
        return f[1] - f[3], f[2] - f[3], 2 * f[3], 2 * f[3]
    return f[1:5]


# ---------------------------------------------------------------- letras

INSTANCIAS = {}


def instancia(peso, tam):
    """Peso e tamanho óptico da Inter, como a SF faz sozinha: desenho de texto no miúdo, de título no grande."""
    opsz = 14 if tam <= 16 else 20 if tam < 28 else 32
    chave = (peso, opsz)
    if chave not in INSTANCIAS:
        INSTANCIAS[chave] = ('abcdefghijklmnop'[len(INSTANCIAS)], INTER.coords(wght=peso, opsz=opsz))
    return INSTANCIAS[chave]


def rastreio(tam):
    """Espaço entre letras em px: apertado no texto corrido, quase nada nos títulos (a curva da Inter)."""
    if tam >= 28:
        return -0.012 * tam
    return tam * (-0.0223 + 0.185 * math.exp(-0.1745 * tam))


def cjk(c):
    o = ord(c)
    return 0x2E80 <= o <= 0x9FFF or 0xF900 <= o <= 0xFAFF or 0xFF00 <= o <= 0xFFEF


# ---------------------------------------------------------------- SVG

FILTROS = ('<filter id="fosco" x="-5%" y="-5%" width="110%" height="110%" color-interpolation-filters="sRGB">'
           '<feGaussianBlur stdDeviation="4"/><feColorMatrix type="saturate" values="1.3"/>'
           '<feComponentTransfer><feFuncR type="linear" slope="1.07"/><feFuncG type="linear" slope="1.07"/>'
           '<feFuncB type="linear" slope="1.07"/></feComponentTransfer></filter>'
           '<filter id="sombra" filterUnits="userSpaceOnUse" x="-60" y="-60" width="{w}" height="{h}">'
           '<feGaussianBlur stdDeviation="7"/></filter>'
           '<filter id="suave" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="3"/></filter>')

# o vidro do site (vidro v2): quase sem tinta, reflexo de cima para baixo, luz no alto à esquerda e um aro
# que pega luz forte em cima à esquerda e mais fraca embaixo à direita
GRADIENTES = ('<linearGradient id="reflexo" x1="0" y1="0" x2="0" y2="1">'
              '<stop offset="0" stop-color="#fff" stop-opacity=".14"/><stop offset=".4" stop-color="#fff" stop-opacity=".035"/>'
              '<stop offset=".62" stop-color="#fff" stop-opacity=".01"/><stop offset="1" stop-color="#fff" stop-opacity=".06"/>'
              '</linearGradient>'
              '<radialGradient id="luz" cx=".28" cy="-.3" r=".85">'
              '<stop offset="0" stop-color="#fff" stop-opacity=".2"/><stop offset=".7" stop-color="#fff" stop-opacity="0"/>'
              '</radialGradient>'
              '<linearGradient id="aro" x1="0" y1="0" x2="1" y2="1">'
              '<stop offset="0" stop-color="#fff" stop-opacity=".82"/><stop offset=".3" stop-color="#fff" stop-opacity=".2"/>'
              '<stop offset=".62" stop-color="#fff" stop-opacity=".07"/><stop offset="1" stop-color="#fff" stop-opacity=".42"/>'
              '</linearGradient>')


class Svg:
    def __init__(self, nome, w, h, titulo, desc):
        self.nome, self.w, self.h, self.titulo, self.desc = nome, w, h, titulo, desc
        self.ox, self.oy = POS[nome]
        self.defs, self.corpo, self.css = [], [], []
        self.letras = {}       # id -> contorno da letra
        self.vidros = []       # (forma, lente, sombra)
        self.cont = 0

    def novo_id(self, base):
        self.cont += 1
        return f'{base}{self.cont}'

    def add(self, *partes):
        self.corpo.extend(partes)

    def usos(self, s, x, y, tam, peso=400, ancora='start', espaco=None):
        """Cada letra vira um <use> do contorno dela. Devolve (usos, largura)."""
        if espaco is None:
            espaco = rastreio(tam)
        itens, pen = [], 0.0
        for c in s:
            f = ZEN if cjk(c) else INTER
            chave, coords = ('z', ()) if f is ZEN else instancia(peso, tam)
            gid = f.mapa.get(ord(c))
            if gid is None:
                raise SystemExit(f'a fonte não tem a letra {c!r}')
            contornos, avanco = f.letra(gid, coords)
            k = tam / f.upm
            if contornos:
                ident = f'{chave}{gid}'
                if ident not in self.letras:
                    self.letras[ident] = caminho_svg(contornos)
                itens.append((ident, pen, k))
            pen += avanco * k + espaco
        largura = pen - espaco if s else 0
        x0 = x - {'start': 0, 'middle': largura / 2, 'end': largura}[ancora]
        return [f'<use href="#{i}" transform="matrix({k:.6g} 0 0 {-k:.6g} {n(x0 + px)} {n(y)})"/>'
                for i, px, k in itens], largura

    def t(self, s, x, y, tam, peso=400, cor=BRANCO, op=1, ancora='start', espaco=None):
        us, w = self.usos(s, x, y, tam, peso, ancora, espaco)
        opac = f' fill-opacity="{n(op)}"' if op != 1 else ''
        self.add(f'<g fill="{cor}"{opac}>{"".join(us)}</g>')
        return w

    def vidro(self, forma, lente=5, sombra=True):
        self.vidros.append((forma, lente, sombra))

    def vidro_texto(self, s, x, y, tam, peso):
        """Letras de vidro, como o relógio de vidro da tela de bloqueio do iOS 26."""
        us, w = self.usos(s, x, y, tam, peso, 'middle')
        u, k = ''.join(us), tam / INTER.upm
        cid, gid = self.novo_id('ct'), self.novo_id('vt')
        topo, base = y - tam * .78, y + tam * .06
        self.defs.append(f'<clipPath id="{cid}">{u}</clipPath>'
                         f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="0" y1="{n(topo)}" x2="0" y2="{n(base)}">'
                         '<stop offset="0" stop-color="#fff" stop-opacity=".8"/>'
                         '<stop offset=".55" stop-color="#fff" stop-opacity=".55"/>'
                         '<stop offset="1" stop-color="#fff" stop-opacity=".66"/></linearGradient>')
        x0 = x - w / 2
        self.add(f'<g fill="#000" fill-opacity=".42" filter="url(#sombra)" transform="translate(0 5)">{u}</g>',
                 f'<g clip-path="url(#{cid})"><use href="#papel" filter="url(#fosco)"/>'
                 f'<rect x="{n(x0 - 10)}" y="{n(topo - 10)}" width="{n(w + 20)}" height="{n(base - topo + 20)}" '
                 f'fill="url(#{gid})"/></g>',
                 f'<g fill="none" stroke="url(#aro)" stroke-width="{n(1.3 / k)}">{u}</g>')

    def _papel(self):
        """Este pedaço do papel de parede comum (com uma sobra em volta, para o desfoque não escurecer a borda)."""
        M, W, H, ox, oy = 36, self.w, self.h, self.ox, self.oy
        defs = [f'<linearGradient id="pb" gradientUnits="userSpaceOnUse" x1="0" y1="{-oy}" x2="0" y2="{ALTURA_TOTAL - oy}">'
                '<stop offset="0" stop-color="#03050B"/><stop offset="1" stop-color="#060A17"/></linearGradient>']
        fundo = f'x="{-M}" y="{-M}" width="{W + 2 * M}" height="{H + 2 * M}"'
        cam = [f'<rect {fundo} fill="url(#pb)"/>']
        for i, (gx, gy, r, cor, a) in enumerate(BRILHOS):
            cx, cy = gx - ox, gy - oy
            if cx + r < -M or cx - r > W + M or cy + r < -M or cy - r > H + M:
                continue
            defs.append(f'<radialGradient id="pg{i}" gradientUnits="userSpaceOnUse" cx="{n(cx)}" cy="{n(cy)}" r="{r}">'
                        f'<stop offset="0" stop-color="{cor}" stop-opacity="{n(a)}"/>'
                        f'<stop offset=".35" stop-color="{cor}" stop-opacity="{n(a * .55, 3)}"/>'
                        f'<stop offset=".7" stop-color="{cor}" stop-opacity="{n(a * .15, 3)}"/>'
                        f'<stop offset="1" stop-color="{cor}" stop-opacity="0"/></radialGradient>')
            cam.append(f'<rect {fundo} fill="url(#pg{i})"/>')
        gx, gy, raios = ONDAS
        cx, cy = gx - ox, gy - oy
        perto = math.hypot(max(-M - cx, 0, cx - W - M), max(-M - cy, 0, cy - H - M))
        longe = max(math.hypot(px - cx, py - cy) for px in (-M, W + M) for py in (-M, H + M))
        aneis = ''.join(f'<circle cx="{n(cx)}" cy="{n(cy)}" r="{r}" stroke-opacity="{n(.075 - .04 * r / 800, 3)}"/>'
                        for r in raios if perto <= r <= longe)
        if aneis:
            cam.append(f'<g fill="none" stroke="#A9C1FF">{aneis}</g>')
        return ''.join(defs) + f'<g id="papel">{"".join(cam)}</g>'

    def render(self):
        W, H = self.w, self.h
        defs = [self._papel(), f'<clipPath id="quadro"><path d="{squircle(0, 0, W, H, R)}"/></clipPath>',
                FILTROS.format(w=W + 120, h=H + 120), GRADIENTES]
        cam = ['<use href="#papel"/>']
        if self.vidros:
            sombras = ''.join(forma_svg(f) for f, _, s in self.vidros if s)
            if sombras:
                cam.append(f'<g fill="#000" fill-opacity=".5" filter="url(#sombra)" transform="translate(0 6)">{sombras}</g>')
            branco = ' fill="#fff"'
            area = f'maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}"'
            defs.append(f'<mask id="mv" {area}>{"".join(forma_svg(f, branco) for f, _, _ in self.vidros)}</mask>')
            cam.append('<g filter="url(#fosco)" mask="url(#mv)"><use href="#papel"/></g>')
            for i, (f, k, _) in enumerate(self.vidros):
                if k:   # lente: perto da borda, o fundo de fora aparece puxado para dentro
                    x, y, w, h = caixa(f)
                    sx, sy = w / (w + 2 * k), h / (h + 2 * k)
                    miolo = forma_svg(encolher(f, k * 1.4), ' fill="#000" filter="url(#suave)"')
                    defs.append(f'<mask id="an{i}" {area}>{forma_svg(f, branco)}{miolo}</mask>')
                    cam.append(f'<g mask="url(#an{i})"><use href="#papel" '
                               f'transform="matrix({sx:.5f} 0 0 {sy:.5f} {n((x + w / 2) * (1 - sx))} {n((y + h / 2) * (1 - sy))})"/>'
                               + forma_svg(f, ' fill="#fff" fill-opacity=".06"') + '</g>')
                cam.append(forma_svg(f, ' fill="url(#reflexo)"') + forma_svg(f, ' fill="url(#luz)"')
                           + forma_svg(encolher(f, .6), ' fill="none" stroke="url(#aro)" stroke-width="1.2"'))
        letras = ''.join(f'<path id="{i}" d="{d}"/>' for i, d in self.letras.items())
        css = f'<style>{"".join(self.css)}</style>\n' if self.css else ''
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
                f'role="img" aria-labelledby="titulo desc">\n'
                f'<title id="titulo">{esc(self.titulo)}</title>\n<desc id="desc">{esc(self.desc)}</desc>\n'
                '<!-- gerado por gerador/gerar.py. Letras: Inter e Zen Kaku Gothic New (SIL OFL 1.1), em contorno -->\n'
                f'{css}<defs>{letras}{"".join(defs)}{"".join(self.defs)}</defs>\n'
                f'<g clip-path="url(#quadro)">{"".join(cam)}\n' + '\n'.join(self.corpo) + '\n</g>\n'
                f'<path d="{squircle(.5, .5, W - 1, H - 1, R - .5)}" fill="none" stroke="#fff" stroke-opacity=".1"/>\n'
                '</svg>\n')


# ---------------------------------------------------------------- peças

def cabecalho(s, x, y, jp, pt):
    """Título de seção do iOS: o japonês e, ao lado, a tradução em caixa alta miúda."""
    w = s.t(jp, x, y, 13, op=.9)
    s.t(pt, x + w + 7, y, 11, peso=600, cor=CINZA, op=.6, espaco=.7)


def traco(s, d, largura=1.9, op=1):
    o = f' stroke-opacity="{n(op)}"' if op != 1 else ''
    s.add(f'<path d="{d}" fill="none" stroke="#fff" stroke-width="{largura}" stroke-linecap="round" '
          f'stroke-linejoin="round"{o}/>')


def icone_bot(s, x, y):
    cx = x + 26
    traco(s, f'M{cx - 12} {y + 27}a6 6 0 0 1 6-6h12a6 6 0 0 1 6 6v6a6 6 0 0 1-6 6h-12a6 6 0 0 1-6-6zM{cx} {y + 21}v-4.5')
    s.add(f'<g fill="#fff"><circle cx="{cx}" cy="{y + 14.6}" r="2.2"/><circle cx="{cx - 5}" cy="{y + 30}" r="2.2"/>'
          f'<circle cx="{cx + 5}" cy="{y + 30}" r="2.2"/></g>')


def icone_letras(letras, base):
    def desenhar(s, x, y):
        s.t(letras, x + 26, y + base, 21, peso=700, ancora='middle')
    return desenhar


def icone_atomo(s, x, y):
    cx, cy = x + 26, y + 26
    el = ''.join(f'<ellipse cx="{cx}" cy="{cy}" rx="15" ry="5.8" transform="rotate({a} {cx} {cy})"/>' for a in (0, 60, 120))
    eletrons = ''.join(f'<circle cx="{n(cx + 15 * math.cos(math.radians(a)))}" cy="{n(cy + 15 * math.sin(math.radians(a)))}" r="1.9"/>'
                       for a in (0, 240, 120))   # um elétron na ponta de cada órbita (não é o logo do React)
    s.add(f'<g fill="none" stroke="#fff" stroke-width="1.7">{el}</g>'
          f'<g fill="#fff"><circle cx="{cx}" cy="{cy}" r="2.6"/>{eletrons}</g>')


def icone_banco(s, x, y):
    cx, t, b = x + 26, y + 15, y + 37
    s.add(f'<ellipse cx="{cx}" cy="{t}" rx="11" ry="4" fill="none" stroke="#fff" stroke-width="1.9"/>')
    traco(s, f'M{cx - 11} {t}v{b - t}a11 4 0 0 0 22 0v{t - b}M{cx - 11} {(t + b) / 2}a11 4 0 0 0 22 0')


def balao(x, y, w, h, r):
    """Balão de conversa com o rabinho embaixo, à esquerda."""
    return (f'M{x + r} {y}H{x + w - r}a{r} {r} 0 0 1 {r} {r}V{y + h - r}a{r} {r} 0 0 1-{r} {r}'
            f'H{x + r + 7}l-6 5v-5H{x + r}a{r} {r} 0 0 1-{r}-{r}V{y + r}a{r} {r} 0 0 1 {r}-{r}z')


def icone_balao(s, x, y):
    traco(s, balao(x + 11, y + 13, 30, 21, 6))
    s.add('<g fill="#fff">' + ''.join(f'<circle cx="{x + 20 + i * 6}" cy="{y + 23.5}" r="1.7"/>' for i in range(3)) + '</g>')


def icone_galho(s, x, y):
    a, b, c = (x + 19, y + 14), (x + 19, y + 38), (x + 34, y + 20)
    traco(s, f'M{a[0]} {a[1] + 3.5}V{b[1] - 3.5}M{c[0]} {c[1] + 3.5}c0 7-15 5-15 11')
    s.add('<g fill="none" stroke="#fff" stroke-width="1.9">'
          + ''.join(f'<circle cx="{px}" cy="{py}" r="3.5"/>' for px, py in (a, b, c)) + '</g>')


def icones_status():
    """Sinal, wi-fi e bateria da barra de status do iPhone."""
    barras = ''.join(f'<rect x="{n(597 + i * 4.6)}" y="{n(34.5 - h)}" width="3" height="{h}" rx=".9"/>'
                     for i, h in enumerate((4.2, 6.4, 8.6, 10.8)))
    cx, cy = 627, 34.5
    pontas = lambda r: (f'{n(cx - r * .7071)} {n(cy - r * .7071)}', f'{n(cx + r * .7071)} {n(cy - r * .7071)}')
    a, b = pontas(3.4)
    wifi = f'<path d="M{cx} {cy}L{a}A3.4 3.4 0 0 1 {b}Z"/>'
    for r in (6.8, 10.2):
        a, b = pontas(r)
        wifi += f'<path d="M{a}A{r} {r} 0 0 1 {b}" fill="none" stroke="#fff" stroke-width="2.1" stroke-linecap="round"/>'
    bateria = ('<rect x="642.5" y="24.5" width="24" height="11.5" rx="3.6" fill="none" stroke="#fff" stroke-opacity=".4"/>'
               '<rect x="644.5" y="26.5" width="17" height="7.5" rx="2"/>'
               '<rect x="667.8" y="28" width="1.6" height="4.5" rx=".8" fill-opacity=".45"/>')
    return f'<g fill="#fff">{barras}{wifi}{bateria}</g>'


CLAWD = [            # o bonequinho do Claude Code, do jeito que aparece no terminal
    ' ▐▛███▜▌',
    '▝▜█████▛▘',
    '  ▘▘ ▝▝',
]
QUADRANTES = {' ': '', '█': 'abcd', '▌': 'ac', '▐': 'bd', '▀': 'ab', '▄': 'cd', '▘': 'a', '▝': 'b', '▖': 'c',
              '▗': 'd', '▛': 'abc', '▜': 'abd', '▙': 'acd', '▟': 'bcd'}   # a b / c d: os 4 quadrantes do bloco
PIXELS_CLAWD = {(c * 2 + (q in 'bd'), lin * 2 + (q in 'cd'))
                for lin, linha in enumerate(CLAWD) for c, ch in enumerate(linha) for q in QUADRANTES[ch]}


def clawd(s, ox, oy, pw, ph):
    """O Clawd em retângulos (uma fileira de pixels vizinhos vira um retângulo só, sem frestas).
    Balança devagar e pisca: os olhos são os furos da fileira 1, que se fecham por um instante."""
    rets = []
    for y in sorted({y for _, y in PIXELS_CLAWD}):
        xs = sorted(x for x, yy in PIXELS_CLAWD if yy == y)
        ini = ant = xs[0]
        for x in xs[1:] + [None]:
            if x != ant + 1:
                rets.append(f'<rect x="{n(ox + ini * pw)}" y="{n(oy + y * ph)}" '
                            f'width="{n((ant - ini + 1) * pw)}" height="{n(ph + .3)}"/>')
                ini = x
            ant = x
    todos = [x for x, _ in PIXELS_CLAWD]
    olhos = [x for x in range(min(todos), max(todos)) if (x, 1) not in PIXELS_CLAWD
             and (x - 1, 1) in PIXELS_CLAWD and (x + 1, 1) in PIXELS_CLAWD]
    piscar = ''.join(f'<rect class="olho" x="{n(ox + x * pw)}" y="{n(oy + ph)}" width="{n(pw)}" '
                     f'height="{n(ph)}"/>' for x in olhos)
    s.add(f'<g class="bob" fill="{CLAUDE}">{"".join(rets)}{piscar}</g>')
    # pula em passos, como pixel art (e o GitHub só redesenha a imagem quando ele muda de lugar)
    s.css.append('.bob{animation:bob 1.6s steps(1,end) infinite}'
                 '@keyframes bob{0%{transform:translateY(0)}50%{transform:translateY(-1.6px)}}'
                 '.olho{opacity:0;animation:olho 4.6s steps(1,end) infinite}'
                 '@keyframes olho{0%,92%{opacity:0}93%,96%{opacity:1}97%,100%{opacity:0}}')


# ---------------------------------------------------------------- quadros

def hero():
    W, H = LARGURA, 260
    s = Svg('hero', W, H, '3hic',
            'Tela de bloqueio de iPhone, escura e azul, com vidro. No lugar do relógio, "3hic" em letras de vidro; '
            'em cima, "sempre aprendendo, sempre construindo."; dos lados, na vertical, 学び続ける e 作り続ける '
            '(continuar aprendendo, continuar construindo); embaixo, dois botões redondos de vidro: o 三 e a câmera.')
    s.t('9:41', 54, 35, 16, peso=600)
    s.add('<rect x="300" y="12" width="120" height="35" rx="17.5" fill="#000"/>'          # Dynamic Island
          '<circle cx="402" cy="29.5" r="5.2" fill="#0B0E16"/>'
          '<circle cx="400.6" cy="28.1" r="1.5" fill="#3A4F88" fill-opacity=".85"/>', icones_status())
    s.t('sempre aprendendo, sempre construindo.', 360, 101, 18, peso=600, op=.86, ancora='middle')
    s.vidro_texto('3hic', 360, 208, 118, 700)
    for i, (a, b) in enumerate(zip('学び続ける', '作り続ける')):
        s.t(a, 62, 98 + i * 22, 16, cor=CINZA, op=.5, ancora='middle')
        s.t(b, 658, 98 + i * 22, 16, cor=CINZA, op=.5, ancora='middle')
    for cx in (62, 658):                           # os botões da lanterna e da câmera
        s.vidro(('circ', cx, 222, 22), lente=4)
    s.t('三', 62, 228.5, 17, op=.95, ancora='middle')  # o carimbo do tema antigo, no lugar da lanterna
    traco(s, 'M650 218.5a3 3 0 0 1 3-3h1.6l1.4-2h4l1.4 2h1.6a3 3 0 0 1 3 3v7.5a3 3 0 0 1-3 3h-10a3 3 0 0 1-3-3z', 1.7)
    s.add('<circle cx="658" cy="222.3" r="3.3" fill="none" stroke="#fff" stroke-width="1.7"/>')
    s.add('<rect x="293" y="245" width="134" height="5" rx="2.5" fill="#fff" fill-opacity=".85"/>')   # barra de início
    return s


def card_projeto():
    W, H = CARTAO_W, 244
    s = Svg('projeto', W, H, 'Bot-discord',
            'Widget de vidro do projeto Bot-discord: moderação, tickets, sorteios, logs e uma sociedade secreta, '
            'feito com python, discord.py e sqlite. Botão "Abrir no GitHub", que leva para github.com/3hic/Bot-discord.')
    cabecalho(s, 20, 32, '作品', 'PROJETO')
    s.vidro(('sq', 20, 50, 52, 52, 11.6), lente=4)
    icone_bot(s, 20, 50)
    s.t('Bot-discord', 86, 75, 24, peso=700)
    s.t('python · discord.py · sqlite', 87, 95, 13, cor=CINZA, op=.6)
    s.t('moderação, tickets, sorteios, logs', 20, 137, 15, op=.88)
    s.t('e uma sociedade secreta.', 20, 158, 15, op=.88)
    texto = 'Abrir no GitHub'
    _, wt = s.usos(texto, 0, 0, 15, 600)
    bh, by = 40, H - 12 - 40               # botão perto do canto: canto do cartão 32 = 20 + 12
    s.vidro(('ret', 12, by, 18 + wt + 10 + 10 + 18, bh, bh / 2), lente=4)
    s.t(texto, 30, by + 25.5, 15, peso=600)
    ax, ay = 30 + wt + 10, by + bh / 2
    traco(s, f'M{n(ax)} {n(ay + 5)}l10-10M{n(ax + 3)} {n(ay - 5)}h7v7', 2)
    return s


def card_stack():
    W, H = CARTAO_W, 244
    s = Svg('stack', W, H, 'stack',
            'Stack em ícones de app de vidro, como a tela inicial do iPhone: python, javascript, electron, sqlite, '
            'discord e git.')
    cabecalho(s, 20, 32, '技術', 'STACK')
    itens = [('python', icone_letras('py', 31)), ('javascript', icone_letras('js', 32)), ('electron', icone_atomo),
             ('sqlite', icone_banco), ('discord', icone_balao), ('git', icone_galho)]
    for i, (nome, desenhar) in enumerate(itens):
        cx, y = 62 + (i % 3) * 117, 50 + (i // 3) * 94
        s.vidro(('sq', cx - 26, y, 52, 52, 11.6), lente=4)
        desenhar(s, cx - 26, y)
        s.t(nome, cx, y + 70, 12, op=.92, ancora='middle')
    return s


def card_ia():
    W, H = LARGURA, 120
    s = Svg('ia', W, H, 'uso IA',
            'Notificação de vidro do Claude, com o bonequinho dele, que balança e pisca: "uso IA · automação com IA".')
    cabecalho(s, 20, 30, '人工知能', 'IA')
    s.vidro(('sq', 12, 42, 696, 66, 20), lente=6)          # canto do quadro 32 = 20 + 12
    s.add(f'<path d="{squircle(26, 55, 40, 40, 9)}" fill="#1F1612"/>'
          f'<path d="{squircle(26.5, 55.5, 39, 39, 8.6)}" fill="none" stroke="#fff" stroke-opacity=".14"/>')
    clawd(s, 26 + (40 - 18 * 1.6) / 2, 55 + (40 - 6 * 3.2) / 2, 1.6, 3.2)
    s.t('Claude', 78, 71, 15, peso=600)
    s.t('agora', 694, 71, 13, cor=CINZA, op=.6, ancora='end')
    s.t('uso IA · automação com IA', 78, 91, 15, op=.86)
    return s


def envelope(s, cx, cy):
    traco(s, f'M{cx - 9} {cy - 3.5}a3 3 0 0 1 3-3h12a3 3 0 0 1 3 3v7a3 3 0 0 1-3 3h-12a3 3 0 0 1-3-3z'
             f'M{cx - 7.5} {cy - 4}l7.5 5.2 7.5-5.2', 1.8)


def balaozinho(s, cx, cy):
    traco(s, balao(cx - 10, cy - 8.5, 20, 14, 4.5), 1.8)


def card_contato(nome, servico, valor, icone, link):
    W, H = CARTAO_W, 96
    s = Svg(nome, W, H, f'contato: {servico}', f'Contato por {servico}: {valor}.')
    cabecalho(s, 20, 30, '連絡', servico.upper())
    s.vidro(('ret', 12, 42, W - 24, 42, 21), lente=4)       # cápsula perto do canto: 32 ≈ 21 + 12
    icone(s, 35, 63)
    s.t(valor, 56, 68.5, 15, peso=600)
    if link:   # só o gmail abre alguma coisa: ganha a setinha do iOS
        traco(s, f'M{W - 34} 57l5.5 6-5.5 6', 2, .4)
    return s


QUADROS = [('hero', hero), ('projeto', card_projeto), ('stack', card_stack), ('ia', card_ia),
           ('contato-gmail', lambda: card_contato('contato-gmail', 'gmail', EMAIL, envelope, True)),
           ('contato-discord', lambda: card_contato('contato-discord', 'discord', DISCORD, balaozinho, False))]


def main():
    ASSETS.mkdir(exist_ok=True)
    for nome, desenhar in QUADROS:
        svg = desenhar().render()
        (ASSETS / f'{nome}.svg').write_text(svg, encoding='utf-8')
        print(f'{nome + ".svg":20} {len(svg.encode("utf-8")) / 1024:6.1f} KB')


if __name__ == '__main__':
    main()
