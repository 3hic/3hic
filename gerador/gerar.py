"""Gera os SVGs do perfil 3hic: tema simples e profissional, escuro, nas cores do GitHub escuro.

Um tema só, igual em qualquer modo do GitHub: cada quadro tem o próprio fundo escuro, fio de borda, uma cor
de destaque (o azul de link do GitHub) e uma fonte só, a Inter (SIL OFL 1.1). As letras viram desenho
(contorno) dentro do SVG, só as usadas: aparecem iguais em qualquer aparelho.

Uso:  py gerador/gerar.py        (só biblioteca padrão; gerador/fonte.py lê a fonte)
Na primeira vez a Inter é baixada do google/fonts para gerador/.fontes (fora do git).
"""
import html
import math
import urllib.request
from pathlib import Path

from fonte import Fonte, caminho_svg

AQUI = Path(__file__).resolve().parent
ASSETS = AQUI.parent / 'assets'
CACHE = AQUI / '.fontes'
URL_INTER = 'https://github.com/google/fonts/raw/main/ofl/inter/Inter%5Bopsz,wght%5D.ttf'

EMAIL = 'icizim8@gmail.com'
DISCORD = 'naturalismos'

# as cores do GitHub escuro (Primer)
FUNDO = '#0D1117'
TEXTO = '#F0F6FC'
TEXTO2 = '#9198A1'
BORDA = '#3D444D'
LINK = '#4493F8'
CLAUDE = '#D97757'               # a cor do Claude

LARGURA, CARTAO_W = 720, 358     # quadro inteiro; cartão lado a lado (358 + o espaço do README + 358 = 720)
PAD = 24                         # respiro dentro dos cartões


def carregar_inter():
    destino = CACHE / 'Inter.ttf'
    if not destino.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        print('baixando a Inter')
        with urllib.request.urlopen(URL_INTER, timeout=180) as r:
            destino.write_bytes(r.read())
    return Fonte(destino)


INTER = carregar_inter()


def esc(s):
    return html.escape(s, quote=True)


def n(v, casas=2):
    """Número curto para o SVG."""
    if isinstance(v, int):
        return str(v)
    s = f'{v:.{casas}f}'.rstrip('0').rstrip('.')
    return '0' if s in ('', '-0') else s


INSTANCIAS = {}


def instancia(peso, tam):
    """Peso e tamanho óptico da Inter: desenho de texto no miúdo, de título no grande."""
    opsz = 14 if tam <= 16 else 20 if tam < 28 else 32
    chave = (peso, opsz)
    if chave not in INSTANCIAS:
        INSTANCIAS[chave] = ('abcdefghijklmnop'[len(INSTANCIAS)], INTER.coords(wght=peso, opsz=opsz))
    return INSTANCIAS[chave]


def rastreio(tam):
    """Espaço entre letras em px, pela curva da própria Inter: apertado no grande, solto no miúdo."""
    return tam * (-0.0223 + 0.185 * math.exp(-0.1745 * tam))


class Svg:
    def __init__(self, w, h, titulo, desc):
        self.w, self.h, self.titulo, self.desc = w, h, titulo, desc
        self.corpo, self.css = [], []
        self.letras = {}       # id -> contorno da letra

    def add(self, *partes):
        self.corpo.extend(partes)

    def t(self, s, x, y, tam, cor, peso=400, ancora='start', espaco=None):
        """Escreve (cada letra vira um <use> do contorno dela) e devolve a largura."""
        if espaco is None:
            espaco = rastreio(tam)
        chave, coords = instancia(peso, tam)
        k = tam / INTER.upm
        itens, pen = [], 0.0
        for c in s:
            gid = INTER.mapa.get(ord(c))
            if gid is None:
                raise SystemExit(f'a Inter não tem a letra {c!r}')
            contornos, avanco = INTER.letra(gid, coords)
            if contornos:
                ident = f'{chave}{gid}'
                if ident not in self.letras:
                    self.letras[ident] = caminho_svg(contornos)
                itens.append((ident, pen))
            pen += avanco * k + espaco
        largura = pen - espaco if s else 0
        x0 = x - {'start': 0, 'middle': largura / 2, 'end': largura}[ancora]
        usos = ''.join(f'<use href="#{i}" transform="matrix({k:.6g} 0 0 {-k:.6g} {n(x0 + px)} {n(y)})"/>'
                       for i, px in itens)
        self.add(f'<g fill="{cor}">{usos}</g>')
        return largura

    def render(self):
        letras = ''.join(f'<path id="{i}" d="{d}"/>' for i, d in self.letras.items())
        css = ''
        if self.css:
            css = ('<style>' + ''.join(self.css) +
                   '@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>\n')
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}" role="img" aria-labelledby="titulo descricao">\n'
                f'<title id="titulo">{esc(self.titulo)}</title>\n<desc id="descricao">{esc(self.desc)}</desc>\n'
                '<!-- gerado por gerador/gerar.py · letras: Inter (SIL OFL 1.1), em contorno -->\n'
                f'{css}<defs>{letras}</defs>\n' + '\n'.join(self.corpo) + '\n</svg>\n')


# ---------------------------------------------------------------- peças

def moldura(s):
    """Cartão do jeito do GitHub escuro: fundo do próprio GitHub, fio de 1px e canto 6."""
    s.add(f'<rect x=".5" y=".5" width="{s.w - 1}" height="{s.h - 1}" rx="6" fill="{FUNDO}" stroke="{BORDA}"/>')


def rotulo(s, texto, y):
    s.t(texto, PAD, y, 11, TEXTO2, peso=600, espaco=.9)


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
    """O Clawd em retângulos. Pula em passos (como pixel art) e pisca."""
    rets = []
    for y in sorted({y for _, y in PIXELS_CLAWD}):
        xs = sorted(x for x, yy in PIXELS_CLAWD if yy == y)
        ini = ant = xs[0]
        for x in xs[1:] + [None]:
            if x != ant + 1:
                rets.append(f'<rect x="{n(ox + ini * pw)}" y="{n(oy + y * ph)}" '
                            f'width="{n((ant - ini + 1) * pw)}" height="{n(ph + .4)}"/>')
                ini = x
            ant = x
    todos = [x for x, _ in PIXELS_CLAWD]
    olhos = [x for x in range(min(todos), max(todos)) if (x, 1) not in PIXELS_CLAWD
             and (x - 1, 1) in PIXELS_CLAWD and (x + 1, 1) in PIXELS_CLAWD]
    piscar = ''.join(f'<rect class="olhinho" x="{n(ox + x * pw)}" y="{n(oy + ph)}" width="{n(pw)}" '
                     f'height="{n(ph)}"/>' for x in olhos)
    s.add(f'<g class="bob" fill="{CLAUDE}" shape-rendering="crispEdges">{"".join(rets)}{piscar}</g>')
    s.css.append('.bob{animation:bob 1.6s steps(1,end) infinite}'
                 '@keyframes bob{0%{transform:translateY(0)}50%{transform:translateY(-2px)}}'
                 '.olhinho{opacity:0;animation:olhinho 4.6s steps(1,end) infinite}'
                 '@keyframes olhinho{0%{opacity:0}93%{opacity:1}97%{opacity:0}}')


# ---------------------------------------------------------------- quadros

def hero():
    W, H = LARGURA, 112
    s = Svg(W, H, '3hic', '3hic: sempre aprendendo, sempre construindo.')
    moldura(s)
    s.t('3hic', PAD, 53, 40, TEXTO, peso=700)
    s.t('sempre aprendendo, sempre construindo.', PAD + 1, 83, 16, TEXTO2)
    return s


def card_projeto():
    W, H = CARTAO_W, 184
    s = Svg(W, H, 'Bot-discord',
            'Projeto Bot-discord: moderação, tickets, sorteios, logs e uma sociedade secreta, feito com python, '
            'discord.py e sqlite. Abrir no GitHub.')
    moldura(s)
    rotulo(s, 'PROJETO', 32)
    s.t('Bot-discord', PAD, 62, 20, TEXTO, peso=600)
    s.t('python · discord.py · sqlite', PAD, 84, 13, TEXTO2)
    s.t('moderação, tickets, sorteios, logs', PAD, 114, 14, TEXTO)
    s.t('e uma sociedade secreta.', PAD, 134, 14, TEXTO)
    s.t('Abrir no GitHub →', PAD, 160, 13, LINK, peso=600)
    return s


STACK = [('python', 'bots e automação'), ('javascript', 'scripts no navegador'), ('electron', 'apps de desktop'),
         ('sqlite', 'dados dos bots'), ('discord', 'comunidades'), ('git', 'versões')]


def card_stack():
    W, H = CARTAO_W, 184
    s = Svg(W, H, 'stack', 'Stack: ' + ', '.join(f'{a} ({b})' for a, b in STACK) + '.')
    moldura(s)
    rotulo(s, 'STACK', 32)
    for i, (nome, desc) in enumerate(STACK):
        y = 58 + i * 20.4
        s.t(nome, PAD, y, 14, TEXTO, peso=500)
        s.t(desc, W - PAD, y, 13, TEXTO2, ancora='end')
    return s


def card_ia():
    W, H = LARGURA, 84
    s = Svg(W, H, 'uso IA', 'Uso IA · Claude: automação com IA. Ao lado, o bonequinho do Claude, que pula e pisca.')
    moldura(s)
    clawd(s, PAD, (H - 36) / 2, 3, 6)
    x = PAD + 54 + 20
    a = s.t('Uso IA', x, 37, 15, TEXTO, peso=600)
    b = s.t('·', x + a + 7, 37, 15, TEXTO2)
    s.t('Claude', x + a + 7 + b + 7, 37, 15, CLAUDE, peso=600)
    s.t('automação com IA', x, 59, 14, TEXTO2)
    return s


def card_contato(servico, valor, link):
    W, H = CARTAO_W, 76
    s = Svg(W, H, f'contato: {servico}', f'Contato por {servico}: {valor}.')
    moldura(s)
    rotulo(s, servico.upper(), 32)
    s.t(valor, PAD, 56, 15, LINK if link else TEXTO, peso=500)   # azul só no que abre alguma coisa
    return s


QUADROS = [('hero', hero), ('projeto', card_projeto), ('stack', card_stack), ('ia', card_ia),
           ('contato-gmail', lambda: card_contato('gmail', EMAIL, True)),
           ('contato-discord', lambda: card_contato('discord', DISCORD, False))]


def main():
    ASSETS.mkdir(exist_ok=True)
    for nome, desenhar in QUADROS:
        svg = desenhar().render()
        (ASSETS / f'{nome}.svg').write_text(svg, encoding='utf-8')
        print(f'{nome}.svg'.ljust(22), f'{len(svg.encode("utf-8")) / 1024:5.1f} KB')


if __name__ == '__main__':
    main()
