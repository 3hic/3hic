"""Lê fontes TrueType (.ttf), inclusive as variáveis, e devolve o contorno de cada letra como caminho SVG.

Só biblioteca padrão do Python (o gerador não depende de fontTools). Escolhe a instância da fonte
variável (peso e tamanho óptico), aplica as variações da tabela gvar (com a interpolação IUP dos
pontos que não foram citados) e converte as curvas quadráticas do TrueType em comandos SVG.
Não faz kerning nem ligaduras: o perfil só tem textos curtos.
"""
import struct
from functools import lru_cache


def _u16(d, p): return struct.unpack_from('>H', d, p)[0]
def _i16(d, p): return struct.unpack_from('>h', d, p)[0]
def _u32(d, p): return struct.unpack_from('>I', d, p)[0]
def _i32(d, p): return struct.unpack_from('>i', d, p)[0]
def _f2(d, p): return _i16(d, p) / 16384          # F2DOT14
def _fixo(d, p): return _i32(d, p) / 65536        # Fixed 16.16


class Fonte:
    def __init__(self, caminho):
        self.d = d = open(caminho, 'rb').read()
        self.tab = {}
        for i in range(_u16(d, 4)):
            tag, _, off, _ = struct.unpack_from('>4sIII', d, 12 + 16 * i)
            self.tab[tag.decode('latin-1')] = off
        head = self.tab['head']
        self.upm = _u16(d, head + 18)
        self.loca_longa = _i16(d, head + 50) == 1
        self.n_metricas = _u16(d, self.tab['hhea'] + 34)
        self.mapa = self._cmap()
        self.eixos = self._fvar()
        self.avar = self._avar()
        self.gv = self._gvar()

    # ------------------------------------------------------------ tabelas

    def nome(self, ident):
        d, p = self.d, self.tab.get('name')
        if p is None:
            return ''
        n, textos = _u16(d, p + 2), p + _u16(d, p + 4)
        for i in range(n):
            plat, _, _, nid, tam, off = struct.unpack_from('>HHHHHH', d, p + 6 + 12 * i)
            if nid == ident and plat == 3:
                return d[textos + off: textos + off + tam].decode('utf-16-be', 'replace')
        return ''

    def _cmap(self):
        d, base = self.d, self.tab['cmap']
        subs = {}
        for i in range(_u16(d, base + 2)):
            plat, enc, off = struct.unpack_from('>HHI', d, base + 4 + 8 * i)
            subs[(plat, enc)] = base + off
        for chave in ((3, 10), (0, 4), (3, 1), (0, 3)):
            if chave in subs:
                p = subs[chave]
                formato = _u16(d, p)
                if formato == 12:
                    m = {}
                    for g in range(_u32(d, p + 12)):
                        ini, fim, gid = struct.unpack_from('>III', d, p + 16 + 12 * g)
                        for c in range(ini, fim + 1):
                            m[c] = gid + c - ini
                    return m
                if formato == 4:
                    m, seg = {}, _u16(d, p + 6) // 2
                    fins = p + 14
                    inis = fins + 2 * seg + 2
                    deltas = inis + 2 * seg
                    faixas = deltas + 2 * seg
                    for i in range(seg):
                        fim, ini = _u16(d, fins + 2 * i), _u16(d, inis + 2 * i)
                        delta, ro = _i16(d, deltas + 2 * i), _u16(d, faixas + 2 * i)
                        for c in range(ini, min(fim, 0xFFFE) + 1):
                            if ro == 0:
                                g = (c + delta) & 0xFFFF
                            else:
                                g = _u16(d, faixas + 2 * i + ro + 2 * (c - ini))
                                g = (g + delta) & 0xFFFF if g else 0
                            if g:
                                m[c] = g
                    return m
        raise ValueError('a fonte não tem cmap formato 4 ou 12')

    def _fvar(self):
        d, p = self.d, self.tab.get('fvar')
        if p is None:
            return []
        ini, n, tam = _u16(d, p + 4), _u16(d, p + 8), _u16(d, p + 10)
        eixos = []
        for i in range(n):
            r = p + ini + i * tam
            eixos.append((d[r:r + 4].decode('latin-1'), _fixo(d, r + 4), _fixo(d, r + 8), _fixo(d, r + 12)))
        return eixos

    def _avar(self):
        d, p = self.d, self.tab.get('avar')
        if p is None:
            return None
        n, p = _u16(d, p + 6), p + 8
        mapas = []
        for _ in range(n):
            k, p = _u16(d, p), p + 2
            mapas.append([(_f2(d, p + 4 * j), _f2(d, p + 4 * j + 2)) for j in range(k)])
            p += 4 * k
        return mapas

    def _gvar(self):
        d, p = self.d, self.tab.get('gvar')
        if p is None:
            return None
        n_eixos, n_tuplas = _u16(d, p + 4), _u16(d, p + 6)
        tuplas_off = p + _u32(d, p + 8)
        n_letras, flags = _u16(d, p + 12), _u16(d, p + 14)
        dados = p + _u32(d, p + 16)
        if flags & 1:
            offs = [_u32(d, p + 20 + 4 * i) for i in range(n_letras + 1)]
        else:
            offs = [_u16(d, p + 20 + 2 * i) * 2 for i in range(n_letras + 1)]
        tuplas = [tuple(_f2(d, tuplas_off + 2 * (i * n_eixos + j)) for j in range(n_eixos)) for i in range(n_tuplas)]
        return n_eixos, tuplas, dados, offs

    # ------------------------------------------------------------ instância

    def coords(self, **valores):
        """Coordenadas normalizadas (com avar) para, por exemplo, coords(wght=600, opsz=14)."""
        out = []
        for i, (tag, lo, padrao, hi) in enumerate(self.eixos):
            v = max(lo, min(hi, valores.get(tag, padrao)))
            c = (v - padrao) / (padrao - lo) if v < padrao else (v - padrao) / (hi - padrao) if v > padrao else 0.0
            if self.avar:
                m = self.avar[i]
                for (a0, b0), (a1, b1) in zip(m, m[1:]):
                    if a0 <= c <= a1:
                        c = b0 if a1 == a0 else b0 + (c - a0) * (b1 - b0) / (a1 - a0)
                        break
            out.append(round(c * 16384) / 16384)
        return tuple(out)

    def _bruto(self, gid):
        d, loca, glyf = self.d, self.tab['loca'], self.tab['glyf']
        if self.loca_longa:
            a, b = _u32(d, loca + 4 * gid), _u32(d, loca + 4 * gid + 4)
        else:
            a, b = _u16(d, loca + 2 * gid) * 2, _u16(d, loca + 2 * gid + 2) * 2
        return d[glyf + a: glyf + b]

    def _hmtx(self, gid):
        d, h, n = self.d, self.tab['hmtx'], self.n_metricas
        avanco = _u16(d, h + 4 * min(gid, n - 1))
        lsb = _i16(d, h + 4 * gid + 2) if gid < n else _i16(d, h + 4 * n + 2 * (gid - n))
        return avanco, lsb

    @lru_cache(maxsize=None)
    def _contornos(self, gid, coords):
        """Contornos da letra nas coordenadas dela (sem deslocar a origem) e o x dos dois pontos fantasmas."""
        d = self._bruto(gid)
        avanco, lsb = self._hmtx(gid)
        nc, xmin = (_i16(d, 0), _i16(d, 2)) if d else (0, 0)
        fantasmas = [(xmin - lsb, 0), (xmin - lsb + avanco, 0), (0, 0), (0, 0)]
        if nc >= 0:
            fins, pts = _simples(d, nc) if d else ([], [])
            orig = [(x, y) for x, y, _ in pts] + fantasmas
            delta = self._variacao(gid, coords, orig, fins)
            novos = [(x + dx, y + dy) for (x, y), (dx, dy) in zip(orig, delta)]
            contornos, ini = [], 0
            for fim in fins:
                contornos.append([(novos[i][0], novos[i][1], pts[i][2]) for i in range(ini, fim + 1)])
                ini = fim + 1
        else:
            comps = _composta(d)
            orig = [(c[1], c[2]) for c in comps] + fantasmas
            delta = self._variacao(gid, coords, orig, None)
            novos = [(x + dx, y + dy) for (x, y), (dx, dy) in zip(orig, delta)]
            contornos = []
            for (cg, _, _, (a, b, c, e)), (ox, oy) in zip(comps, novos):
                sub, _, _ = self._contornos(cg, coords)
                for cont in sub:
                    contornos.append([(a * x + c * y + ox, b * x + e * y + oy, on) for x, y, on in cont])
        return contornos, novos[-4][0], novos[-3][0]

    def letra(self, gid, coords=()):
        """(contornos com a origem no lugar certo, avanço) da letra gid na instância coords."""
        contornos, x0, x1 = self._contornos(gid, tuple(coords))
        return [[(x - x0, y, on) for x, y, on in c] for c in contornos], x1 - x0

    def _variacao(self, gid, coords, orig, fins):
        n = len(orig)
        total = [[0.0, 0.0] for _ in range(n)]
        if not self.gv or not any(coords):
            return total
        n_eixos, tuplas, base, offs = self.gv
        d = self.d
        ini, fim = base + offs[gid], base + offs[gid + 1]
        if fim <= ini:
            return total
        cont = _u16(d, ini)
        q, p = ini + _u16(d, ini + 2), ini + 4
        cabecalhos = []
        for _ in range(cont & 0x0FFF):
            tam, idx = _u16(d, p), _u16(d, p + 2)
            p += 4
            if idx & 0x8000:
                pico = tuple(_f2(d, p + 2 * j) for j in range(n_eixos))
                p += 2 * n_eixos
            else:
                pico = tuplas[idx & 0x0FFF]
            faixa = None
            if idx & 0x4000:
                a = tuple(_f2(d, p + 2 * j) for j in range(n_eixos))
                b = tuple(_f2(d, p + 2 * j + 2 * n_eixos) for j in range(n_eixos))
                p += 4 * n_eixos
                faixa = (a, b)
            cabecalhos.append((tam, idx, pico, faixa))
        compartilhados = None
        if cont & 0x8000:
            compartilhados, q = _pontos(d, q)
        for tam, idx, pico, faixa in cabecalhos:
            prox = q + tam
            k = _escalar(coords, pico, faixa)
            if k:
                pts, r = _pontos(d, q) if idx & 0x2000 else (compartilhados, q)
                m = n if pts is None else len(pts)
                dx, r = _deltas(d, r, m)
                dy, r = _deltas(d, r, m)
                if pts is None:
                    cheio = list(zip(dx, dy))
                else:
                    expl = {i: (a, b) for i, a, b in zip(pts, dx, dy) if i < n}
                    cheio = _iup(orig, fins, expl, n) if fins is not None else [expl.get(i, (0, 0)) for i in range(n)]
                for i, (a, b) in enumerate(cheio):
                    total[i][0] += k * a
                    total[i][1] += k * b
            q = prox
        return total


# ---------------------------------------------------------------- peças da leitura

def _simples(d, nc):
    fins = [_u16(d, 10 + 2 * i) for i in range(nc)]
    n = fins[-1] + 1 if nc else 0
    p = 10 + 2 * nc
    p += 2 + _u16(d, p)                 # pula as instruções
    flags = []
    while len(flags) < n:
        f = d[p]
        p += 1
        flags.append(f)
        if f & 8:
            flags.extend([f] * d[p])
            p += 1
    flags = flags[:n]
    xs, x = [], 0
    for f in flags:
        if f & 2:
            x += d[p] if f & 16 else -d[p]
            p += 1
        elif not f & 16:
            x += _i16(d, p)
            p += 2
        xs.append(x)
    ys, y = [], 0
    for f in flags:
        if f & 4:
            y += d[p] if f & 32 else -d[p]
            p += 1
        elif not f & 32:
            y += _i16(d, p)
            p += 2
        ys.append(y)
    return fins, [(xs[i], ys[i], bool(flags[i] & 1)) for i in range(n)]


def _composta(d):
    p, comps = 10, []
    while True:
        fl, cg = _u16(d, p), _u16(d, p + 2)
        p += 4
        if fl & 1:
            a1, a2 = _i16(d, p), _i16(d, p + 2)
            p += 4
        else:
            a1, a2 = struct.unpack_from('>bb', d, p)
            p += 2
        if not fl & 2:
            raise NotImplementedError('componente posicionado por pontos')
        m = (1.0, 0.0, 0.0, 1.0)
        if fl & 8:
            s = _f2(d, p)
            m, p = (s, 0.0, 0.0, s), p + 2
        elif fl & 0x40:
            m, p = (_f2(d, p), 0.0, 0.0, _f2(d, p + 2)), p + 4
        elif fl & 0x80:
            m, p = (_f2(d, p), _f2(d, p + 2), _f2(d, p + 4), _f2(d, p + 6)), p + 8
        comps.append((cg, a1, a2, m))
        if not fl & 0x20:
            return comps


def _pontos(d, p):
    """Números de ponto compactados. None quer dizer: todos os pontos."""
    b0 = d[p]
    p += 1
    if b0 == 0:
        return None, p
    if b0 & 0x80:
        total, p = ((b0 & 0x7F) << 8) | d[p], p + 1
    else:
        total = b0
    pts, ultimo = [], 0
    while len(pts) < total:
        ctrl = d[p]
        p += 1
        for _ in range((ctrl & 0x7F) + 1):
            if ctrl & 0x80:
                v, p = _u16(d, p), p + 2
            else:
                v, p = d[p], p + 1
            ultimo += v
            pts.append(ultimo)
    return pts, p


def _deltas(d, p, n):
    out = []
    while len(out) < n:
        ctrl = d[p]
        p += 1
        run = (ctrl & 0x3F) + 1
        tipo = ctrl & 0xC0
        if tipo == 0x80:
            out += [0] * run
        elif tipo == 0x40:
            out += [_i16(d, p + 2 * k) for k in range(run)]
            p += 2 * run
        elif tipo == 0xC0:
            out += [_i32(d, p + 4 * k) for k in range(run)]
            p += 4 * run
        else:
            out += list(struct.unpack_from('>%db' % run, d, p))
            p += run
    return out[:n], p


def _escalar(coords, pico, faixa):
    k = 1.0
    for i, pk in enumerate(pico):
        if pk == 0:
            continue
        lo, hi = (faixa[0][i], faixa[1][i]) if faixa else (min(0.0, pk), max(0.0, pk))
        if lo > pk or pk > hi or (lo < 0 < hi):
            continue
        v = coords[i]
        if v == pk:
            continue
        if v <= lo or hi <= v:
            return 0.0
        k *= (v - lo) / (pk - lo) if v < pk else (v - hi) / (pk - hi)
    return k


def _iup(orig, fins, expl, n):
    """Deltas dos pontos que a variação não citou: interpolados entre os vizinhos citados de cada contorno."""
    out = [expl.get(i) for i in range(n)]
    ini = 0
    for fim in fins:
        tocados = [i for i in range(ini, fim + 1) if out[i] is not None]
        if not tocados:
            for i in range(ini, fim + 1):
                out[i] = (0, 0)
        elif len(tocados) == 1:
            for i in range(ini, fim + 1):
                if out[i] is None:
                    out[i] = out[tocados[0]]
        else:
            for j, a in enumerate(tocados):
                b = tocados[(j + 1) % len(tocados)]
                i = a
                while True:
                    i = i + 1 if i < fim else ini
                    if i == b:
                        break
                    out[i] = (_interp(orig, i, a, b, 0, out), _interp(orig, i, a, b, 1, out))
        ini = fim + 1
    return [v if v is not None else (0, 0) for v in out]


def _interp(orig, i, a, b, eixo, out):
    x, x1, x2 = orig[i][eixo], orig[a][eixo], orig[b][eixo]
    d1, d2 = out[a][eixo], out[b][eixo]
    if x1 == x2:
        return d1 if d1 == d2 else 0
    if x1 > x2:
        x1, x2, d1, d2 = x2, x1, d2, d1
    if x <= x1:
        return d1
    if x >= x2:
        return d2
    return d1 + (x - x1) * (d2 - d1) / (x2 - x1)


# ---------------------------------------------------------------- saída

def _r(v):
    return str(int(round(v)))


def caminho_svg(contornos):
    """Contornos TrueType (pontos na curva e de controle) em comandos SVG (M, L, Q, Z), em unidades da fonte."""
    partes = []
    for c in contornos:
        if not c:
            continue
        k = next((i for i, p in enumerate(c) if p[2]), None)
        if k is None:   # só pontos de controle: começa no meio entre o último e o primeiro
            ini = ((c[-1][0] + c[0][0]) / 2, (c[-1][1] + c[0][1]) / 2)
            seq = list(c)
        else:
            ini = c[k][:2]
            seq = c[k + 1:] + c[:k]
        partes.append('M%s %s' % (_r(ini[0]), _r(ini[1])))
        fora = None
        pontos = seq + [(ini[0], ini[1], True)]   # volta ao começo; uma reta final é o próprio Z
        for j, (x, y, on) in enumerate(pontos):
            if on:
                if fora:
                    partes.append('Q%s %s %s %s' % (_r(fora[0]), _r(fora[1]), _r(x), _r(y)))
                elif j < len(pontos) - 1:
                    partes.append('L%s %s' % (_r(x), _r(y)))
                fora = None
            else:
                if fora:
                    partes.append('Q%s %s %s %s' % (_r(fora[0]), _r(fora[1]), _r((fora[0] + x) / 2), _r((fora[1] + y) / 2)))
                fora = (x, y)
        partes.append('Z')
    return ''.join(partes)
