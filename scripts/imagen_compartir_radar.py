"""Imagen para compartir de las entradas del Radar de Salud (3 nov 2026).

1200 × 630 (la que enseñan WhatsApp, Facebook, LinkedIn y X): la portada de
la entrada de fondo, la píldora «RADAR DE SALUD», el titular en Rubik y la
pastilla de marca (logo + clubdenutricion.es). Hecha con código (HTML +
Playwright con Edge); el texto sale siempre exacto.

Uso (desde la carpeta de la web):
    python scripts/imagen_compartir_radar.py            # solo las que faltan
    python scripts/imagen_compartir_radar.py --todas    # rehace todas
    python scripts/imagen_compartir_radar.py <slug>     # solo esa

Salida: public/images/radar-compartir/<slug>.jpg. RadarLayout la usa como
og:image si existe; si no, usa la portada. Hay que generarla antes de
compilar y subir (la tarea de GitHub no tiene Edge).
"""
import base64
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

WEB = Path(__file__).resolve().parent.parent
RADAR = WEB / "src" / "content" / "radar"
SALIDA = WEB / "public" / "images" / "radar-compartir"
FUENTES = WEB / "public" / "fonts"
LOGO = WEB / "public" / "images" / "site" / "logo-icono.png"


def datos(md: Path) -> dict:
    texto = md.read_text(encoding="utf-8")
    cabecera = texto.split("---", 2)[1]
    campos = {}
    for linea in cabecera.splitlines():
        m = re.match(r'^(\w+):\s*"?(.*?)"?\s*$', linea)
        if m:
            campos[m.group(1)] = m.group(2)
    return campos


def b64(ruta: Path, tipo: str) -> str:
    return f"data:{tipo};base64," + base64.b64encode(ruta.read_bytes()).decode()


def fuente(nombre: str) -> Path:
    """Archivo de fuente de la web: «rubik-latin-<hash>.woff2» (sin «ext») o «rubik-latin-ext-<hash>.woff2»."""
    return next(f for f in FUENTES.glob(f"{nombre}-*.woff2") if f.stem.count("-") == nombre.count("-") + 1)


def html(titular: str, portada: Path) -> str:
    rubik = b64(fuente("rubik-latin"), "font/woff2")
    rubik_ext = b64(fuente("rubik-latin-ext"), "font/woff2")
    fredoka = b64(fuente("fredoka-latin"), "font/woff2")
    foto = b64(portada, "image/jpeg")
    logo = b64(LOGO, "image/png")
    # El mismo icono del radar que la web (mdi-radar, src/lib/iconos.ts).
    iconos = (WEB / "src" / "lib" / "iconos.ts").read_text(encoding="utf-8")
    icono = re.search(r"export const radar = \{ svg: '(.*?)' \}", iconos).group(1)
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
@font-face {{ font-family: Rubik; src: url({rubik}) format('woff2'); font-weight: 300 900; }}
@font-face {{ font-family: Rubik; src: url({rubik_ext}) format('woff2'); font-weight: 300 900; unicode-range: U+0100-024F; }}
@font-face {{ font-family: Fredoka; src: url({fredoka}) format('woff2'); font-weight: 300 700; }}
* {{ margin: 0; box-sizing: border-box; }}
body {{ width: 1200px; height: 630px; overflow: hidden; position: relative; font-family: Fredoka; }}
.foto {{ position: absolute; inset: 0; background: url({foto}) center / cover; }}
/* Degradado ciruela desde abajo para que el titular se lea sobre cualquier foto. */
.velo {{ position: absolute; inset: 0; background: linear-gradient(to top, rgba(60,20,42,.94) 0%, rgba(108,47,80,.80) 38%, rgba(108,47,80,.15) 68%, rgba(108,47,80,0) 100%); }}
.pildora {{ position: absolute; left: 56px; top: 44px; background: #f964c0; color: #fff; font-weight: 600; font-size: 24px; letter-spacing: .06em; padding: 8px 20px; border-radius: 999px; display: flex; align-items: center; gap: 10px; box-shadow: 0 4px 14px rgba(0,0,0,.18); }}
.pildora svg {{ width: 28px; height: 28px; }}
.marca {{ position: absolute; right: 48px; top: 44px; background: #fff; border-radius: 999px; padding: 8px 20px 8px 10px; display: flex; align-items: center; gap: 10px; color: #6c2f50; font-weight: 600; font-size: 24px; box-shadow: 0 4px 14px rgba(0,0,0,.18); }}
.marca img {{ width: 40px; height: 40px; object-fit: contain; }}
h1 {{ position: absolute; left: 56px; right: 56px; bottom: 50px; font-family: Rubik; font-weight: 700; color: #fff; font-size: 56px; line-height: 1.12; text-wrap: balance; text-shadow: 0 2px 12px rgba(0,0,0,.25); }}
</style></head><body>
<div class="foto"></div><div class="velo"></div>
<div class="pildora">{icono}RADAR DE SALUD</div>
<div class="marca"><img src="{logo}">clubdenutricion.es</div>
<h1 id="t">{titular}</h1>
</body></html>"""


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    todas = "--todas" in sys.argv
    SALIDA.mkdir(parents=True, exist_ok=True)
    carpetas = sorted(p for p in RADAR.iterdir() if (p / "index.md").exists())
    with sync_playwright() as pw:
        nav = pw.chromium.launch(channel="msedge")
        pg = nav.new_page(viewport={"width": 1200, "height": 630})
        for carpeta in carpetas:
            d = datos(carpeta / "index.md")
            slug = d.get("slug") or carpeta.name
            destino = SALIDA / f"{slug}.jpg"
            if args and slug not in args and carpeta.name not in args:
                continue
            if destino.exists() and not todas and not args:
                continue
            titular = d.get("titular") or d["title"]
            portada = carpeta / d.get("image", "./cover.jpg").removeprefix("./")
            pg.set_content(html(titular, portada))
            pg.evaluate("document.fonts.ready")
            # Si el titular no cabe en 3 líneas, se reduce la letra.
            pg.evaluate("""() => { const t = document.getElementById('t'); let s = 56;
                while (t.getBoundingClientRect().height > 3 * s * 1.12 + 2 && s > 38) { s -= 2; t.style.fontSize = s + 'px'; } }""")
            pg.screenshot(path=str(destino), type="jpeg", quality=86)
            print("hecha", destino.relative_to(WEB))
        nav.close()


if __name__ == "__main__":
    main()
