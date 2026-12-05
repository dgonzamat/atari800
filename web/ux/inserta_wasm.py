"""Cambia el emulador incrustado en la pagina por un a8.js recien compilado.

    python3 inserta_wasm.py pagina.html a8.js salida.html

a8.js sale de util/wasm.sh (con -sSINGLE_FILE_BINARY_ENCODE=0, para que el
WASM vaya en base64 y la pagina siga siendo ASCII). El bloque que se
reemplaza empieza en "var A8 = (" y termina en la ultima linea del envoltorio
de Emscripten; todo lo que esta antes y despues - la pagina, el catalogo, los
datos - queda como estaba.
"""
import re
import sys

src, js, dst = sys.argv[1], sys.argv[2], sys.argv[3]
s = open(src, encoding="ascii").read()
nuevo = open(js, encoding="ascii").read()

a = s.find("var A8 = (")
if a < 0 or s.count("var A8 = (") != 1:
    sys.exit("no encuentro el inicio del bloque del emulador")
# El envoltorio viejo cierra con module.exports / define / exports["A8"];
# uno nuevo cierra con una sola linea que termina en define([],()=>A8);
m = re.compile(r'exports\["A8"\] = A8;\n').search(s, a)
if not m:
    sys.exit("no encuentro el final del bloque del emulador")
if "A8" not in nuevo or "_a8_norma" not in nuevo:
    sys.exit("a8.js no trae a8_norma: se compilo desde el util/a8web.c viejo?")
s = s[:a] + nuevo.rstrip("\n") + "\n" + s[m.end():]
try:
    s.encode("ascii")
except UnicodeEncodeError as e:
    sys.exit("la pagina quedo con caracteres no ASCII: %s" % e)
open(dst, "w", encoding="ascii").write(s)
print("emulador reemplazado: %d bytes" % len(s))
