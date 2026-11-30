import math
import random
import pygame

pygame.init()
LARGURA, ALTURA = 960, 540
tela = pygame.display.set_mode((LARGURA, ALTURA))
pygame.display.set_caption("O Sonho do Hexa")
relogio = pygame.time.Clock()

fonte_numero = pygame.font.SysFont("arial", 40, bold=True)
fonte_botao = pygame.font.SysFont("arial", 36, bold=True)

# cenário da tela de início
MURO_TOPO = 245        # onde o muro é "cortado": acima dele aparece a favela e o céu
CHAO_TOPO = 455        # onde começa o chão de terra
PRETO = (15, 15, 15)

# botões da tela de início
botao_jogar = pygame.Rect(0, 0, 260, 60)
botao_jogar.center = (LARGURA // 2, 305)
botao_sair = pygame.Rect(0, 0, 260, 60)
botao_sair.center = (LARGURA // 2, 385)

# jogador (parkour)
jogador = pygame.Rect(100, 300, 40, 60)
vx = 0
vy = 0
no_chao = False

# constantes do parkour
VELOCIDADE = 5
GRAVIDADE = 0.6
FORCA_PULO = -13
CHAO_Y = 480

tela_atual = "inicio"  # "inicio" ou "parkour"


def misturar(cor, tom, t):
    # mistura a cor com um tom (t = 0 fica igual, t = 1 vira o tom)
    return tuple(int(cor[i] * (1 - t) + tom[i] * t) for i in range(3))


def desenhar_ceu(fundo, largura, horizonte, rng):
    # degradê de fim de tarde: azul-roxo no alto, rosa no meio, laranja no horizonte
    pontos = [(0.0, (45, 40, 105)), (0.45, (150, 65, 135)), (0.75, (245, 120, 95)), (1.0, (255, 190, 95))]
    for y in range(horizonte + 20):
        t = min(y / horizonte, 1.0)
        cor = pontos[-1][1]
        for i in range(len(pontos) - 1):
            t0, c0 = pontos[i]
            t1, c1 = pontos[i + 1]
            if t0 <= t <= t1:
                cor = misturar(c0, c1, (t - t0) / (t1 - t0))
                break
        pygame.draw.line(fundo, cor, (0, y), (largura, y))

    # sol baixo, com um brilho em volta
    sol = (710, horizonte - 5)
    brilho = pygame.Surface((largura, horizonte + 40), pygame.SRCALPHA)
    for raio, alfa in ((120, 25), (90, 40), (65, 60)):
        pygame.draw.circle(brilho, (255, 200, 110, alfa), sol, raio)
    fundo.blit(brilho, (0, 0))
    pygame.draw.circle(fundo, (255, 225, 140), sol, 40)

    # nuvens alongadas
    nuvens = pygame.Surface((largura, horizonte), pygame.SRCALPHA)
    for _ in range(7):
        cx = rng.randint(0, largura)
        cy = rng.randint(30, horizonte - 80)
        for k in range(4):
            pygame.draw.ellipse(nuvens, (255, 150, 150, 70),
                                (cx + k * 35 - 60, cy + rng.randint(-6, 6), rng.randint(90, 150), rng.randint(14, 24)))
    fundo.blit(nuvens, (0, 0))


def desenhar_favela(fundo, largura, horizonte, rng, base, amp, fase, escala, tamanho, neblina, luzes):
    # morro cheio de casinhas empilhadas; "neblina" = (cor, quanto) deixa a camada mais distante e apagada
    paleta = [(200, 120, 90), (210, 170, 110), (120, 150, 170), (170, 100, 120),
              (230, 200, 150), (110, 140, 110), (190, 90, 70)]
    x = -10
    while x < largura:
        w = rng.randint(tamanho, tamanho + 14)
        altura_morro = base + amp * (0.5 + 0.5 * math.sin(x / escala + fase))
        topo = horizonte - altura_morro
        y = horizonte + 12
        while y > topo:
            h = rng.randint(int(tamanho * 0.7), tamanho)
            cor = misturar(rng.choice(paleta), neblina[0], neblina[1])
            casa = pygame.Rect(x + rng.randint(-3, 3), y - h, w, h)
            pygame.draw.rect(fundo, cor, casa)
            pygame.draw.rect(fundo, misturar(cor, (30, 20, 40), 0.45), (casa.x, casa.y, casa.w, max(2, h // 8)))  # laje
            pygame.draw.line(fundo, misturar(cor, (30, 20, 40), 0.3), (casa.right - 1, casa.y), (casa.right - 1, casa.bottom), 2)
            if rng.random() < luzes:  # janela acesa
                pygame.draw.rect(fundo, (255, 215, 120),
                                 (casa.x + rng.randint(3, max(4, w - 8)), casa.y + h // 3, max(2, w // 7), max(3, w // 5)))
            y -= h
        # caixa d'água ou antena no topo da pilha
        sorteio = rng.random()
        if sorteio < 0.22:
            caixa = misturar((110, 130, 150), neblina[0], neblina[1])
            pygame.draw.rect(fundo, caixa, (x + 3, y - 11, max(8, w // 2), 11))
            pygame.draw.rect(fundo, misturar(caixa, (20, 20, 30), 0.5), (x + 3, y - 13, max(8, w // 2), 3))
        elif sorteio < 0.37:
            ponta = misturar((40, 30, 50), neblina[0], neblina[1])
            pygame.draw.line(fundo, ponta, (x + w // 2, y), (x + w // 2, y - 16), 2)
            pygame.draw.line(fundo, ponta, (x + w // 2 - 5, y - 11), (x + w // 2 + 5, y - 11), 2)
        x += w


def desenhar_muro(fundo, largura, altura, rng):
    # muro de tijolos cortado no meio da tela, com capeamento de concreto em cima
    altura_muro = altura - MURO_TOPO
    pygame.draw.rect(fundo, (95, 80, 70), (0, MURO_TOPO, largura, altura_muro))  # argamassa

    tijolo_w, tijolo_h, junta = 90, 32, 4
    for linha in range(altura_muro // tijolo_h + 2):
        y = MURO_TOPO + linha * tijolo_h
        deslocamento = -(tijolo_w // 2) if linha % 2 else 0
        for coluna in range(largura // tijolo_w + 2):
            x = coluna * tijolo_w + deslocamento
            cor = (rng.randint(150, 185), rng.randint(65, 90), rng.randint(50, 70))
            pygame.draw.rect(fundo, cor, (x + junta // 2, y + junta // 2, tijolo_w - junta, tijolo_h - junta))

    # luz de fim de tarde batendo no muro
    luz = pygame.Surface((largura, altura_muro), pygame.SRCALPHA)
    for y in range(altura_muro):
        alfa = int(90 * (1 - y / altura_muro))
        pygame.draw.line(luz, (255, 150, 50, alfa), (0, y), (largura, y))
    fundo.blit(luz, (0, MURO_TOPO))

    # capeamento
    pygame.draw.rect(fundo, (175, 165, 150), (0, MURO_TOPO, largura, 14))
    pygame.draw.line(fundo, (225, 215, 200), (0, MURO_TOPO), (largura, MURO_TOPO), 3)
    pygame.draw.rect(fundo, (70, 60, 52), (0, MURO_TOPO + 14, largura, 4))
    for x in range(60, largura, 120):
        pygame.draw.line(fundo, (120, 110, 100), (x, MURO_TOPO + 2), (x, MURO_TOPO + 13), 2)


def pentagono(centro, raio, rotacao):
    return [(centro[0] + raio * math.cos(math.radians(rotacao + 72 * i)),
             centro[1] + raio * math.sin(math.radians(rotacao + 72 * i))) for i in range(5)]


def desenhar_bola(fundo, centro, raio=24):
    cx, cy = centro
    pygame.draw.ellipse(fundo, (60, 40, 25), (cx - raio, cy + raio - 8, raio * 2, 14))  # sombra no chão
    pygame.draw.circle(fundo, (225, 225, 220), centro, raio)
    pygame.draw.circle(fundo, (248, 248, 244), (cx - 3, cy - 3), raio - 5)  # brilho

    # costuras: do remendo central para os 5 grandes, e destes para os 5 pequenos
    for k in range(5):
        a = math.radians(-90 + 72 * k)
        grande = (cx + 18 * math.cos(a), cy + 18 * math.sin(a))
        pygame.draw.line(fundo, (70, 70, 70), centro, grande, 2)
        for lado in (-36, 36):
            b = math.radians(-90 + 72 * k + lado)
            pequeno = (cx + 19 * math.cos(b), cy + 19 * math.sin(b))
            pygame.draw.line(fundo, (70, 70, 70), grande, pequeno, 2)

    # remendos pretos: 1 central + 5 grandes + 5 pequenos
    pygame.draw.polygon(fundo, PRETO, pentagono(centro, 8, -90))
    for k in range(5):
        a = math.radians(-90 + 72 * k)
        pygame.draw.polygon(fundo, PRETO, pentagono((cx + 18 * math.cos(a), cy + 18 * math.sin(a)), 5.5, -90 + 72 * k + 180))
        b = math.radians(-54 + 72 * k)
        pygame.draw.polygon(fundo, PRETO, pentagono((cx + 19 * math.cos(b), cy + 19 * math.sin(b)), 3.8, -54 + 72 * k))
    pygame.draw.circle(fundo, (40, 40, 40), centro, raio, 2)


# ---------------------------------------------------------------- letras de grafite
# As letras são desenhadas por mim, com traços grossos e arredondados, em vez de usar uma fonte do
# sistema. Assim os vazios (do O, D, H, N, e...) ficam bem abertos e o contorno preto não fecha eles.
# Medidas em "unidades de desenho": a letra maiúscula tem 100 de altura, y cresce para baixo.

ESPESSURA = 15   # grossura do traço
FOLGA = 40       # espaço em cima e embaixo (para o chapéu do "Ô")
ENTRE_LETRAS = 6
LARGURA_ESPACO = 34


def arco(cx, cy, rx, ry, a0, a1):
    # pontos de um arco de elipse (ângulos em graus; 0 = direita, 90 = embaixo, 270 = em cima)
    passos = max(8, int(abs(a1 - a0) / 6))
    pontos = []
    for i in range(passos + 1):
        a = math.radians(a0 + (a1 - a0) * i / passos)
        pontos.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    return pontos


def anel(cx, cy, rx, ry):
    return arco(cx, cy, rx, ry, 0, 360)


def t(pontos, espessura=ESPESSURA):
    return (pontos, espessura)


GLIFOS = {
    "O": (76, [t(anel(38, 50, 30, 42))]),
    "Ô": (76, [t(anel(38, 50, 30, 42)), t([(24, -14), (38, -26), (52, -14)])]),
    "S": (66, [t(arco(33, 29, 25, 21, 330, 90) + arco(33, 71, 25, 21, 270, 510))]),
    "H": (70, [t([(8, 8), (8, 92)]), t([(62, 8), (62, 92)]), t([(8, 50), (62, 50)])]),
    "F": (58, [t([(8, 92), (8, 8), (50, 8)]), t([(8, 48), (42, 48)])]),
    "E": (58, [t([(50, 8), (8, 8), (8, 92), (50, 92)]), t([(8, 50), (44, 50)])]),
    "N": (70, [t([(8, 92), (8, 8), (62, 92), (62, 8)])]),
    "M": (90, [t([(8, 92), (8, 8), (45, 62), (82, 8), (82, 92)])]),
    "o": (56, [t(anel(28, 66, 20, 26))]),
    "n": (52, [t([(8, 40), (8, 92)]), t(arco(26, 66, 18, 26, 180, 360)), t([(44, 66), (44, 92)])]),
    "h": (52, [t([(8, 8), (8, 92)]), t(arco(26, 66, 18, 26, 180, 360)), t([(44, 66), (44, 92)])]),
    "d": (56, [t(anel(28, 66, 20, 26)), t([(48, 8), (48, 92)])]),
    "a": (54, [t(anel(27, 66, 19, 26)), t([(46, 40), (46, 92)])]),
    "e": (56, [t(arco(28, 66, 20, 26, 13, -290)), t([(8, 72), (48, 72)], 13)]),
    "x": (52, [t([(8, 40), (44, 92)]), t([(44, 40), (8, 92)])]),
}


def mascara_letra(letra, cor, escala, afinar=0):
    # desenha a letra numa cor só (com 2x de resolução e depois reduz, para as bordas ficarem lisas)
    # "afinar" deixa todos os traços mais finos, usado nas linhas internas
    largura, tracos = GLIFOS[letra]
    ss = 2
    e = escala * ss
    w = int(largura * e) + 1
    h = int((100 + 2 * FOLGA) * e)
    sup = pygame.Surface((w, h), pygame.SRCALPHA)
    sup.fill((cor[0], cor[1], cor[2], 0))
    for pontos, espessura in tracos:
        espessura = espessura - afinar
        if espessura <= 1:
            continue
        raio = max(1, int(espessura * e / 2))
        pts = [(x * e, (y + FOLGA) * e) for x, y in pontos]
        for p0, p1 in zip(pts, pts[1:]):
            pygame.draw.line(sup, cor, p0, p1, raio * 2)
        for px, py in pts:
            pygame.draw.circle(sup, cor, (int(px), int(py)), raio)
    return pygame.transform.smoothscale(sup, (max(1, w // ss), max(1, h // ss)))


def criar_letra_grafite(letra, escala, cor, cor_extrusao, cor_contorno, profundidade=4, borda=3, linha_interna=True):
    # letra com contorno preto, linha preta por dentro e extrusão na diagonal (3D "fake")
    face = mascara_letra(letra, cor, escala)
    lado = mascara_letra(letra, cor_extrusao, escala)
    preto = mascara_letra(letra, cor_contorno, escala)
    margem = profundidade + borda * 2 + 2
    w, h = face.get_size()
    superficie = pygame.Surface((w + margem * 2, h + margem * 2), pygame.SRCALPHA)

    voltas = [(ox, oy) for ox in range(-borda, borda + 1) for oy in range(-borda, borda + 1)
              if ox * ox + oy * oy <= borda * borda]

    # contorno preto em volta de todo o volume (da frente até o fundo da extrusão)
    for i in range(profundidade, -1, -1):
        for ox, oy in voltas:
            superficie.blit(preto, (margem + i + ox, margem + i + oy))
    # lateral 3D (camadas deslocadas)
    for i in range(profundidade, 0, -1):
        superficie.blit(lado, (margem + i, margem + i))
    # contorno preto da face da frente, separa a frente da lateral
    for ox, oy in voltas:
        superficie.blit(preto, (margem + ox, margem + oy))
    # face da frente
    superficie.blit(face, (margem, margem))

    # linhas internas: um fio preto acompanhando o formato por dentro da letra
    if linha_interna:
        recuo, fio = 3.2, 2.2  # em unidades de desenho
        superficie.blit(mascara_letra(letra, cor_contorno, escala, afinar=2 * recuo), (margem, margem))
        superficie.blit(mascara_letra(letra, cor, escala, afinar=2 * (recuo + fio)), (margem, margem))
    return superficie


def criar_titulo_curvo(texto, centro, escala, curvatura=0.0003):
    # cada letra vai para a parábola y = centro_y + curvatura * dx² e gira com a inclinação
    rng = random.Random(7)
    avancos = [(LARGURA_ESPACO if letra == " " else GLIFOS[letra][0] + ENTRE_LETRAS) * escala for letra in texto]
    x = centro[0] - (sum(avancos) - ENTRE_LETRAS * escala) / 2
    pecas = []

    for letra, avanco in zip(texto, avancos):
        if letra != " ":
            imagem = criar_letra_grafite(letra, escala, (250, 220, 70), (30, 130, 60), PRETO)
            cx = x + GLIFOS[letra][0] * escala / 2
            dx = cx - centro[0]
            cy = centro[1] + curvatura * dx ** 2
            angulo = -math.degrees(math.atan(2 * curvatura * dx)) + rng.uniform(-3, 3)  # leve tremida de grafite
            girada = pygame.transform.rotate(imagem, angulo)
            pecas.append((girada, girada.get_rect(center=(cx, cy))))
        x += avanco
    return pecas


def criar_texto_grafite(texto, escala, cor, cor_lado, profundidade, borda):
    # palavra reta em estilo grafite (usada nas "tags" do muro)
    margem = profundidade + borda * 2 + 2
    avancos = [int((LARGURA_ESPACO if letra == " " else GLIFOS[letra][0] + ENTRE_LETRAS) * escala) for letra in texto]
    altura = int((100 + 2 * FOLGA) * escala) + margem * 2
    superficie = pygame.Surface((sum(avancos) + margem * 2, altura), pygame.SRCALPHA)
    x = 0
    for letra, avanco in zip(texto, avancos):
        if letra != " ":
            imagem = criar_letra_grafite(letra, escala, cor, cor_lado, PRETO, profundidade, borda)
            superficie.blit(imagem, (x, 0))
        x += avanco
    return superficie


# ---------------------------------------------------------------- grafites no muro

def criar_graffiti_taca():
    # taça da Copa do Mundo estilizada
    s = pygame.Surface((130, 180), pygame.SRCALPHA)
    ouro, ouro_esc, verde = (245, 195, 50), (200, 140, 25), (30, 150, 80)

    corpo = [(48, 150), (82, 150), (76, 122), (92, 92), (104, 62), (94, 46),
             (36, 46), (26, 62), (38, 92), (54, 122)]
    sombra = [(65, 46), (94, 46), (104, 62), (92, 92), (76, 122), (82, 150), (65, 150)]
    pygame.draw.polygon(s, ouro, corpo)
    pygame.draw.polygon(s, ouro_esc, sombra)
    pygame.draw.line(s, (255, 235, 140), (40, 68), (50, 108), 4)  # brilho
    pygame.draw.rect(s, verde, (32, 150, 66, 10))                  # faixa verde da base
    pygame.draw.rect(s, ouro_esc, (28, 160, 74, 14))               # base
    pygame.draw.circle(s, ouro, (65, 34), 28)                      # globo
    pygame.draw.ellipse(s, ouro_esc, (37, 26, 56, 16), 2)
    pygame.draw.ellipse(s, ouro_esc, (53, 6, 24, 56), 2)

    # contornos pretos de spray
    pygame.draw.polygon(s, PRETO, corpo, 4)
    pygame.draw.rect(s, PRETO, (32, 150, 66, 10), 3)
    pygame.draw.rect(s, PRETO, (28, 160, 74, 14), 3)
    pygame.draw.circle(s, PRETO, (65, 34), 28, 4)
    return s


def criar_graffiti_jogador():
    # silhueta de jogador comemorando, em estêncil preto, com camisa amarela número 9
    # (é um desenho genérico em homenagem ao Fenômeno, não um retrato)
    s = pygame.Surface((160, 220), pygame.SRCALPHA)
    amarelo, verde, azul = (250, 215, 50), (25, 140, 70), (30, 70, 170)

    # braços abertos
    pygame.draw.line(s, PRETO, (58, 70), (18, 28), 14)
    pygame.draw.line(s, PRETO, (102, 70), (142, 28), 14)
    pygame.draw.circle(s, PRETO, (16, 24), 9)
    pygame.draw.circle(s, PRETO, (144, 24), 9)
    # cabeça e pescoço
    pygame.draw.circle(s, PRETO, (80, 30), 18)
    pygame.draw.rect(s, PRETO, (74, 44, 12, 14))
    # pernas em passada, meiões brancos e chuteiras
    pygame.draw.line(s, PRETO, (68, 150), (48, 185), 16)
    pygame.draw.line(s, PRETO, (48, 185), (30, 206), 14)
    pygame.draw.line(s, PRETO, (92, 150), (118, 175), 16)
    pygame.draw.line(s, PRETO, (118, 175), (128, 203), 14)
    pygame.draw.line(s, (240, 240, 240), (44, 190), (34, 203), 9)
    pygame.draw.line(s, (240, 240, 240), (120, 180), (126, 198), 9)
    pygame.draw.ellipse(s, PRETO, (14, 202, 28, 13))
    pygame.draw.ellipse(s, PRETO, (116, 199, 30, 13))
    # camisa e calção
    camisa = [(56, 56), (104, 56), (98, 130), (62, 130)]
    pygame.draw.polygon(s, amarelo, camisa)
    pygame.draw.polygon(s, PRETO, camisa, 3)
    pygame.draw.polygon(s, verde, [(70, 56), (90, 56), (80, 70)])
    calcao = [(62, 130), (98, 130), (104, 158), (80, 152), (56, 158)]
    pygame.draw.polygon(s, azul, calcao)
    pygame.draw.polygon(s, PRETO, calcao, 3)
    numero = fonte_numero.render("9", True, verde)
    s.blit(numero, numero.get_rect(center=(80, 100)))
    return s


def criar_graffiti_bandeira():
    # bandeira do Brasil
    s = pygame.Surface((180, 130), pygame.SRCALPHA)
    pygame.draw.rect(s, (20, 150, 70), (5, 5, 170, 120))
    losango = [(90, 12), (168, 65), (90, 118), (12, 65)]
    pygame.draw.polygon(s, (255, 220, 40), losango)
    pygame.draw.circle(s, (25, 60, 150), (90, 65), 32)
    faixa = [(90 + dx, 70 - 0.2 * dx + 0.006 * dx * dx) for dx in range(-26, 27, 4)]
    pygame.draw.lines(s, (250, 250, 250), False, faixa, 6)
    for estrela in ((76, 52), (100, 50), (88, 58), (108, 60), (72, 62)):
        pygame.draw.circle(s, (250, 250, 250), estrela, 2)

    pygame.draw.polygon(s, PRETO, losango, 3)
    pygame.draw.circle(s, PRETO, (90, 65), 32, 3)
    pygame.draw.rect(s, PRETO, (5, 5, 170, 120), 5)
    return s


def colar_grafite(fundo, superficie, centro, angulo, escala, rng, gotas=3):
    # dá cara de tinta spray (borda macia, respingos e escorridos) e cola no fundo
    w, h = superficie.get_size()
    suave = pygame.transform.smoothscale(superficie, (w * 3 // 4, h * 3 // 4))
    suave = pygame.transform.smoothscale(suave, (w, h))

    # espaço extra embaixo para a tinta escorrer
    final = pygame.Surface((w, h + 40), pygame.SRCALPHA)
    final.blit(suave, (0, 0))

    for _ in range(40):  # respingos em volta
        x, y = rng.randint(0, w - 1), rng.randint(0, h - 1)
        cor = suave.get_at((x, y))
        if cor.a > 150:
            raio, ang = rng.uniform(8, 16), rng.uniform(0, 2 * math.pi)
            px, py = int(x + raio * math.cos(ang)), int(y + raio * math.sin(ang))
            if 0 <= px < w and 0 <= py < h + 40:
                pygame.draw.circle(final, (cor.r, cor.g, cor.b, 200), (px, py), rng.randint(1, 2))

    for _ in range(gotas):  # escorridos saindo da parte de baixo
        x = rng.randint(int(w * 0.15), int(w * 0.85))
        y = h - 1
        while y > 0 and suave.get_at((x, y)).a < 150:
            y -= 1
        if y > h // 2:
            cor = suave.get_at((x, y))
            fim = y + rng.randint(12, 32)
            pygame.draw.line(final, (cor.r, cor.g, cor.b, 230), (x, y), (x, fim), 3)
            pygame.draw.circle(final, (cor.r, cor.g, cor.b, 230), (x, fim), 3)

    final.fill((255, 255, 255, 235), special_flags=pygame.BLEND_RGBA_MULT)  # a tinta deixa o tijolo aparecer
    final = pygame.transform.rotozoom(final, angulo, escala)
    fundo.blit(final, final.get_rect(center=centro))


def desenhar_graffitis(fundo, rng):
    # esquerda: jogador e taça | direita: bandeira e a tag "FENÔMENO" (os botões ficam no meio)
    colar_grafite(fundo, criar_graffiti_jogador(), (95, 355), -4, 0.7, rng)
    colar_grafite(fundo, criar_graffiti_taca(), (250, 352), 5, 0.8, rng)
    colar_grafite(fundo, criar_graffiti_bandeira(), (795, 345), -6, 0.9, rng)
    tag = criar_texto_grafite("FENÔMENO", 0.45, (250, 220, 70), (30, 130, 60), 3, 2)
    colar_grafite(fundo, tag, (795, 432), -5, 1.0, rng, gotas=4)


def criar_fundo_inicio(largura, altura):
    rng = random.Random(3)
    fundo = pygame.Surface((largura, altura))

    desenhar_ceu(fundo, largura, MURO_TOPO, rng)
    # favela em dois planos: o de trás mais alto e apagado, o da frente mais baixo e colorido
    desenhar_favela(fundo, largura, MURO_TOPO, rng, base=55, amp=75, fase=0.8, escala=140,
                    tamanho=22, neblina=((130, 90, 140), 0.55), luzes=0.2)
    desenhar_favela(fundo, largura, MURO_TOPO, rng, base=15, amp=55, fase=2.2, escala=95,
                    tamanho=34, neblina=((70, 40, 70), 0.2), luzes=0.35)
    desenhar_muro(fundo, largura, altura, rng)
    desenhar_graffitis(fundo, rng)

    # chão de terra batida
    pygame.draw.rect(fundo, (140, 100, 62), (0, CHAO_TOPO, largura, altura - CHAO_TOPO))
    pygame.draw.line(fundo, (90, 62, 38), (0, CHAO_TOPO), (largura, CHAO_TOPO), 4)
    for _ in range(220):
        px = rng.randint(0, largura)
        py = rng.randint(CHAO_TOPO + 6, altura)
        tom = rng.randint(95, 165)
        pygame.draw.circle(fundo, (tom, int(tom * 0.7), int(tom * 0.45)), (px, py), rng.randint(1, 3))

    desenhar_bola(fundo, (largura // 2, 496))
    return fundo


def desenhar_botao(retangulo, texto, mouse_pos):
    # botão em forma de tábua de madeira pregada no muro
    em_cima = retangulo.collidepoint(mouse_pos)
    cor = (185, 130, 70) if em_cima else (150, 105, 58)
    pygame.draw.rect(tela, (40, 25, 12), retangulo.move(4, 5), border_radius=6)  # sombra
    pygame.draw.rect(tela, cor, retangulo, border_radius=6)
    for i in range(1, 4):  # veios da madeira
        y = retangulo.y + i * retangulo.height // 4
        pygame.draw.line(tela, (120, 82, 45), (retangulo.x + 8, y), (retangulo.right - 8, y), 1)
    pygame.draw.rect(tela, (70, 45, 22), retangulo, 3, border_radius=6)
    for prego_x in (retangulo.x + 12, retangulo.right - 12):
        pygame.draw.circle(tela, (60, 60, 60), (prego_x, retangulo.centery), 4)

    sombra = fonte_botao.render(texto, True, (40, 25, 12))
    imagem = fonte_botao.render(texto, True, (255, 255, 255))
    tela.blit(sombra, sombra.get_rect(center=(retangulo.centerx + 2, retangulo.centery + 2)))
    tela.blit(imagem, imagem.get_rect(center=retangulo.center))


# a tela de início é estática, então monto tudo uma vez só
TITULO = "O Sonho do Hexa"
CENTRO_TITULO = (LARGURA // 2, 130)
ESCALA_TITULO = 0.85   # tamanho das letras do título (sobe ou desce para aumentar/diminuir)
fundo_inicio = criar_fundo_inicio(LARGURA, ALTURA)
titulo_pecas = criar_titulo_curvo(TITULO, CENTRO_TITULO, ESCALA_TITULO)

rodando = True
while rodando:
    mouse_pos = pygame.mouse.get_pos()

    for evento in pygame.event.get():
        if evento.type == pygame.QUIT:
            rodando = False

        if tela_atual == "inicio":
            if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                if botao_jogar.collidepoint(evento.pos):
                    tela_atual = "parkour"
                if botao_sair.collidepoint(evento.pos):
                    rodando = False
            if evento.type == pygame.KEYDOWN and evento.key == pygame.K_RETURN:
                tela_atual = "parkour"

        elif tela_atual == "parkour":
            if evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_SPACE and no_chao:
                    vy = FORCA_PULO
                if evento.key == pygame.K_ESCAPE:
                    tela_atual = "inicio"

    if tela_atual == "inicio":
        tela.blit(fundo_inicio, (0, 0))
        for imagem, retangulo in titulo_pecas:
            tela.blit(imagem, retangulo)
        desenhar_botao(botao_jogar, "Jogar", mouse_pos)
        desenhar_botao(botao_sair, "Sair", mouse_pos)

    elif tela_atual == "parkour":
        # movimento horizontal
        teclas = pygame.key.get_pressed()
        vx = 0
        if teclas[pygame.K_LEFT] or teclas[pygame.K_a]:
            vx = -VELOCIDADE
        if teclas[pygame.K_RIGHT] or teclas[pygame.K_d]:
            vx = VELOCIDADE
        jogador.x += vx

        # gravidade
        vy += GRAVIDADE
        jogador.y += vy

        # chão
        no_chao = False
        if jogador.bottom >= CHAO_Y:
            jogador.bottom = CHAO_Y
            vy = 0
            no_chao = True

        # desenho
        tela.fill((30, 30, 40))
        pygame.draw.rect(tela, (80, 160, 80), (0, CHAO_Y, LARGURA, ALTURA - CHAO_Y))
        pygame.draw.rect(tela, (240, 200, 60), jogador)

    pygame.display.flip()
    relogio.tick(60)

pygame.quit()
