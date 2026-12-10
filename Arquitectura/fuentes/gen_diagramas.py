"""Genera los SVG de contenedores (C4 nivel 2), despliegue y secuencia asíncrona del Canal Retail (G4)."""
import sys
from html import escape

FONT = "Arial, Helvetica, sans-serif"
AZUL_PERSONA = "#08427b"
AZUL_CONT = "#438dd5"
GRIS_EXT = "#8a8a8a"
LINEA = "#555555"


class Svg:
    def __init__(self, w, h):
        self.w, self.h, self.p = w, h, []

    def add(self, s):
        self.p.append(s)

    def text(self, x, y, lines, size=14, color="#fff", weight="normal", anchor="middle", italic=False, lh=None):
        lh = lh or size * 1.25
        st = ' font-style="italic"' if italic else ""
        for i, ln in enumerate(lines):
            self.add(f'<text x="{x}" y="{y + i * lh:.1f}" font-family="{FONT}" font-size="{size}" '
                     f'fill="{color}" font-weight="{weight}" text-anchor="{anchor}"{st}>{escape(ln)}</text>')

    def caja(self, x, y, w, h, fill, titulo, tipo, desc=(), dashed=False, stroke=None, rx=10, tcolor="#fff"):
        da = ' stroke-dasharray="8 5"' if dashed else ""
        stroke = stroke or fill
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="2"{da}/>')
        cy = y + 30
        self.text(x + w / 2, cy, [titulo], 18, tcolor, "bold")
        self.text(x + w / 2, cy + 20, [tipo], 12, tcolor, italic=True)
        self.text(x + w / 2, cy + 46, list(desc), 13, tcolor)

    def cilindro(self, x, y, w, h, fill, titulo, tipo, desc=()):
        ry = 14
        self.add(f'<path d="M{x},{y + ry} A{w / 2},{ry} 0 0 1 {x + w},{y + ry} V{y + h - ry} '
                 f'A{w / 2},{ry} 0 0 1 {x},{y + h - ry} Z" fill="{fill}" stroke="{fill}" stroke-width="2"/>')
        self.add(f'<ellipse cx="{x + w / 2}" cy="{y + ry}" rx="{w / 2}" ry="{ry}" fill="none" stroke="#2e6aa8" stroke-width="2"/>')
        self.text(x + w / 2, y + 48, [titulo], 18, "#fff", "bold")
        self.text(x + w / 2, y + 68, [tipo], 12, "#fff", italic=True)
        self.text(x + w / 2, y + 92, list(desc), 13, "#fff")

    def persona(self, x, y, w, h, titulo, tipo, desc=()):
        cx = x + w / 2
        self.add(f'<circle cx="{cx}" cy="{y - 28}" r="30" fill="{AZUL_PERSONA}"/>')
        self.caja(x, y, w, h, AZUL_PERSONA, titulo, tipo, desc, rx=30)

    def limite(self, x, y, w, h, titulo, tipo, color="#444"):
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="none" stroke="{color}" '
                 f'stroke-width="2" stroke-dasharray="10 6"/>')
        self.text(x + 16, y + h - 34, [titulo], 17, color, "bold", "start")
        self.text(x + 16, y + h - 14, [tipo], 12, color, anchor="start", italic=True)

    def flecha(self, puntos, etiqueta=(), pos=None, dashed=False, color=LINEA, ambos=False, ancho=None):
        d = "M" + " L".join(f"{px},{py}" for px, py in puntos)
        da = ' stroke-dasharray="7 5"' if dashed else ""
        ini = ' marker-start="url(#ini)"' if ambos else ""
        self.add(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="2"{da}{ini} marker-end="url(#fin)"/>')
        if etiqueta:
            if pos is None:
                (x1, y1), (x2, y2) = puntos[len(puntos) // 2 - 1], puntos[len(puntos) // 2]
                pos = ((x1 + x2) / 2, (y1 + y2) / 2)
            lines = list(etiqueta)
            ancho = ancho or max(len(l) for l in lines) * 6.9 + 18
            alto = len(lines) * 16 + 10
            x, y = pos
            self.add(f'<rect x="{x - ancho / 2:.1f}" y="{y - alto / 2:.1f}" width="{ancho:.1f}" height="{alto}" '
                     f'rx="5" fill="#ffffff" stroke="#bbbbbb" stroke-width="1"/>')
            self.text(x, y - alto / 2 + 18, lines, 12.5, "#222", lh=16)

    def render(self, titulo, subtitulo):
        cab = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
               f'viewBox="0 0 {self.w} {self.h}">'
               '<defs>'
               '<marker id="fin" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" orient="auto-start-reverse">'
               f'<path d="M0,0 L10,5 L0,10 z" fill="{LINEA}"/></marker>'
               '<marker id="ini" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" orient="auto-start-reverse">'
               f'<path d="M0,0 L10,5 L0,10 z" fill="{LINEA}"/></marker>'
               '</defs>'
               f'<rect width="{self.w}" height="{self.h}" fill="#ffffff"/>')
        enc = []
        enc.append(f'<text x="{self.w / 2}" y="44" font-family="{FONT}" font-size="28" font-weight="bold" '
                   f'fill="#1f2d3d" text-anchor="middle">{escape(titulo)}</text>')
        enc.append(f'<text x="{self.w / 2}" y="72" font-family="{FONT}" font-size="15" fill="#555" '
                   f'text-anchor="middle">{escape(subtitulo)}</text>')
        return cab + "".join(enc) + "".join(self.p) + "</svg>"


def leyenda(s, x, y, items):
    s.add(f'<rect x="{x}" y="{y}" width="290" height="{34 + 30 * len(items)}" rx="8" fill="#fafafa" stroke="#ccc"/>')
    s.text(x + 14, y + 24, ["Leyenda"], 15, "#222", "bold", "start")
    for i, (fill, txt, dashed) in enumerate(items):
        yy = y + 40 + 30 * i
        da = ' stroke-dasharray="5 3"' if dashed else ""
        stroke = "#555" if dashed else fill
        s.add(f'<rect x="{x + 14}" y="{yy}" width="34" height="20" rx="4" fill="{fill}" stroke="{stroke}" stroke-width="1.5"{da}/>')
        s.text(x + 58, yy + 15, [txt], 13, "#222", anchor="start")


def contenedores():
    s = Svg(1900, 1260)
    s.persona(60, 170, 280, 120, "Personal de tienda", "[Persona]", ["Vendedor y supervisor", "en el mostrador"])
    s.limite(400, 330, 980, 640, "Canal Retail (G4)", "[Sistema: punto de venta en mostrador]")
    s.caja(440, 400, 300, 150, AZUL_CONT, "Web App POS", "[Contenedor: React 19 + TypeScript + Vite]",
           ["SPA del mostrador: venta, cobro,", "caja, pickup, historial y cambios"])
    s.caja(800, 400, 260, 150, AZUL_CONT, "API Management", "[Contenedor: Azure APIM Consumption]",
           ["Publica, asegura (clave),", "limita (300/min) y monitorea"])
    s.caja(1110, 400, 250, 150, AZUL_CONT, "ms-retail", "[Contenedor: Spring Boot 3.5]",
           ["API REST /api/v1/retail/*", "outbox y consumidores AMQP"])
    s.cilindro(1110, 690, 250, 140, AZUL_CONT, "BD_Retail", "[PostgreSQL en Supabase]",
               ["RET_* · outbox ·", "eventos recibidos"])
    s.caja(440, 690, 300, 130, "#6c8ebf", "Almacenamiento local", "[IndexedDB del navegador]",
           ["Cola de ventas offline (F10)"])
    # Externos
    s.caja(560, 90, 380, 130, GRIS_EXT, "Seguridad y Usuarios (G7)", "[Sistema externo]",
           ["Login con MFA, JWT RS256, JWKS;", "publica seguridad.usuarios"])
    s.caja(1500, 330, 360, 150, GRIS_EXT, "Ventas y Postventa (G5)", "[Sistema externo · gateway]",
           ["Pedidos, pickup, cambios;", "publica ventas.eventos"])
    s.caja(1500, 110, 360, 130, GRIS_EXT, "Productos e Inventario (G6)", "[Sistema externo · Azure]",
           ["Catálogo, precios, stock,", "promociones e incidencias"])
    s.caja(1500, 590, 360, 130, "#7f6aa8", "Brokers RabbitMQ", "[CloudAMQP · de G5 y de G7]",
           ["ventas.eventos → retail.eventos-pedido.q", "seguridad.usuarios → retail.usuarios"])
    s.caja(1500, 820, 360, 130, "#5b8c5a", "Grafana Cloud", "[Observabilidad]",
           ["Métricas, trazas y logs (OTLP);", "dashboard y alertas"])
    # Relaciones
    s.flecha([(300, 290), (480, 400)], ["Usa el POS", "[HTTPS]"], pos=(360, 350))
    s.flecha([(560, 400), (650, 220)], ["Inicia sesión (MFA)", "[HTTPS / REST]"], pos=(560, 300))
    s.flecha([(740, 475), (800, 475)], [], )
    s.text(770, 590, ["JWT + clave", "de suscripción"], 12, "#222")
    s.flecha([(1060, 475), (1110, 475)], [])
    s.text(1085, 590, ["X-Retail-", "Pasarela"], 12, "#222")
    s.flecha([(1230, 400), (860, 220)], ["Valida JWT con JWKS", "token de servicio", "[HTTPS]"], pos=(1080, 300))
    s.flecha([(1360, 430), (1500, 400)], ["Pedidos, pickup, cambios", "[REST · Idempotency-Key]"], pos=(1430, 445), ancho=190)
    s.flecha([(1360, 410), (1500, 190)], ["Catálogo, stock, precios", "incidencias (outbox)", "[REST]"], pos=(1420, 260), ancho=180)
    s.flecha([(1500, 655), (1360, 520)], ["Eventos [AMQP]", "ack · reintentos · DLQ"], pos=(1440, 560), ancho=170)
    s.flecha([(1235, 550), (1235, 690)], ["JDBC / TLS"], pos=(1300, 620))
    s.flecha([(590, 550), (590, 690)], ["Guarda ventas sin red"], pos=(660, 620), ancho=160)
    s.flecha([(1360, 520), (1500, 885)], ["OTLP (agente OpenTelemetry)"], pos=(1430, 800), dashed=True, ancho=200)
    leyenda(s, 60, 1010, [(AZUL_PERSONA, "Persona", False), (AZUL_CONT, "Contenedor del Canal Retail", False),
                          (GRIS_EXT, "Sistema de otro grupo", False), ("#7f6aa8", "Mensajería asíncrona", False)])
    s.text(420, 1050, ["Síncrono: REST/HTTPS con JWT de G7, timeouts y reintentos.",
                       "Asíncrono saliente: outbox transaccional (incidencias a G6).",
                       "Asíncrono entrante: RabbitMQ, al menos una vez, sin duplicados (id del evento)."],
           14, "#333", anchor="start", lh=22)
    return s.render("Diagrama de Contenedores (C4 · nivel 2) — Canal Retail (G4)",
                    "Hito 6 · Semana 15 · APIM, eventos RabbitMQ de G5 y G7, outbox y observabilidad")


def nodo(s, x, y, w, h, titulo, estereotipo, fill, borde="#1f4e79"):
    d = 14
    s.add(f'<path d="M{x},{y + d} L{x + d},{y} L{x + w + d},{y} L{x + w + d},{y + h - d} L{x + w},{y + h}" '
          f'fill="{fill}" stroke="{borde}" stroke-width="2"/>')
    s.add(f'<path d="M{x + w},{y + d} L{x + w + d},{y}" stroke="{borde}" stroke-width="2"/>')
    s.add(f'<rect x="{x}" y="{y + d}" width="{w}" height="{h - d}" fill="{fill}" stroke="{borde}" stroke-width="2"/>')
    s.text(x + w / 2, y + d + 24, [f"«{estereotipo}»"], 13, "#333", italic=True)
    s.text(x + w / 2, y + d + 46, [titulo], 17, "#111", "bold")


def artefacto(s, x, y, w, h, lineas, fill="#ffffff"):
    s.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{fill}" stroke="#888" stroke-width="1.5"/>')
    s.add(f'<path d="M{x + w - 22},{y + 6} h10 l6,6 v12 h-16 z" fill="#fff" stroke="#888"/>')
    s.text(x + w / 2, y + 24, [lineas[0]], 14, "#111", "bold")
    s.text(x + w / 2, y + 44, list(lineas[1:]), 12.5, "#333", lh=16)


def despliegue():
    s = Svg(1900, 1300)
    nodo(s, 620, 100, 560, 190, "PC del mostrador · Navegador", "dispositivo", "#e3f0fb")
    artefacto(s, 680, 185, 440, 90, ["SPA React + IndexedDB", "CSP, HSTS (cabeceras de Vercel)",
                                      "VITE_API_URL → gateway del APIM"])
    nodo(s, 60, 380, 420, 200, "Vercel", "nube · CDN", "#e8f5e9", "#2e7d32")
    artefacto(s, 100, 470, 340, 90, ["G4-Retail-frontend", "build estático de Vite", "vercel.json: rutas y cabeceras"])
    nodo(s, 620, 360, 560, 170, "Azure API Management", "nube · Consumption", "#e3f2fd", "#0d47a1")
    artefacto(s, 660, 440, 480, 76, ["API retail · productos retail-pos y retail-modulos",
                                      "clave de suscripción · rate-limit 300/min"])
    nodo(s, 620, 600, 560, 330, "Railway", "nube · contenedor Docker", "#fff4e0", "#b26a00")
    artefacto(s, 660, 690, 480, 110, ["ms-retail.jar + agente OpenTelemetry", "Spring Boot 3.5 · Java 21",
                                       "/actuator/health · métricas Micrometer",
                                       "consumidores AMQP (apagados sin URL)"])
    artefacto(s, 660, 815, 480, 96, ["Variables de entorno (secretos)", "SUPABASE_* · G7_CLIENT_SECRET · OTEL_*",
                                      "RETAIL_EVENTOS_*_URL · RETAIL_PASARELA_SECRETO"], fill="#fffdf6")
    nodo(s, 620, 1010, 560, 200, "Supabase", "nube · PostgreSQL gestionado", "#ede7f6", "#4527a0")
    artefacto(s, 660, 1100, 480, 90, ["Base de datos Retail", "RET_* · RET_OUTBOX_EVENTO",
                                       "RET_EVENTO_RECIBIDO · RET_ACCESO_USUARIO"])
    nodo(s, 1320, 120, 520, 640, "Otros módulos", "nube · servicios de otros grupos", "#eceff1", "#455a64")
    artefacto(s, 1360, 210, 440, 100, ["Seguridad (G7) · Render", "/auth/login · /auth/token", "/.well-known/jwks.json"])
    artefacto(s, 1360, 330, 440, 100, ["Ventas y Postventa (G5) · gateway", "pedidos · pickup · cambios",
                                        "historial · búsqueda por documento"])
    artefacto(s, 1360, 450, 440, 100, ["Productos e Inventario (G6)", "gateway en Azure Container Apps",
                                        "catálogo · stock · promociones · incidencias"])
    artefacto(s, 1360, 570, 440, 110, ["CloudAMQP (brokers de G5 y G7)", "ventas.eventos · seguridad.usuarios",
                                        "colas retail.* con DLQ"], fill="#f3eefb")
    nodo(s, 1320, 840, 520, 180, "Grafana Cloud", "nube · observabilidad", "#eef7ee", "#2e7d32")
    artefacto(s, 1360, 925, 440, 76, ["Prometheus · Tempo · Loki", "dashboard Retail POS y 4 alertas"])
    nodo(s, 60, 760, 420, 220, "GitHub", "repositorios + CI/CD", "#f3f3f3", "#333")
    artefacto(s, 100, 850, 340, 100, ["GitHub Actions", "pruebas · CodeQL · Trivy · Gitleaks",
                                       "SonarCloud · ZAP · despliegue"])
    s.flecha([(760, 290), (380, 380)], ["Descarga la SPA", "[HTTPS]"], pos=(560, 330), dashed=True)
    s.flecha([(900, 290), (900, 360)], ["API con JWT y clave", "[HTTPS]"], pos=(1010, 325))
    s.flecha([(900, 530), (900, 600)], ["X-Retail-Pasarela", "[HTTPS]"], pos=(1010, 565))
    s.flecha([(1180, 200), (1360, 250)], ["Login (MFA)"], pos=(1270, 210))
    s.flecha([(1194, 720), (1360, 400)], ["REST con Bearer G7", "[HTTPS]"], pos=(1260, 520))
    s.flecha([(1360, 640), (1194, 760)], ["AMQPS"], pos=(1280, 700))
    s.flecha([(1194, 800), (1360, 940)], ["OTLP"], pos=(1270, 870), dashed=True)
    s.flecha([(900, 930), (900, 1010)], ["JDBC / TLS"], pos=(990, 970))
    s.flecha([(270, 760), (270, 580)], ["Despliegue continuo"], pos=(270, 670), dashed=True)
    s.flecha([(480, 860), (620, 760)], ["Despliegue continuo"], pos=(540, 800), dashed=True)
    return s.render("Diagrama de Despliegue — Canal Retail (G4)",
                    "Hito 6 · Vercel · Azure APIM · Railway · Supabase · CloudAMQP · Grafana Cloud")


def secuencia_asincrona():
    s = Svg(1700, 1160)
    actores = [("Ventas (G5)", 140), ("RabbitMQ", 420), ("ms-retail", 720), ("BD_Retail", 1000),
               ("Seguridad (G7)", 1280), ("POS", 1540)]
    for nombre, x in actores:
        s.add(f'<rect x="{x - 105}" y="100" width="210" height="50" rx="8" fill="{AZUL_CONT}"/>')
        s.text(x, 131, [nombre], 16, "#fff", "bold")
        s.add(f'<line x1="{x}" y1="150" x2="{x}" y2="1080" stroke="#999" stroke-dasharray="6 5"/>')
    y = [190]

    def paso(x1, x2, texto, dashed=False):
        s.flecha([(x1, y[0]), (x2, y[0])], [texto], pos=((x1 + x2) / 2, y[0] - 16), dashed=dashed,
                 ancho=len(texto) * 6.9 + 18)
        y[0] += 62

    def nota(texto):
        s.add(f'<rect x="300" y="{y[0] - 22}" width="1100" height="34" rx="6" fill="#fff8e1" stroke="#e0c46c"/>')
        s.text(850, y[0], [texto], 13.5, "#5d4a00")
        y[0] += 52

    nota("1 · Pedido anulado en Ventas (G5) — publicación asíncrona, sin llamada directa a Retail")
    paso(140, 420, "publica pedido.anulado (idEvento, pedidoId, datos.canal=RETAIL)")
    paso(420, 720, "entrega en retail.eventos-pedido.q (al menos una vez)")
    paso(720, 1000, "¿existe VENTAS:idEvento? → no: guarda PROCESADO (misma transacción)")
    paso(720, 420, "ACK después de confirmar la transacción", dashed=True)
    paso(420, 720, "reentrega del mismo evento")
    paso(720, 1000, "ya existe → se descarta como duplicado")
    paso(1540, 720, "GET /control/pedidos-anulados (torre de control F11)")
    paso(720, 1540, "200 [{pedidoId, motivo, anuladoEn}]", dashed=True)
    nota("2 · Vendedor bloqueado en Seguridad (G7) — corta el acceso aunque su JWT siga vigente")
    paso(1280, 420, "publica usuario.bloqueado (eventoId, usuarioId, fecha, datos.hasta)")
    paso(420, 720, "entrega en retail.usuarios")
    paso(720, 1000, "RET_ACCESO_USUARIO: bloqueado hasta 'hasta' (descarta eventos más viejos)")
    paso(1540, 720, "cualquier petición con el JWT del vendedor")
    paso(720, 1540, "403 USUARIO_BLOQUEADO (problem+json)", dashed=True)
    nota("Mensaje ilegible: 3 intentos con espera creciente y luego a la DLQ; la cola sigue procesando")
    return s.render("Secuencia asíncrona — eventos de G5 y G7 por RabbitMQ",
                    "Hito 6 · specs/generales/eventos-asincronos.md · contrato v0.6.0 §2.10")


if __name__ == "__main__":
    salida = sys.argv[1]
    open(f"{salida}/Modelo-Contenedor.svg", "w", encoding="utf-8").write(contenedores())
    open(f"{salida}/Modelo-Despliegue.svg", "w", encoding="utf-8").write(despliegue())
    open(f"{salida}/Secuencia-Eventos-Asincronos.svg", "w", encoding="utf-8").write(secuencia_asincrona())
    print("ok")
