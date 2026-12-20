#!/usr/bin/env python3
"""Mete el banco de reparacion dentro de la pagina del emulador.

Uso: python3 aplica_banco.py pagina.html ../banco/banco.html ../banco/mapa_fotos.txt salida.html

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


pagina, banco, mapa, salida = sys.argv[1:5]
s = open(pagina, encoding="ascii").read()
b = open(banco, encoding="utf-8").read()
m = dict(l.split() for l in open(mapa) if l.strip())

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
.taller-cab button{font-family:"VT323",monospace;font-size:17px;letter-spacing:1px;text-transform:none;
  cursor:pointer;padding:4px 12px;border-radius:3px;border:1px solid rgba(0,0,0,.4);
  background:linear-gradient(180deg,var(--key),var(--key-lo));color:var(--key-ink)}
.taller-cab button:focus-visible{outline:2px solid #ffd23f;outline-offset:2px}
.taller-cab button{white-space:nowrap;flex:none}
@media (max-width:520px){.taller-cab b i{display:none}}
.taller iframe{flex:1 1 auto;width:100%;min-height:0;border:0;display:block;background:#f5f5f3}
"""
s = rep(s, "@media (prefers-reduced-motion:reduce){.aviso-tv{transition:none}}\n</style>",
        "@media (prefers-reduced-motion:reduce){.aviso-tv{transition:none}}\n" + CSS + "</style>")

# --- el boton, al lado de BASIC --------------------------------------------
s = rep(s, '<span>BASIC</span><i class="cursor" aria-hidden="true"></i></button>\n    </nav>',
        '<span>BASIC</span><i class="cursor" aria-hidden="true"></i></button>\n'
        '      <!-- El banco de reparacion: desarmar la maquina real, pieza por\n'
        '           pieza, cuando la de verdad no enciende o la cinta no carga. -->\n'
        '      <button type="button" class="paso paso-taller" id="pasoTaller"\n'
        '        data-ayuda="Banco de reparaci&#243;n: abre tu XL/XE o la casetera y encuentra la falla">'
        '<i class="soldador" aria-hidden="true"></i><span>Reparar</span></button>\n'
        '    </nav>')

# --- el dialogo -----------------------------------------------------------
s = rep(s, "    <!-- la pagina escaneada del manual, grande -->",
        '    <!-- el banco de reparacion, a pantalla completa; su pagina se carga\n'
        '         recien al abrirlo la primera vez -->\n'
        '    <dialog class="taller" id="taller" aria-labelledby="tallerT">\n'
        '      <div class="taller-cab">\n'
        '        <b id="tallerT">Banco de reparaci&#243;n <i>&#183; Atari XL/XE y caseteras</i></b>\n'
        '        <button type="button" id="tallerCerrar">&#8592; Volver al emulador</button>\n'
        '      </div>\n'
        '      <iframe id="tallerMarco" title="Banco de reparaci&#243;n Atari XL/XE y caseteras"></iframe>\n'
        '    </dialog>\n\n'
        "    <!-- la pagina escaneada del manual, grande -->")

# --- abrir y cerrar ---------------------------------------------------------
JS = r"""    /* El banco de reparacion. Mientras esta abierto la maquina se queda
       quieta - como la de verdad cuando se la da vuelta para abrirla - y al
       volver sigue donde estaba, pausada o no. */
    var taller = { dlg: document.getElementById("taller"), pausaPrevia: false };
    function abrirTaller() {
      var fr = document.getElementById("tallerMarco");
      if (!fr.getAttribute("srcdoc") && window.BANCO_HTML) fr.setAttribute("srcdoc", window.BANCO_HTML);
      if (taller.dlg.open) return;
      taller.pausaPrevia = pausada; pausada = true;
      if (taller.dlg.showModal) taller.dlg.showModal(); else taller.dlg.setAttribute("open", "");
      document.getElementById("tallerCerrar").focus();
    }
    document.getElementById("tallerCerrar").addEventListener("click", function () {
      if (taller.dlg.close) taller.dlg.close(); else taller.dlg.removeAttribute("open");
    });
    taller.dlg.addEventListener("close", function () { pausada = taller.pausaPrevia; });
    window.abrirTaller = abrirTaller;

    el.pasos.addEventListener("click", function (e) {
      var b = e.target.closest(".paso");
      if (!b || b.classList.contains("trabado")) return;
      resumeAudio();
      if (b.id === "pasoTaller") { abrirTaller(); return; }
"""
s = rep(s, """    el.pasos.addEventListener("click", function (e) {
      var b = e.target.closest(".paso");
      if (!b || b.classList.contains("trabado")) return;
      resumeAudio();
""", JS)

# --- la pagina del banco, como texto ---------------------------------------
s = s.rstrip("\n") + "\n\n<script>\n/* la pagina entera del banco de reparacion (va en un iframe srcdoc) */\nwindow.BANCO_HTML = " + cadena + ";\n</script>\n"

s.encode("ascii")
open(salida, "w", encoding="ascii").write(s)
print("ok", len(s), "bytes; banco", len(cadena))
