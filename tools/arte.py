"""Gera as artes do Instagram da Súmula Esportiva a partir do noticias.js.

Uso:
  python3 tools/arte.py <id-da-materia> <pasta-de-saida>   -> post.png (1080x1350) e story.png (1080x1920)
  python3 tools/arte.py --logo <pasta-de-saida>            -> logo.png (1080x1080)

Usa só fontes instaladas (Anton e Inter) e o Chromium do Playwright.
"""
import html, json, pathlib, subprocess, sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
CAT = {"futebol": "Futebol", "mundial": "Futebol", "selecao": "Seleção", "automobilismo": "Automobilismo",
       "volei": "Vôlei", "basquete": "Basquete", "futsal": "Futsal", "nfl": "Futebol americano"}

CSS = """
*{margin:0;box-sizing:border-box}
body{width:%(w)dpx;height:%(h)dpx;background:#0d0d0e;color:#fff;font-family:Inter,sans-serif;overflow:hidden;position:relative}
.top{position:absolute;left:72px;right:72px;top:64px;display:flex;align-items:center;justify-content:space-between}
.marca{display:flex;align-items:center;gap:16px;font-family:Anton;font-size:40px;letter-spacing:.5px;text-transform:uppercase}
.marca i{width:22px;height:46px;background:#e1061b;transform:skewX(-14deg)}
.data{font-size:26px;color:#9a9a9a;font-weight:600}
.tag{display:inline-block;background:#e1061b;font-weight:800;font-size:30px;text-transform:uppercase;letter-spacing:1px;padding:12px 22px;transform:skewX(-10deg)}
.tag span{display:inline-block;transform:skewX(10deg)}
h1{font-family:Anton;font-weight:400;text-transform:uppercase;line-height:1.14;letter-spacing:.3px}
.linha{color:#cfcfcf;font-weight:500;line-height:1.35}
.board{background:#fff;color:#0d0d0e;display:grid;grid-template-columns:1fr auto;align-items:center}
.board .tm{font-family:Anton;text-transform:uppercase}
.board .sc{font-family:Anton;color:#e1061b}
.big{font-family:Anton;color:#e1061b;line-height:.85}
.bigl{color:#fff;font-weight:700;text-transform:uppercase;letter-spacing:1px}
.pe{position:absolute;left:0;right:0;bottom:0;background:#e1061b;display:flex;justify-content:space-between;align-items:center;padding:0 72px;font-weight:800;text-transform:uppercase;letter-spacing:1px}
.risco{position:absolute;right:-80px;width:380px;background:#e1061b;transform:skewX(-14deg);opacity:.95}
"""


def carregar():
    js = (RAIZ / "noticias.js").read_text(encoding="utf8")
    out = subprocess.run(["node", "-e", "global.window={};eval(require('fs').readFileSync(0,'utf8'));process.stdout.write(JSON.stringify(window.PORTAL))"],
                         input=js, capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def tam(t, base, limites):
    n = len(t)
    for lim, f in limites:
        if n <= lim:
            return f
    return base


def destaque(n, story):
    e = html.escape
    if n.get("placar"):
        p = n["placar"]
        fs, ss = (64, 104) if story else (56, 92)
        return f"""<div class="board" style="padding:{'34px 44px' if story else '26px 38px'};gap:10px 24px">
          <div class="tm" style="font-size:{fs}px">{e(p['a'])}</div><div class="sc" style="font-size:{ss}px">{e(p['pa'])}</div>
          <div class="tm" style="font-size:{fs}px">{e(p['b'])}</div><div class="sc" style="font-size:{ss}px">{e(p['pb'])}</div>
          <div style="grid-column:1/3;font-size:24px;color:#555;font-weight:600;margin-top:6px">{e(p.get('nota',''))}</div></div>"""
    if n.get("numero"):
        v = n["numero"]
        return f"""<div><div class="big" style="font-size:{300 if story else 230}px">{e(v['v'])}</div>
          <div class="bigl" style="font-size:{34 if story else 30}px;margin-top:14px">{e(v['l'])}</div></div>"""
    return ""


def capa(n):
    """Foto de capa da modalidade (capas/<arquivo>), em data URI, ou None."""
    import base64, re
    cj = RAIZ / "capas" / "capas.js"
    if not cj.exists():
        return None
    try:
        out = subprocess.run(["node", "-e", "global.window={};eval(require('fs').readFileSync(0,'utf8'));process.stdout.write(JSON.stringify(window.CAPAS||{}))"],
                             input=cj.read_text(encoding="utf8"), capture_output=True, text=True, check=True).stdout
        cp = json.loads(out).get(n["cat"])
    except Exception:
        return None
    if not cp:
        return None
    f = RAIZ / "capas" / cp["f"]
    if not f.exists():
        return None
    return "data:image/jpeg;base64," + base64.b64encode(f.read_bytes()).decode()


def layout(n):
    """Escolhe o modelo pela notícia: placar, número ou geral (com foto, se houver)."""
    if n.get("placar"):
        return "placar"
    if n.get("numero"):
        return "numero"
    return "geral"


def pagina(n, data, story):
    """Mesmo padrão visual (cores, fonte, marca e rodapé), mas o miolo muda conforme o tipo de notícia,
    e o fundo alterna entre escuro e vermelho para o feed não ficar todo igual."""
    e = html.escape
    w, h = (1080, 1920) if story else (1080, 1350)
    tit = n["titulo"]
    tag = f"{CAT.get(n['cat'], '')} · {n['comp']}"
    tipo = layout(n)
    verm = sum(map(ord, n["id"])) % 2 == 1 and tipo != "geral"   # alterna o fundo de forma estável por matéria
    fundo = "#e1061b" if verm else "#0d0d0e"
    acento = "#ffd84d" if verm else "#e1061b"
    pe_bg = "#0d0d0e" if verm else "#e1061b"
    tagcss = "background:#0d0d0e" if verm else ""
    topo = f"""<div class="top"><div class="marca"><i style="{'background:#0d0d0e' if verm else ''}"></i>Súmula Esportiva</div>
      <div class="data" style="{'color:#ffe1e3' if verm else ''}">{e(data)}</div></div>"""
    rodape = f"""<div class="pe" style="background:{pe_bg};height:{110 if story else 88}px;font-size:{30 if story else 26}px">
      <span>{'Leia a matéria completa' if story else 'Matéria completa no site'}</span><span>sumulaesportiva.com.br</span></div>"""
    L = 72
    if tipo == "placar":
        p = n["placar"]
        ss = 200 if story else 150
        nome = lambda t: tam(t, 64 if story else 54, [(10, 120 if story else 100), (16, 96 if story else 80), (22, 80 if story else 66)])
        fs = tam(tit, 52, [(60, 70), (90, 62), (125, 56)]) if story else tam(tit, 44, [(60, 58), (90, 52), (125, 47)])
        miolo = f"""
        <div style="position:absolute;left:{L}px;right:{L}px;top:{230 if story else 180}px"><div class="tag" style="{tagcss}"><span>{e(tag)}</span></div></div>
        <div style="position:absolute;left:{L}px;right:{L}px;top:{400 if story else 290}px;display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:{10 if story else 0}px 30px">
          <div style="font-family:Anton;font-size:{nome(p['a'])}px;text-transform:uppercase;line-height:1.05;overflow-wrap:anywhere">{e(p['a'])}</div>
          <div style="font-family:Anton;font-size:{ss}px;color:{acento};line-height:1">{e(p['pa'])}</div>
          <div style="font-family:Anton;font-size:{nome(p['b'])}px;text-transform:uppercase;line-height:1.05;overflow-wrap:anywhere">{e(p['b'])}</div>
          <div style="font-family:Anton;font-size:{ss}px;color:{acento};line-height:1">{e(p['pb'])}</div>
        </div>
        <div style="position:absolute;left:{L}px;right:{L}px;top:{900 if story else 640}px;text-align:left;font-size:{28 if story else 24}px;font-weight:700;opacity:.75;text-transform:uppercase;letter-spacing:1px">{e(p.get('nota',''))}</div>
        <div style="position:absolute;left:{L}px;right:{L}px;bottom:{260 if story else 150}px;border-top:6px solid {acento};padding-top:{34 if story else 26}px">
          <h1 style="font-size:{fs}px">{e(tit)}</h1>
          <div class="linha" style="font-size:{32 if story else 27}px;margin-top:18px;{'color:#ffe1e3' if verm else ''}">{e(n['linha'])}</div>
        </div>"""
    elif tipo == "numero":
        v = n["numero"]
        big = tam(v["v"], 220, [(2, 520), (3, 420), (5, 320)]) if story else tam(v["v"], 180, [(2, 420), (3, 340), (5, 260)])
        fs = tam(tit, 52, [(60, 70), (90, 62), (125, 56)]) if story else tam(tit, 44, [(60, 58), (90, 52), (125, 47)])
        miolo = f"""
        <div style="position:absolute;left:{L}px;right:{L}px;top:{230 if story else 180}px"><div class="tag" style="{tagcss}"><span>{e(tag)}</span></div></div>
        <div style="position:absolute;left:{L - 10}px;right:{L}px;top:{380 if story else 270}px">
          <div style="font-family:Anton;font-size:{big}px;color:{acento};line-height:.85">{e(v['v'])}</div>
          <div class="bigl" style="font-size:{40 if story else 34}px;margin-top:20px;padding-left:10px">{e(v['l'])}</div>
        </div>
        <div style="position:absolute;left:{L}px;right:{L}px;bottom:{260 if story else 150}px">
          <h1 style="font-size:{fs}px">{e(tit)}</h1>
          <div class="linha" style="font-size:{32 if story else 27}px;margin-top:18px;{'color:#ffe1e3' if verm else ''}">{e(n['linha'])}</div>
        </div>"""
    else:
        foto = capa(n)
        fs = tam(tit, 66, [(60, 104), (80, 94), (100, 84), (125, 76)]) if story else tam(tit, 56, [(60, 90), (80, 80), (100, 72), (125, 64)])
        if foto:
            bg = f"""<div style="position:absolute;inset:0;background:url('{foto}') center/cover"></div>
            <div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(13,13,14,.55) 0%,rgba(13,13,14,.35) 35%,rgba(13,13,14,.92) 68%,#0d0d0e 100%)"></div>"""
        else:
            bg = f"""<div class="risco" style="top:-200px;height:{h + 400}px;right:-330px;width:520px;opacity:.9;transform:skewX(-18deg)"></div>
            <div class="risco" style="top:-200px;height:{h + 400}px;right:250px;width:40px;opacity:.6;transform:skewX(-18deg)"></div>"""
        miolo = f"""{bg}
        <div style="position:absolute;left:{L}px;right:{L}px;bottom:{260 if story else 150}px;display:flex;flex-direction:column;gap:{36 if story else 28}px">
          <div><div class="tag"><span>{e(tag)}</span></div></div>
          <h1 style="font-size:{fs}px">{e(tit)}</h1>
          <div class="linha" style="font-size:{34 if story else 29}px">{e(n['linha'])}</div>
        </div>"""
    corpo = miolo + topo + rodape
    css = CSS % {'w': w, 'h': h} + f"body{{background:{fundo}}}"
    return f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>{css}</style></head><body>{corpo}</body></html>", w, h


def logo():
    css = """*{margin:0}body{width:1080px;height:1080px;background:#e1061b;position:relative;overflow:hidden;font-family:Anton}
    .s{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;color:#fff;font-size:560px;line-height:1;letter-spacing:-10px;padding-bottom:20px}
    .b{position:absolute;width:150px;height:1400px;background:#0d0d0e;transform:rotate(14deg);left:640px;top:-160px}"""
    corpo = "<div class='b'></div><div class='s'>SE</div>"
    return f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>{css}</style></head><body>{corpo}</body></html>", 1080, 1080


def render(htmls, saida):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        for nome, (doc, w, h) in htmls.items():
            pg = b.new_page(viewport={"width": w, "height": h})
            pg.set_content(doc)
            pg.wait_for_timeout(300)
            pg.screenshot(path=str(saida / nome))
            pg.close()
        b.close()


if __name__ == "__main__":
    if sys.argv[1] == "--logo":
        saida = pathlib.Path(sys.argv[2]); saida.mkdir(parents=True, exist_ok=True)
        render({"logo.png": logo()}, saida)
    else:
        dados = carregar()
        n = next(x for x in dados["noticias"] if x["id"] == sys.argv[1])
        a, m, d = n["data"].split("-")
        data = f"{d}/{m}/{a}"
        saida = pathlib.Path(sys.argv[2]); saida.mkdir(parents=True, exist_ok=True)
        render({"post.png": pagina(n, data, False), "story.png": pagina(n, data, True)}, saida)
    print("ok")
