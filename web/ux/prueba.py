"""Pruebas de la pagina despues del plan de UI/UX (PLAN_UX.md, seccion 6).

    python3.13 prueba.py [URL] [carpeta_fotos]

Cada prueba imprime OK o FALLA con lo que vio. Sale con codigo 1 si alguna
falla. Necesita la pagina servida por HTTP (python3.13 -m http.server).
"""
import io, sys, json
from playwright.sync_api import sync_playwright
from PIL import Image

URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8920/atari.html"
OUT = (sys.argv[2] if len(sys.argv) > 2 else ".").rstrip("/") + "/"
CH = dict(executable_path="/opt/pw-browsers/chromium",
          args=["--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--autoplay-policy=no-user-gesture-required"])
fallas = []


def prueba(nombre, ok, detalle=""):
    print(("OK    " if ok else "FALLA ") + nombre + ("  [" + str(detalle) + "]" if detalle != "" else ""))
    if not ok:
        fallas.append(nombre)


def colores(pg):
    png = pg.locator("#scr").screenshot()
    im = Image.open(io.BytesIO(png)).convert("RGB").resize((168, 120))
    return len(set(im.getdata()))


def abre(ctx):
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL, wait_until="load")
    pg.wait_for_function("document.body.dataset.paso", timeout=60000)
    pg.wait_for_timeout(1500)
    return pg, errs


def basic_teclea(pg, texto):
    for linea in texto.split("\n"):
        pg.keyboard.type(linea, delay=35)
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(250)


with sync_playwright() as p:
    nav = p.chromium.launch(**CH)

    # ------------------------------------------------------------ computador
    ctx = nav.new_context(viewport={"width": 1280, "height": 800})
    pg, errs = abre(ctx)
    prueba("PC: arranca en el paso 1", pg.evaluate("document.body.dataset.paso") == "1")
    prueba("PC: los pasos no estan trabados",
           pg.evaluate("document.querySelectorAll('.pasos .paso.trabado').length") == 0)

    # disco: River Raid
    pg.click('.paso[data-ir="3"]'); pg.wait_for_timeout(300)
    pg.click('.sigue[data-soporte="disk"]'); pg.wait_for_timeout(300)
    pg.fill("#qDisk", "river raid"); pg.wait_for_timeout(400)
    pg.click("#gridDisk li:not([hidden]) button"); pg.wait_for_timeout(9000)
    n = colores(pg)
    prueba("PC: River Raid dibuja (>15 colores)", n > 15, n)
    prueba("PC: rotulo del disco sin D1 repetido",
           pg.inner_text(".d1050-rot").split() [:3] == ["D1", "River", "Raid"], pg.inner_text(".d1050-rot"))
    prueba("PC: jugando, la consola de la maquina sigue a la vista",
           pg.is_visible("#bStart") and not pg.is_visible("#consolaTv"))

    # interruptores del televisor
    pg.click("#bSound")
    prueba("PC: Sonido apagado dice aria-pressed=false",
           pg.get_attribute("#bSound", "aria-pressed") == "false" and pg.inner_text("#bSound").strip() == "Sonido")
    pg.click("#bSound")
    pg.click("#bPad")
    prueba("PC: Mando esconde el mando", not pg.is_visible("#gamepad")
           and pg.get_attribute("#bPad", "aria-pressed") == "false")
    pg.click("#bPad")
    prueba("PC: Mando lo vuelve a mostrar", pg.is_visible("#gamepad"))

    # cinta: el Zorro
    pg.click("#bVolver"); pg.wait_for_timeout(300)
    pg.click('.paso[data-ir="3"]'); pg.wait_for_timeout(300)
    pg.click('.sigue[data-soporte="cas"]'); pg.wait_for_timeout(300)
    pg.fill("#qCas", "zorro"); pg.wait_for_timeout(400)
    pg.click("#gridCas li:not([hidden]) button"); pg.wait_for_timeout(12000)
    pct = pg.inner_text("#cintapct")
    prueba("PC: la cinta del Zorro empieza a cargar", pg.is_visible("#cinta") and pct != "0%", pct)

    # 600XL
    pg.click("#bVolver"); pg.wait_for_timeout(300)
    pg.click('.paso[data-ir="1"]'); pg.wait_for_timeout(300)
    pg.click("#maquinas > :nth-child(4)"); pg.wait_for_timeout(2500)
    mach = pg.inner_text("#mach")
    prueba("PC: 600XL dice Atari 600XL / 16K", "600XL" in mach and "16K" in mach, mach)

    # BASIC en el 600XL
    pg.click(".paso-basic"); pg.wait_for_timeout(3000)
    mach = pg.inner_text("#mach")
    prueba("PC: BASIC en el 600XL dice / 16K / BASIC", mach.endswith("/ 16K / BASIC"), mach)
    prueba("PC: en BASIC el teclado del Atari esta plegado", not pg.is_visible(".xl"))
    prueba("PC: en BASIC la consola esta bajo la pantalla", pg.is_visible("#consolaTv") and pg.is_visible("#cStart"))
    caja = pg.evaluate("(() => { const a = document.querySelector('.tv').getBoundingClientRect(), b = document.querySelector('#etBasic').getBoundingClientRect(); return [a.right, b.left, b.top, innerHeight]; })()")
    prueba("PC 1280: BASIC en dos columnas", caja[1] >= caja[0] and caja[2] < caja[3], caja)
    pg.click("#bTeclado"); pg.wait_for_timeout(300)
    prueba("PC: el boton Teclado despliega el teclado", pg.is_visible(".xl"))
    pg.click("#bTeclado")

    # volver al 65XE para el resto del BASIC
    pg.click('.paso[data-ir="1"]'); pg.wait_for_timeout(300)
    pg.click("#maquinas > :nth-child(1)"); pg.wait_for_timeout(1500)
    pg.click(".paso-basic"); pg.wait_for_timeout(3500)
    pg.click("#scr")
    basic_teclea(pg, '10 FOR I=1 TO 3:PRINT "HOLA LOLA ";I:NEXT I\nRUN')
    pg.wait_for_timeout(1500)
    basic_teclea(pg, 'SAVE "D:HOLA.BAS"')
    pg.wait_for_timeout(3500)
    lista = pg.inner_text("#basLista")
    prueba("PC: SAVE deja HOLA.BAS en Tu disquete", "HOLA.BAS" in lista, lista.replace("\n", " ")[:60])

    # pestanas, filtro y filas compactas
    pg.click('#basTabs [data-tab="rev"]'); pg.wait_for_timeout(300)
    prueba("PC: pestana Revistas muestra solo revistas",
           pg.is_visible(".bas-revistas") and not pg.is_visible(".bas-manuales")
           and not pg.is_visible("#basLista"))
    tipos = pg.eval_on_selector_all("#basTipos button", "b => b.map(x => x.textContent)")
    prueba("PC: filtro por tipo con cuentas", len(tipos) >= 4, tipos)
    pg.click('#basTipos button[data-tipo="son"]'); pg.wait_for_timeout(200)
    vis = pg.evaluate("[...document.querySelectorAll('#basRev .bas-rev > li')].filter(l => !l.hidden).map(l => l.dataset.tipo)")
    prueba("PC: el filtro Sonido deja solo sonido", len(vis) > 0 and set(vis) == {"son"}, len(vis))
    pg.click('#basTipos button[data-tipo=""]')
    alto = pg.evaluate("document.querySelector('#basRev .bas-rev > li').getBoundingClientRect().height")
    prueba("PC: fila de revista compacta (<=80px)", alto <= 80, round(alto))
    li = "#basRev .bas-pais:last-child ul.bas-rev > li:last-child"
    pg.click(li + " .txt b"); pg.wait_for_timeout(200)
    prueba("PC: un toque abre la fila", pg.is_visible(li + " .acc button"))
    pg.click(li + " .acc button"); pg.wait_for_timeout(500)
    prueba("PC: aparece el aviso de escrito", pg.is_visible("#avisoTv.ver"))
    pg.wait_for_timeout(9000)
    tv = pg.evaluate("(() => { const r = document.querySelector('.tv').getBoundingClientRect(); return [r.top, r.bottom, innerHeight]; })()")
    prueba("PC: la pantalla queda a la vista al escribir", tv[0] > -10 and tv[1] <= tv[2] + 10, tv)
    pg.click("#scr")
    basic_teclea(pg, "RUN")
    pg.wait_for_timeout(5000)
    n = colores(pg)
    prueba("PC: el programa de revista corre (pantalla cambia)", n >= 2, n)

    # el visor
    pg.click('#basTabs [data-tab="man"]'); pg.wait_for_timeout(300)
    pg.click("#basMan .ligas button"); pg.wait_for_timeout(2500)
    prueba("PC: el visor de manuales se abre", pg.evaluate("document.getElementById('lector').open"))
    pg.click("#lectorCerrar"); pg.wait_for_timeout(300)

    # recordar: pestana, maquina, drive, programas
    pg.reload(wait_until="load")
    pg.wait_for_function("document.body.dataset.paso", timeout=60000); pg.wait_for_timeout(2500)
    prueba("PC: quien ya eligio drive vuelve a la estanteria",
           pg.evaluate("document.body.dataset.paso") == "4", pg.evaluate("document.body.dataset.paso"))
    pg.click(".paso-basic"); pg.wait_for_timeout(3000)
    prueba("PC: el programa guardado sigue tras recargar", "HOLA.BAS" in pg.inner_text("#basLista"))
    prueba("PC: se recuerda la ultima pestana del BASIC",
           pg.evaluate("document.getElementById('etBasic').dataset.tab") == "man")
    prueba("PC: sin errores de JS", not errs, errs[:3])
    ctx.close()

    # -------------------------------------------------------------- telefono
    ctx = nav.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True,
                          device_scale_factor=2)
    pg, errs = abre(ctx)
    pg.tap('.paso[data-ir="2"]'); pg.wait_for_timeout(400)
    ayuda = pg.evaluate("getComputedStyle(document.querySelector('.paso[data-ir=\"2\"]'), '::after').visibility")
    prueba("Tel: el texto de ayuda no queda pegado tras tocar", ayuda == "hidden", ayuda)
    pg.tap("#mandos > :nth-child(2)"); pg.wait_for_timeout(200)
    pg.tap('.sigue[data-ir="3"]'); pg.wait_for_timeout(400)
    lado = pg.evaluate("(() => { const a = document.querySelector('#sopCinta').getBoundingClientRect(), b = document.querySelector('#sopDisco').getBoundingClientRect(); return Math.abs(a.top - b.top) < 5; })()")
    prueba("Tel: cinta y disco lado a lado", lado)
    pg.tap('.sigue[data-soporte="disk"]'); pg.wait_for_timeout(400)
    prueba("Tel: la estanteria sale en lista", pg.evaluate("document.getElementById('secDisk').classList.contains('en-lista')"))
    pg.fill("#qDisk", "river raid"); pg.wait_for_timeout(400)
    pg.tap("#gridDisk li:not([hidden]) button"); pg.wait_for_timeout(9000)
    pg.evaluate("scrollTo(0,0)"); pg.wait_for_timeout(300)
    pg.screenshot(path=OUT + "prueba_tel_jugando.png")
    m = pg.evaluate("""(() => { const q = s => document.querySelector(s).getBoundingClientRect();
        const f = q('#fire'), st = q('#cStart'), tv = q('.tv');
        return { fuegoDer: f.right + 10, ancho: innerWidth, start: [Math.round(st.width), Math.round(st.height), Math.round(st.top - tv.bottom)],
                 alto: document.documentElement.scrollHeight, foto: document.querySelector('.d1050').offsetHeight }; })()""")
    prueba("Tel: el aro de FUEGO cabe en la pantalla", m["fuegoDer"] <= m["ancho"], m["fuegoDer"])
    prueba("Tel: START de 44px y pegado al televisor", m["start"][1] >= 44 and m["start"][2] < 80, m["start"])
    prueba("Tel: jugando cabe en una pantalla, sin scroll", m["alto"] <= 844, m["alto"])
    prueba("Tel: jugando no se ve la foto del drive", m["foto"] == 0, m["foto"])
    barra = pg.evaluate("(() => { const b = [...document.querySelectorAll('.tv-barra button')].filter(x => x.offsetWidth).map(x => Math.round(x.getBoundingClientRect().top)); return new Set(b).size; })()")
    prueba("Tel: los interruptores del televisor en una fila", barra == 1, barra)
    pg.tap("#bTeclado"); pg.wait_for_timeout(500)
    prueba("Tel: Teclado despliega el teclado del Atari", pg.is_visible(".xl"))
    pg.tap("#bTeclado"); pg.wait_for_timeout(300)

    # BASIC en el telefono
    pg.tap("#bVolver"); pg.wait_for_timeout(300)
    pg.tap(".paso-basic"); pg.wait_for_timeout(3500)
    pg.screenshot(path=OUT + "prueba_tel_basic.png")
    pg.tap("#basLinea")
    pg.fill("#basLinea", '10 PRINT "TEL"'); pg.tap("#basReturn"); pg.wait_for_timeout(1500)
    pg.fill("#basLinea", 'SAVE "D:TEL.BAS"'); pg.tap("#basReturn"); pg.wait_for_timeout(4000)
    prueba("Tel: la linea escribe y SAVE guarda", "TEL.BAS" in pg.inner_text("#basLista"))
    pg.tap('#basTabs [data-tab="rev"]'); pg.wait_for_timeout(300)
    pg.evaluate("scrollTo(0, 3000)"); pg.wait_for_timeout(500)
    fijo = pg.evaluate("(() => { const t = document.querySelector('.tv').getBoundingClientRect(), l = document.querySelector('.bas-linea').getBoundingClientRect(); return [Math.round(t.top), Math.round(t.bottom), Math.round(l.top), Math.round(l.bottom)]; })()")
    prueba("Tel: con scroll, pantalla y linea siguen arriba", fijo[0] <= 2 and abs(fijo[2] - fijo[1]) <= 8 and fijo[3] < 480, fijo)
    alto = pg.evaluate("document.documentElement.scrollHeight") / 844
    prueba("Tel: BASIC Revistas <= 6 pantallas", alto <= 6, round(alto, 1))
    pg.tap('#basTabs [data-tab="prog"]'); pg.wait_for_timeout(300)
    alto = pg.evaluate("document.documentElement.scrollHeight") / 844
    prueba("Tel: BASIC Programar <= 6 pantallas", alto <= 6, round(alto, 1))
    pg.tap('.ctv-basic [data-k="brk"]'); pg.wait_for_timeout(300)
    prueba("Tel: las teclas especiales no se salen",
           pg.evaluate("[...document.querySelectorAll('.ctv-basic button')].every(b => b.scrollWidth <= b.clientWidth + 1)"))
    chicos = pg.evaluate("""[...document.querySelectorAll('button, input, select, summary')].filter(e => {
        const r = e.getBoundingClientRect(), s = getComputedStyle(e);
        return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && !e.closest('dialog:not([open]),.teclas,.pad')
          && (r.height < 40); }).map(e => (e.id || e.className || e.tagName) + ' ' + Math.round(e.getBoundingClientRect().height))""")
    prueba("Tel: BASIC sin blancos de toque de menos de 40px", not chicos, chicos[:6])

    # recordar en el telefono
    pg.reload(wait_until="load")
    pg.wait_for_function("document.body.dataset.paso", timeout=60000); pg.wait_for_timeout(2500)
    prueba("Tel: vuelve a la estanteria y recuerda el joystick",
           pg.evaluate("document.body.dataset.paso") == "4"
           and pg.evaluate("document.body.classList.contains('mando-qs')"))
    m = pg.evaluate("document.documentElement.scrollHeight") / 844
    prueba("Tel: estanteria de discos <= 8,5 pantallas", m <= 8.5, round(m, 1))
    # pantalla completa: nada pegado encima del juego y el televisor entero
    pg.tap('.paso[data-ir="1"]'); pg.wait_for_timeout(300)
    ancho = pg.evaluate("document.querySelector('.tv').getBoundingClientRect().width")
    pg.tap('.paso[data-ir="4"]'); pg.wait_for_timeout(300)
    prueba("Tel: el televisor no se achica en la estanteria",
           abs(pg.evaluate("document.querySelector('.tv').getBoundingClientRect().width") - ancho) < 2)
    pg.fill("#qDisk", "river raid"); pg.wait_for_timeout(300)
    pg.tap("#gridDisk li:not([hidden]) button"); pg.wait_for_timeout(5000)
    pg.evaluate("scrollTo(0,0)"); pg.tap("#bFull"); pg.wait_for_timeout(1200)
    tapa = pg.evaluate("getComputedStyle(document.querySelector('.xl-tapa'), '::after').display")
    pg.screenshot(path=OUT + "prueba_tel_completa.png")
    prueba("Tel: pantalla completa sin rectangulo pegado", tapa == "none", tapa)
    pg.tap("#bSalirInm"); pg.wait_for_timeout(600)
    prueba("Tel: Salir vuelve de pantalla completa",
           not pg.evaluate("document.body.classList.contains('inmersivo')"))
    # girar jugando: entra solo a pantalla completa y sale al volver
    pg.set_viewport_size({"width": 844, "height": 390}); pg.wait_for_timeout(800)
    girado = pg.evaluate("document.body.classList.contains('inmersivo')")
    tapado = pg.evaluate("""(() => { const c = document.querySelector('#scr').getBoundingClientRect(); let n = 0;
        for (let i = 1; i < 8; i++) for (let j = 1; j < 6; j++) { const e = document.elementFromPoint(c.left + c.width*i/8, c.top + c.height*j/6);
          if (e && !e.closest('.screen-bezel,#gamepad,.btns')) n++; } return n; })()""")
    pg.set_viewport_size({"width": 390, "height": 844}); pg.wait_for_timeout(800)
    prueba("Tel: girar jugando pone pantalla completa y nada la tapa", girado and tapado == 0, [girado, tapado])
    prueba("Tel: volver a vertical sale de pantalla completa",
           not pg.evaluate("document.body.classList.contains('inmersivo')"))
    prueba("Tel: sin errores de JS", not errs, errs[:3])
    ctx.close()

    # elegir en un telefono chico: fichas y boton de seguir a la vista
    ctx = nav.new_context(viewport={"width": 360, "height": 640}, has_touch=True, is_mobile=True)
    pg, errs = abre(ctx)
    VE = """(sel) => { const v = e => { const r = e.getBoundingClientRect(); return r.top >= -1 && r.bottom <= innerHeight + 1 && r.height > 0; };
        const s = [...document.querySelectorAll('.etapa .sigue')].filter(e => e.offsetParent);
        return [...document.querySelectorAll(sel)].every(v) && s.length > 0 && s.every(v); }"""
    pg.wait_for_timeout(800)
    prueba("Tel 360x640: paso 1 con las 4 maquinas y el boton a la vista", pg.evaluate(VE, "#maquinas > *"))
    pg.tap('.sigue[data-ir="2"]'); pg.wait_for_timeout(900)
    prueba("Tel 360x640: paso 2 con los 3 mandos y el boton a la vista", pg.evaluate(VE, "#mandos > *"))
    pg.tap('.sigue[data-ir="3"]'); pg.wait_for_timeout(900)
    prueba("Tel 360x640: paso 3 con cinta, disco y botones a la vista", pg.evaluate(VE, "#etSoporte .soporte"))
    prueba("Tel 360x640: sin errores de JS", not errs, errs[:3])
    ctx.close()

    # Turbo Tenis: cinta protegida que solo carga a 60 Hz y espera START
    ctx = nav.new_context(viewport={"width": 1280, "height": 800})
    pg, errs = abre(ctx)
    pg.click('.paso[data-ir="3"]'); pg.wait_for_timeout(300)
    pg.click('.sigue[data-soporte="cas"]'); pg.wait_for_timeout(300)
    pg.fill("#qCas", "tenis"); pg.wait_for_timeout(400)
    pg.click("#gridCas li:not([hidden]) button"); pg.wait_for_timeout(14000)
    pg.click("#bAcel"); pg.wait_for_timeout(9000)
    prueba("Turbo Tenis: la cinta llega a 213/213", pg.inner_text("#cintablq") == "213/213",
           pg.inner_text("#cintablq"))
    pg.wait_for_timeout(9000)
    aviso = pg.evaluate("document.getElementById('avisoTv').classList.contains('ver')")
    prueba("Turbo Tenis: avisa que hay que apretar START", aviso, pg.inner_text("#avisoTv"))
    antes = Image.open(io.BytesIO(pg.locator("#scr").screenshot())).convert("RGB").resize((96, 64))
    pg.locator("#scr").click()
    pg.keyboard.down("Enter"); pg.wait_for_timeout(600); pg.keyboard.up("Enter")
    pg.wait_for_timeout(4000)
    despues = Image.open(io.BytesIO(pg.locator("#scr").screenshot())).convert("RGB").resize((96, 64))
    cambio = sum(1 for a, b in zip(antes.getdata(), despues.getdata()) if a != b)
    prueba("Turbo Tenis: con START arranca el juego (la pantalla cambia entera)", cambio > 2000, cambio)
    prueba("Turbo Tenis: colores del juego", colores(pg) > 10, colores(pg))
    prueba("Turbo Tenis: sin errores de JS", not errs, errs[:3])
    # y una cinta normal sigue en PAL, sin aviso
    pg.click("#bVolver"); pg.wait_for_timeout(300)
    pg.click('.paso[data-ir="3"]'); pg.wait_for_timeout(300)
    pg.click('.sigue[data-soporte="cas"]'); pg.wait_for_timeout(300)
    pg.fill("#qCas", "zorro"); pg.wait_for_timeout(400)
    pg.click("#gridCas li:not([hidden]) button"); pg.wait_for_timeout(12000)
    pct = pg.inner_text("#cintapct")
    prueba("Turbo Tenis: otra cinta carga y no hereda el aviso", pct != "0%"
           and not pg.evaluate("document.getElementById('avisoTv').classList.contains('ver')"), pct)
    ctx.close()

    # ------------------------------------------------- banco de reparacion
    # Las fotos viven en el almacen del artifact (/_blob/...): aqui se
    # contestan con un cuadro gris y se anota que id se pidio, para ver que
    # todos son de los que se copiaron al emulador.
    nuevos = set(l.split()[1] for l in open(__file__.rsplit("/", 1)[0] + "/../banco/mapa_fotos.txt") if l.strip())
    for nombre, vp in (("PC", {"width": 1280, "height": 800}), ("Movil", {"width": 390, "height": 844})):
        ctx = nav.new_context(viewport=vp, has_touch=nombre == "Movil")
        pedidas = []

        def anota(pedidas):
            def foto(route):
                pedidas.append(route.request.url.rsplit("/", 1)[1])
                route.fulfill(status=200, content_type="image/svg+xml",
                              body='<svg xmlns="http://www.w3.org/2000/svg" width="4" height="3"/>')
            return foto
        ctx.route("**/_blob/**", anota(pedidas))
        pg, errs = abre(ctx)
        prueba(nombre + " banco: el boton Reparar esta a la vista", pg.is_visible("#pasoTaller"))
        pg.click("#pasoTaller")
        prueba(nombre + " banco: se abre a pantalla completa",
               pg.evaluate("(function(d){var r=d.getBoundingClientRect();return d.open&&r.width>=innerWidth-1&&r.height>=innerHeight-1})(document.getElementById('taller'))"))
        fr = pg.frame_locator("#tallerMarco")
        pg.wait_for_function("!!document.getElementById('tallerMarco').contentWindow.bancoListo", timeout=20000)
        b = [x for x in pg.frames if x != pg.main_frame][0]
        prueba(nombre + " banco: se abre en la maquina puesta",
               b.evaluate("devKey()") == pg.evaluate("document.body.dataset.maq"), b.evaluate("devKey()"))
        # los quince equipos, sin nada cortado por la derecha
        anchos = b.evaluate("""() => [...document.querySelectorAll('#devs button')].map(x => x.dataset.k).filter(k => {
            irEquipo(k, true); return document.documentElement.scrollWidth > innerWidth || !document.querySelector('#irsec button'); })""")
        prueba(nombre + " banco: ningun equipo se sale de la pantalla", not anchos, anchos)
        # la falla se busca, se toca y su fila queda a la vista y marcada
        b.evaluate("irEquipo('800xl', true)")
        fr.locator("#buscaf").fill("teclado"); pg.wait_for_timeout(200)
        cuantas = fr.locator("#fallas button:visible").count()
        fr.locator("#fallas button:visible").first.click(); pg.wait_for_timeout(1500)
        fila = b.evaluate("(function(r){return [r.top, innerHeight]})(document.querySelector('tr.elegida').getBoundingClientRect())")
        prueba(nombre + " banco: buscar una falla lleva a su fila", 0 < cuantas < 42 and 40 <= fila[0] < fila[1], (cuantas, fila))
        b.evaluate("irEquipo('800xl', true)")
        # fotos: siguiente con la flecha; Escape cierra la foto y no el banco
        fr.locator(".gal.des button").first.click()
        fr.locator("#lbx .sig").click()
        cap = fr.locator("#lbx .cap").inner_text()
        pg.keyboard.press("Escape")
        prueba(nombre + " banco: pasar fotos, y Escape cierra solo la foto", cap.startswith("2 /")
               and pg.evaluate("document.getElementById('taller').open")
               and not fr.locator("#lbx").is_visible(), cap[:30])
        # de la causa a la foto de la placa, con la pieza senalada; acercar y ver todas
        b.evaluate("irEquipo('800xl', true)")
        fr.locator("tr", has_text="Letras o jugadores invertidos").locator(".enplaca").click()
        sola = fr.locator("#lbx .marca").all_inner_texts()
        fr.locator("#lbx .marca").first.click()
        dice = fr.locator("#lbx .cap").inner_text()
        fr.locator("#lbx .piezas").click()
        todas = fr.locator("#lbx .marca").count()
        antes = b.evaluate("document.querySelector('#lbx .hoja').offsetWidth")
        fr.locator("#lbx .acerca").click()
        veces = b.evaluate("document.querySelector('#lbx .hoja').offsetWidth") / antes
        pg.keyboard.press("Escape")
        prueba(nombre + " banco: 'Ver en la placa' senala el chip de la falla",
               sola == ["U7 ANTIC"] and "ANTIC" in dice and todas > 20, (sola, dice[:40], todas))
        prueba(nombre + " banco: la foto se acerca", 2.5 < veces < 3.1, round(veces, 2))
        # las demas placas: cada marca tiene su ficha, cae dentro de la foto y
        # apunta a una foto que se muestra; el boton lleva a la foto correcta
        malas = b.evaluate("""() => Object.entries(MARCAS).flatMap(([a, ms]) => ms.filter(s => !pieza(s.id)
            || !(s.x >= 0 && s.y >= 0 && s.w > 0 && s.h > 0 && s.x + s.w <= 100.01 && s.y + s.h <= 100.01)
            || !Object.values(DES).flat().some(g => g.a === a)).map(s => a.slice(0, 4) + ' ' + s.label))""")
        prueba(nombre + " banco: las piezas marcadas tienen ficha y caen en su foto", malas == [], malas[:4])
        b.evaluate("irEquipo('a400', true)")
        fr.locator("tr", has_text="Fallan todas las teclas").locator(".enplaca").click()
        sola = fr.locator("#lbx .marca").all_inner_texts()
        fr.locator("#lbx .marca", has_text="A101").click()
        dice = fr.locator("#lbx .cap").inner_text()
        pg.keyboard.press("Escape")
        prueba(nombre + " banco: en la 400 senala las tres piezas y dice donde las nombra el manual",
               len(sola) == 3 and "A101 POKEY" in sola and "pantalla azul fija" in dice, (sola, dice[-60:]))
        faltan = b.evaluate("""() => ['a400', 'a2600', 'a5200', 'a7800', 'xf551'].filter(k => {
            irEquipo(k, true); return !document.querySelector('ol.steps li') || /undefined/.test(document.querySelector('main').innerText)
                || [...document.querySelectorAll('#fallas button')].some(x => /^\\d/.test(x.textContent)); })""")
        prueba(nombre + " banco: consolas, 400 y XF551 traen los pasos del desarme", faltan == [], faltan)
        guias = b.evaluate("""() => [...document.querySelectorAll('#devs button')].map(x => x.dataset.k).map(k => {
            irEquipo(k, true); return [k, document.querySelectorAll('#guias details').length,
                [...document.querySelectorAll('#guias details>div')].some(d => !d.textContent.trim())]; })""")
        prueba(nombre + " banco: cada equipo trae sus guias y ninguna vacia",
               all(g[1] > 0 and not g[2] for g in guias), [g for g in guias if not g[1] or g[2]])
        prueba(nombre + " banco: pide fotos y todas son del emulador", pedidas and not set(pedidas) - nuevos,
               "%d pedidas, %d ajenas" % (len(set(pedidas)), len(set(pedidas) - nuevos)))
        prueba(nombre + " banco: la pagina del emulador no se desborda",
               pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        pg.screenshot(path=OUT + "banco_" + nombre.lower() + ".png")
        pg.click("#tallerCerrar"); pg.wait_for_timeout(300)
        prueba(nombre + " banco: Volver lo cierra y deja el paso donde estaba",
               not pg.evaluate("document.getElementById('taller').open")
               and pg.evaluate("document.body.dataset.paso") == "1")
        prueba(nombre + " banco: sin errores de JS", not errs, errs[:3])
        ctx.close()

    # en BASIC: con un programa corriendo, la maquina se queda quieta con el
    # banco abierto y sigue corriendo al cerrarlo
    ctx = nav.new_context(viewport={"width": 1280, "height": 800})
    pg, errs = abre(ctx)
    pg.click('.paso[data-ir="basic"]'); pg.wait_for_timeout(4000)
    pg.locator("#scr").click()
    basic_teclea(pg, "10 PRINT RND(0)\n20 GOTO 10\nRUN")
    pg.wait_for_timeout(800)
    mueve = """() => new Promise(r => {
        var c = document.getElementById('scr'), a = c.toDataURL();
        setTimeout(() => r(a !== c.toDataURL()), 1500);
    })"""
    prueba("BASIC banco: el programa corre (la pantalla se mueve)", pg.evaluate(mueve))
    pg.click("#pasoTaller"); pg.wait_for_timeout(300)
    prueba("BASIC banco: con el banco abierto la maquina se queda quieta", not pg.evaluate(mueve))
    pg.click("#tallerCerrar"); pg.wait_for_timeout(300)
    prueba("BASIC banco: al cerrarlo sigue corriendo", pg.evaluate(mueve))
    prueba("BASIC banco: sin errores de JS", not errs, errs[:3])
    # ida y vuelta: del drive a su ficha, y de una ficha a esa maquina
    pg.click('.paso[data-ir="3"]'); pg.click('.repara[data-equipo="d1050"]')
    b = [x for x in pg.frames if x != pg.main_frame][0]
    prueba("Banco: desde la disquetera se abre la 1050", b.evaluate("devKey()") == "d1050")
    # herramientas: cada una con foto que se amplia y con su credito
    h = b.evaluate("""() => { var f = [...document.querySelectorAll('.tcard')];
        return [f.length === TOOLS.length && f.length > 20, f.every(x => x.querySelector('.tph img') && x.querySelector('.tcr a[href^="https://"]'))]; }""")
    b.evaluate("document.querySelector('[data-lb=\"tools:1\"]').click()")
    prueba("Banco: herramientas con foto, credito y ampliacion",
           h == [True, True] and b.locator("#lbx .cap").inner_text().find(b.evaluate("TOOLS[1].n")) >= 0, h)
    b.evaluate("cierraLbx()")
    # precios: toda herramienta basica tiene el suyo, en la tarjeta y en la tabla
    h = b.evaluate("""() => { var bas = TOOLS.filter(t => t.b).map(t => t.k).sort().join(), n = Object.values(PRECIOS).flat().length;
        return [Object.keys(PRECIOS).sort().join() === bas, document.querySelectorAll('.tpre').length === Object.keys(PRECIOS).length,
                document.querySelectorAll('#tbasicas a[href^="https://"]').length === n, document.getElementById('totbas').textContent.indexOf(pesos(totalBasicas())) > 0]; }""")
    prueba("Banco: las herramientas basicas tienen precio y tienda", h == [True] * 4, h)
    b.evaluate("irEquipo('130xe', true)"); b.click(".alemu"); pg.wait_for_timeout(1200)
    prueba("Banco: 'Ver en el emulador' pone esa maquina",
           pg.evaluate("[document.body.dataset.maq, document.body.dataset.paso, document.getElementById('taller').open]") == ["130xe", "1", False])
    pg.click("#pasoTaller")
    prueba("Banco: Atras del telefono cierra el banco y no la aplicacion",
           pg.evaluate("[salirPantallaCompleta(), salirPantallaCompleta()]") == [True, False])
    ctx.close()
    nav.close()

print("\n%d fallas" % len(fallas) + (": " + ", ".join(fallas) if fallas else ""))
sys.exit(1 if fallas else 0)
