#!/usr/bin/env python3
"""Mete el banco de reparacion dentro de la pagina del emulador.

Uso: python3 aplica_banco.py pagina.html ../banco salida.html

Todo lo que agrega va entre marcas banco:ini / banco:fin, y lo primero que
hace es sacar lo que hubiera de una pasada anterior: se puede aplicar encima
de la pagina publicada las veces que haga falta. Si la pagina viene leida del
artifact, le quita tambien el envoltorio que le pone el servidor.

En ../banco: banco.html es el banco original, tal como esta publicado, integrado.html lo que
se le suma por vivir aqui dentro, mapa_fotos.txt la traduccion de las fotos.

El banco es una pagina entera, con su propia hoja de estilos y su propio
programa; pegado tal cual en la del emulador chocarian los dos (body, header,
main, const C...). Por eso viaja como texto y se abre en un <iframe srcdoc>
dentro de un <dialog> a pantalla completa: cada uno sigue en su mundo.

Las fotos del banco son assets de OTRO artifact. Ya se copiaron al almacen
del emulador; mapa_fotos.txt dice, para cada id del banco, cual es su id en
el emulador. Un srcdoc resuelve /_blob/... contra la pagina que lo contiene,
asi que con cambiar los ids basta.

La pagina sigue siendo ASCII puro: el banco va como cadena JSON con todo lo
que no es ASCII escapado, y cada "<" como \\u003c para que nada de adentro
pueda cerrar el <script> que lo lleva.
"""
import json
import re
import sys


def rep(s, viejo, nuevo):
    n = s.count(viejo)
    if n != 1:
        sys.exit("se esperaba 1 coincidencia y hay %d: %r" % (n, viejo[:80]))
    return s.replace(viejo, nuevo)


def css(t): return "/*banco:ini*/\n" + t.strip("\n") + "\n/*banco:fin*/\n"
js = css
def html(t): return "<!--banco:ini-->\n" + t.strip("\n") + "\n<!--banco:fin-->\n"


def antes(s, ancla, nuevo): return rep(s, ancla, nuevo + ancla)
def despues(s, ancla, nuevo): return rep(s, ancla, ancla + nuevo)


pagina, carpeta, salida = sys.argv[1:4]
s = open(pagina, encoding="ascii").read()
if s.startswith("<!doctype html><html><head>"):
    s = s.split("\n", 1)[1]
    s = re.sub(r"\s*</body></html>\s*$", "\n", s)
s = re.sub(r"<!--banco:ini-->\n.*?<!--banco:fin-->\n", "", s, flags=re.S)
s = re.sub(r"/\*banco:ini\*/\n.*?/\*banco:fin\*/\n", "", s, flags=re.S)
if "BANCO_HTML" in s:
    sys.exit("la pagina trae un banco sin marcas (version 40): parte de una anterior")

b = open(carpeta + "/banco.html", encoding="utf-8").read()
m = dict(l.split() for l in open(carpeta + "/mapa_fotos.txt") if l.strip())

# --- el banco: fotos con los ids del emulador -----------------------------
usados = set(re.findall(r"\b[0-9a-f]{32}\b", b))
falta = usados - set(m)
if falta:
    sys.exit("fotos del banco sin copiar al emulador: %s" % sorted(falta))
b = re.sub(r"\b[0-9a-f]{32}\b", lambda x: m[x.group(0)], b)

# Las fotos propias (subirlas y marcar piezas) usan la base de datos del
# banco original: aqui dentro no hay, y el aviso lo dice sin mandar a nadie
# a "abrir esta pagina", que ya esta abierta.
b = rep(b, "Para subir fotos abre esta página en Claude con tu cuenta (dueño o editor).",
        "Subir y marcar fotos propias se hace en el banco original; aquí se ven las fotos de referencia.")

b = rep(b, "</body>\n</html>", open(carpeta + "/integrado.html", encoding="utf-8").read() + "</body>\n</html>")

cadena = json.dumps(b, ensure_ascii=True).replace("<", "\\u003c")

# --- estilo ---------------------------------------------------------------
CSS = r"""
/* --- el banco de reparacion ---------------------------------------------
   Va al lado de BASIC: no es un paso del juego, es la otra mitad de tener
   una de estas maquinas - abrirla cuando falla. Lleva el verde de la placa,
   igual que BASIC lleva el azul de su pantalla. */
.pasos .paso.paso-taller{flex:0 0 auto;padding-left:14px;padding-right:14px;gap:6px;
  background:linear-gradient(180deg,#24804f 0%,#1d6a44 100%);color:#e3f5ea;
  box-shadow:inset 0 1px 0 rgba(255,255,255,.25),0 1px 2px rgba(0,0,0,.25)}
.pasos .paso.paso-taller:hover,.pasos .paso.paso-taller:focus-visible{
  color:#fff;background:linear-gradient(180deg,#2b915b 0%,#22784d 100%)}
.pasos .paso.paso-taller .soldador{width:14px;height:14px;flex:none;display:inline-block;
  background:linear-gradient(135deg,transparent 0 40%,#e3f5ea 40% 60%,transparent 60%),
             radial-gradient(circle at 78% 78%,#ffd23f 0 2px,transparent 3px)}
@media (max-width:940px){
  .pasos .paso.paso-basic,.pasos .paso.paso-taller{flex:1 1 calc(50% - 3px)}
}
.taller{width:100vw;height:100vh;height:100dvh;max-width:none;max-height:none;margin:0;padding:0;border:0;
  background:#16181b;color:#f2f2f0;overflow:hidden}
.taller[open]{display:flex;flex-direction:column}
.taller::backdrop{background:#000}
.taller-cab{flex:none;display:flex;align-items:center;gap:8px;padding:7px 10px;
  padding-top:max(7px,env(safe-area-inset-top));
  padding-left:max(10px,env(safe-area-inset-left));padding-right:max(10px,env(safe-area-inset-right));
  background:#16181b;box-shadow:0 2px 6px rgba(0,0,0,.5);font-family:"VT323",monospace;font-size:18px}
.taller-cab b{font-weight:400;flex:1 1 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;
  white-space:nowrap;letter-spacing:1px}
.taller-cab b i{font-style:normal;color:#5cc48f}
body:has(.taller[open]){overflow:hidden}
.taller-cab button{font-family:"VT323",monospace;font-size:17px;letter-spacing:1px;text-transform:none;
  cursor:pointer;padding:4px 12px;border-radius:3px;border:1px solid rgba(0,0,0,.4);
  background:linear-gradient(180deg,var(--key),var(--key-lo));color:var(--key-ink)}
.taller-cab button:focus-visible{outline:2px solid #ffd23f;outline-offset:2px}
.taller-cab button{white-space:nowrap;flex:none}
@media (max-width:520px){.taller-cab .largo{display:none}}
.taller iframe{flex:1 1 auto;width:100%;min-height:0;border:0;display:block;background:#f5f5f3}
/* la entrada desde el aparato mismo, en el paso del drive */
.soporte .repara{display:none}
body[data-paso="3"] .soporte .repara{display:block;align-self:start;background:none;border:0;padding:10px 2px;
  font-family:"VT323",monospace;font-size:18px;letter-spacing:.5px;text-transform:none;color:#1d6a44;
  text-decoration:underline;text-underline-offset:3px;cursor:pointer}
.soporte .repara:focus-visible{outline:2px solid #1d6a44;outline-offset:2px}
"""
s = despues(s, "@media (prefers-reduced-motion:reduce){.aviso-tv{transition:none}}\n", css(CSS))

# --- el boton, al lado de BASIC, y la entrada desde cada aparato ------------
s = despues(s, '<span>BASIC</span><i class="cursor" aria-hidden="true"></i></button>\n', html("""
      <!-- El banco de reparacion: desarmar la maquina real, pieza por
           pieza, cuando la de verdad no enciende o la cinta no carga. -->
      <button type="button" class="paso paso-taller" id="pasoTaller"
        data-ayuda="Banco de reparaci&#243;n: abre tu XL/XE, la casetera o la disquetera y encuentra la falla"><i class="soldador" aria-hidden="true"></i><span>Reparar</span></button>
"""))
s = despues(s, '<button type="button" class="sigue" data-soporte="cas">Poner una cinta</button>\n', html("""
          <button type="button" class="repara" data-equipo="xc12">&#191;Falla tu casetera? C&#243;mo repararla</button>
"""))
s = despues(s, '<button type="button" class="sigue" data-soporte="disk">Poner un disco</button>\n', html("""
          <button type="button" class="repara" data-equipo="d1050">&#191;Falla tu disquetera? C&#243;mo repararla</button>
"""))

# --- el dialogo -----------------------------------------------------------
s = antes(s, "    <!-- la pagina escaneada del manual, grande -->", html("""
    <!-- el banco de reparacion, a pantalla completa; su pagina se carga
         recien al abrirlo la primera vez -->
    <dialog class="taller" id="taller" aria-labelledby="tallerT">
      <div class="taller-cab">
        <b id="tallerT">Banco de reparaci&#243;n<span class="largo"> &#183; <i id="tallerEquipo"></i></span></b>
        <button type="button" id="tallerCerrar" aria-label="Volver al emulador">&#8592; Volver<span class="largo"> al emulador</span></button>
      </div>
      <iframe id="tallerMarco" title="Banco de reparaci&#243;n Atari XL/XE y caseteras"></iframe>
    </dialog>
"""))

# --- abrir y cerrar ---------------------------------------------------------
JS = r"""
    /* El banco de reparacion. Mientras esta abierto la maquina se queda
       quieta - como la de verdad cuando se la da vuelta para abrirla - y al
       volver sigue donde estaba, pausada o no. window.taller es lo que ve la
       pagina del banco desde su iframe. */
    var tallerDlg = document.getElementById("taller"), tallerPausa = false;
    var tallerPedido = null, tallerVentana = null;
    window.taller = {
      abrir: function (equipo) {
        var fr = document.getElementById("tallerMarco");
        /* Se entra por el equipo que se tiene delante. Si es el mismo de la
           vez anterior no se toca nada: queda en la pagina donde se dejo. */
        if (equipo && equipo !== tallerPedido) {
          tallerPedido = equipo;
          if (tallerVentana) tallerVentana.irEquipo(equipo, true);
        }
        if (!fr.getAttribute("srcdoc")) fr.setAttribute("srcdoc", window.BANCO_HTML);
        if (tallerDlg.open) return;
        tallerPausa = pausada; pausada = true;
        if (tallerDlg.showModal) tallerDlg.showModal(); else tallerDlg.setAttribute("open", "");
        document.getElementById("tallerCerrar").focus();
      },
      cerrar: function () {
        if (tallerDlg.close) tallerDlg.close(); else tallerDlg.removeAttribute("open");
      },
      listo: function (w) { tallerVentana = w; if (tallerPedido) w.irEquipo(tallerPedido, true); },
      titulo: function (t) { document.getElementById("tallerEquipo").textContent = t; },
      /* de la ficha al emulador: la maquina puesta, o el paso del drive */
      ver: function (equipo) {
        var i, maq = -1;
        for (i = 0; i < MAQUINAS.length; i++) if (MAQUINAS[i].id === equipo) maq = i;
        pausada = tallerPausa;
        if (maq >= 0) { elegirMaquina(maq); tallerPedido = equipo; }
        irAPaso(maq >= 0 ? 1 : 3);
        tallerPausa = pausada;      /* el evento close llega despues */
        window.taller.cerrar();
      }
    };
    document.getElementById("tallerCerrar").addEventListener("click", window.taller.cerrar);
    tallerDlg.addEventListener("close", function () { pausada = tallerPausa; });
    /* en captura: un .paso sin numero no debe llegar a irAPaso */
    document.addEventListener("click", function (e) {
      var b = e.target.closest && e.target.closest("#pasoTaller, .repara");
      if (!b) return;
      e.stopPropagation();
      window.taller.abrir(b.dataset.equipo || MAQUINAS[maqElegida].id);
    }, true);

"""
s = antes(s, """    el.pasos.addEventListener("click", function (e) {
      var b = e.target.closest(".paso");""", js(JS))

# --- la pagina del banco, como texto ---------------------------------------
s = s.rstrip("\n") + "\n" + html("<script>\n/* la pagina entera del banco de reparacion (va en un iframe srcdoc) */\n"
                                "window.BANCO_HTML = " + cadena + ";\n"
                                "/* el boton Atras del telefono, en el APK, cierra el banco y no la app */\n"
                                "(function (antes) {\n"
                                "  window.salirPantallaCompleta = function () {\n"
                                "    if (document.getElementById('taller').open) { window.taller.cerrar(); return true; }\n"
                                "    return antes ? antes() : false;\n"
                                "  };\n"
                                "})(window.salirPantallaCompleta);\n</script>")

s.encode("ascii")
open(salida, "w", encoding="ascii").write(s)
print("ok", len(s), "bytes; banco", len(cadena))
