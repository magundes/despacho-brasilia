import sys
import os
import html
import urllib.request
import xml.etree.ElementTree as ET
import json
import re
import unicodedata
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime

sys.stdout.reconfigure(encoding="utf-8")

FEEDS = {
    "Atos Normativos & DOU": [
        ("Atos do Planalto & MPs", "https://news.google.com/rss/search?q=(%22Di%C3%A1rio+Oficial+da+Uni%C3%A3o%22+OR+%22Medida+Provis%C3%B3ria%22+OR+%22decreto+presidencial%22+OR+%22veto+presidencial%22)+when:1d&hl=pt-BR&gl=BR&ceid=BR:pt-419"),
        ("Diário Oficial da União (in.gov.br)", "https://news.google.com/rss/search?q=site:in.gov.br+(decreto+OR+%22medida+provis%C3%B3ria%22+OR+portaria+OR+nomea+OR+exonera+OR+veto)+when:1d&hl=pt-BR&gl=BR&ceid=BR:pt-419"),
    ],
    "Executivo & Planalto": [
        ("Planalto / Presidência / Casa Civil", "https://news.google.com/rss/search?q=(Lula+OR+Planalto+OR+%22Casa+Civil%22+OR+Haddad+OR+%22Rela%C3%A7%C3%B5es+Institucionais%22)+when:1d&hl=pt-BR&gl=BR&ceid=BR:pt-419"),
        ("Poder360 / CNN / G1 Política", "https://news.google.com/rss/search?q=(site:poder360.com.br+OR+site:cnnbrasil.com.br/politica+OR+site:g1.globo.com/politica)+when:1d&hl=pt-BR&gl=BR&ceid=BR:pt-419"),
    ],
    "Ações Ministeriais & Esplanada": [
        ("Ministérios & Pastas Federais", "https://news.google.com/rss/search?q=(%22Minist%C3%A9rio+da+Fazenda%22+OR+%22Minist%C3%A9rio+da+Sa%C3%BAde%22+OR+%22Minist%C3%A9rio+da+Educa%C3%A7%C3%A3o%22+OR+%22Minist%C3%A9rio+da+Justi%C3%A7a%22+OR+%22Minist%C3%A9rio+dos+Transportes%22+OR+%22Minist%C3%A9rio+de+Minas+e+Energia%22+OR+%22Minist%C3%A9rio+do+Planejamento%22)+when:1d&hl=pt-BR&gl=BR&ceid=BR:pt-419"),
        ("Entregas, Editais & Políticas Públicas", "https://news.google.com/rss/search?q=(ministro+OR+minist%C3%A9rio)+(lan%C3%A7a+OR+anuncia+OR+aprova+OR+publica+OR+edital+OR+programa+OR+pacote)+when:1d&hl=pt-BR&gl=BR&ceid=BR:pt-419"),
    ],
    "Congresso Nacional (Pauta & Votações)": [
        ("Agência Câmara", "https://www.camara.leg.br/noticias/rss/dinamico/ultimas-noticias"),
        ("Agência Senado", "https://www12.senado.leg.br/noticias/feed/todasnoticias/RSS"),
    ],
    "Judiciário (STF & Cortes Superiores)": [
        ("STF / STJ / TCU (JOTA & ConJur)", "https://news.google.com/rss/search?q=(site:conjur.com.br+OR+site:jota.info)+(STF+OR+STJ+OR+TCU)+when:1d&hl=pt-BR&gl=BR&ceid=BR:pt-419"),
        ("Supremo na Imprensa", "https://news.google.com/rss/search?q=STF+(decis%C3%A3o+OR+julgamento+OR+liminar+OR+ministro)+when:1d&hl=pt-BR&gl=BR&ceid=BR:pt-419"),
    ],
    "Bastidores & Divergências Editoriais": [
        ("Bastidores DF (O Bastidor / PlatôBR / Metrópoles)", "https://news.google.com/rss/search?q=(site:obastidor.com.br+OR+site:platobr.com.br+OR+site:metropoles.com/colunas)+when:1d&hl=pt-BR&gl=BR&ceid=BR:pt-419"),
        ("Linha Tradicional (Folha / Estadão / O Globo)", "https://news.google.com/rss/search?q=(site:folha.uol.com.br/poder+OR+site:estadao.com.br/politica+OR+site:oglobo.globo.com/politica)+when:1d&hl=pt-BR&gl=BR&ceid=BR:pt-419"),
        ("Linha Conservadora (Gazeta do Povo / Revista Oeste)", "https://news.google.com/rss/search?q=(site:gazetadopovo.com.br/republica+OR+site:revistaoeste.com/politica)+when:1d&hl=pt-BR&gl=BR&ceid=BR:pt-419"),
    ],
    "Brasília / GDF": [
        ("DF / GDF / Mobilidade & Clima", "https://news.google.com/rss/search?q=(Bras%C3%ADlia+OR+GDF+OR+Ibaneis+OR+Esplanada+OR+EPTG+OR+%22Metr%C3%B4-DF%22)+when:1d&hl=pt-BR&gl=BR&ceid=BR:pt-419"),
    ]
}

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
LIMITE_HORAS = 30
LIMITE_RESUMO = 280
PASTA_SAIDA = r"C:\Users\mathe\Documents\Obsidian\Magundes Vault\Hermes Vault\04_Referencias\Clipping_Brasilia"

def _cortar_resumo(texto, limite=LIMITE_RESUMO):
    """Corta o resumo sem mutilar palavra nem frase: termina no ponto mais
    proximo do limite (se ja tiver passado da metade) ou no ultimo espaco,
    com reticencias. Sem corte seco no meio da palavra."""
    if len(texto) <= limite:
        return texto
    janela = texto[:limite]
    fins = list(re.finditer(r"[.!?](?=\s|$)", janela))
    if fins and fins[-1].end() >= limite * 0.5:
        return janela[:fins[-1].end()].rstrip()
    espaco = janela.rfind(" ")
    if espaco > 0:
        return janela[:espaco].rstrip(" ,;:-–—") + "…"
    return janela.rstrip() + "…"


def limpar_html(texto):
    if not texto:
        return ""
    texto = texto.replace("&nbsp;", " ")
    limpo = re.sub(r"<[^>]+>", " ", texto)
    limpo = html.unescape(limpo)
    return _cortar_resumo(re.sub(r"\s+", " ", limpo).strip())


def _tirar_fonte(titulo, publicador):
    """Google News titula '<manchete> - <veiculo>'. O veiculo ja aparece como
    tag, entao o sufixo sai — so quando bate exatamente com o <source> do feed,
    para nao mutilar manchete que tenha ' - ' no proprio texto."""
    t = (titulo or "").strip()
    pub = (publicador or "").strip()
    if pub and t.endswith(" - " + pub):
        return t[: -(len(pub) + 3)].rstrip()
    return t

TEMPLATE_PATH = r"C:\Users\mathe\Scripts\briefing_brasilia_template.html"

# === NEWSLETTER (assinatura anual Pix R$ 12) ===
PIX_CODE = "00020126580014br.gov.bcb.pix0136cf821f77-c9ba-4efa-8eb4-e563505519fd520400005303986540512.005802BR5924Matheus Fagundes de Cast6009Sao Paulo62230519daqr1583556340398466304FD6A"
FORM_URL = "https://docs.google.com/forms/d/e/1FAIpQLSdlNc0UYvXq7WoKY3d4lU29XGWYWMCbQtP0-pRgxE243u4gEw/viewform"
LIMITE_POR_EIXO = 11
LIMITE_POR_EDITORIA = 14

EDITORIAS = [
    ("exec", "Executivo & Ministérios", ["Executivo & Planalto", "Ações Ministeriais & Esplanada"]),
    ("congresso", "Congresso", ["Congresso Nacional (Pauta & Votações)"]),
    ("judiciario", "Judiciário", ["Judiciário (STF & Cortes Superiores)"]),
    ("dougdf", "DOU & GDF", ["Atos Normativos & DOU", "Brasília / GDF"]),
    ("bastidores", "Bastidores & Divergências", ["Bastidores & Divergências Editoriais"]),
]

GIRO_EIXOS = [
    "Atos Normativos & DOU",
    "Executivo & Planalto",
    "Congresso Nacional (Pauta & Votações)",
    "Judiciário (STF & Cortes Superiores)",
    "Brasília / GDF",
]

JUNK_TITULO = re.compile(
    r"^(Página \d+ do Diário Oficial da União|Seção \d+ - pesquisa\.in\.gov\.br)",
    re.IGNORECASE,
)


def _norm(s):
    s = unicodedata.normalize("NFD", s or "")
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def _busca_item(it):
    return _norm(" ".join([it.get("titulo") or "", it.get("resumo") or "", it.get("fonte") or ""]))


def _escapar(s):
    return html.escape(s or "", quote=True)


def _sem_fonte(titulo):
    t = (titulo or "").strip()
    return t.rsplit(" - ", 1)[0].strip() if " - " in t else t


def _selecionar_itens(dados):
    vistos = set()
    por_eixo = {}
    for nome in FEEDS.keys():
        itens = []
        for it in dados.get(nome, []):
            titulo = (it.get("titulo") or "").strip()
            titulo = re.sub(r"^(?:Áudio|Vídeo)\s*:\s*", "", titulo, flags=re.IGNORECASE)
            link = (it.get("url") or "").strip()
            if len(titulo) < 15 or not link.startswith("http"):
                continue
            if JUNK_TITULO.match(titulo) or titulo.lower().startswith("acompanhe ao vivo"):
                continue
            chave = re.sub(r"\s+", " ", _sem_fonte(titulo).lower()).strip()
            if len(chave) < 10 or chave in vistos:
                continue
            vistos.add(chave)
            sel = {"titulo": titulo, "link": link, "fonte": (it.get("fonte") or "Brasília").strip()}
            hora = (it.get("hora") or "").strip()
            if hora:
                sel["hora"] = hora
            resumo = (it.get("resumo") or "").strip()
            if resumo and len(resumo) >= 20 and chave not in resumo.lower():
                sel["resumo"] = resumo
            itens.append(sel)
            if len(itens) >= LIMITE_POR_EIXO:
                break
        por_eixo[nome] = itens

    editorias = []
    for eid, titulo, fontes in EDITORIAS:
        itens = []
        for nome in fontes:
            itens.extend(por_eixo.get(nome, []))
        editorias.append((eid, titulo, itens[:LIMITE_POR_EDITORIA]))
    return editorias, por_eixo


def _item_html(it):
    meta = f'<span class="tag">{_escapar(it["fonte"])}</span>'
    if it.get("hora"):
        meta += f'<span>{_escapar(it["hora"])}</span>'
    resumo = it.get("resumo")
    resumo_html = f'\n              <p class="item-resumo">{_escapar(resumo)}</p>' if resumo else ""
    return (
        f'            <article class="item searchable" data-busca="{_escapar(_busca_item(it))}">\n'
        f'              <div class="item-meta">{meta}</div>\n'
        f'              <h3 class="item-titulo"><a href="{_escapar(it["link"])}" target="_blank" rel="noopener">{_escapar(it["titulo"])}</a></h3>{resumo_html}\n'
        '            </article>'
    )


def _giro_html(por_eixo):
    vistos = set()
    itens = []
    for nome in GIRO_EIXOS:
        for it in por_eixo.get(nome, [])[:2]:
            chave = it["titulo"].lower()
            if chave in vistos:
                continue
            vistos.add(chave)
            itens.append(it)
    itens.sort(key=lambda x: x.get("hora") or "00:00", reverse=True)
    linhas = []
    for it in itens[:10]:
        meta = _escapar(it["fonte"])
        if it.get("hora"):
            meta += " • " + _escapar(it["hora"])
        linhas.append(
            f'            <li class="searchable" data-busca="{_escapar(_busca_item(it))}">'
            f'<a href="{_escapar(it["link"])}" target="_blank" rel="noopener">{_escapar(it["titulo"])}</a>'
            f'<span class="giro-meta">{meta}</span></li>'
        )
    return "\n".join(linhas)


def _montar_noticias(editorias, por_eixo):
    ativos = [(eid, titulo, itens) for eid, titulo, itens in editorias if itens]
    if not ativos:
        raise RuntimeError("Coleta insuficiente para montar a edicao (nenhuma editoria com itens).")
    total = sum(len(itens) for _, _, itens in ativos)

    hero = None
    for _eid, _titulo, itens in ativos:
        for it in itens:
            if it.get("resumo"):
                hero = it
                break
        if hero:
            break
    if hero is None:
        hero = ativos[0][2][0]
    hero_resumo = hero.get("resumo") or ""

    hero_meta = _escapar(hero["fonte"])
    if hero.get("hora"):
        hero_meta += " • " + _escapar(hero["hora"])

    parte = []
    parte.append('    <section class="hero" data-eixo="hero">')
    parte.append('      <div class="hero-kicker">Manchete principal</div>')
    parte.append(f'      <h2 class="hero-title"><a href="{_escapar(hero["link"])}" target="_blank" rel="noopener">{_escapar(hero["titulo"])}</a></h2>')
    if hero_resumo:
        parte.append(f'      <p class="hero-summary">{_escapar(hero_resumo)}</p>')
    parte.append(f'      <div class="hero-meta">{hero_meta}</div>')
    parte.append('    </section>')
    parte.append('')
    parte.append('    <div class="layout">')
    parte.append('      <div class="col-main">')
    for eid, titulo, itens in ativos:
        parte.append(f'        <section class="eixo" data-eixo="{eid}">')
        parte.append('          <div class="secao-head">')
        parte.append(f'            <h2 class="secao-titulo">{_escapar(titulo)}</h2>')
        parte.append(f'            <span class="secao-count">{len(itens)}</span>')
        parte.append('          </div>')
        parte.append('          <div class="lista">')
        for it in itens:
            parte.append(_item_html(it))
        parte.append('          </div>')
        parte.append('        </section>')
    parte.append('      </div>')
    parte.append('      <aside class="col-side">')
    parte.append('        <section class="giro">')
    parte.append('          <h2 class="giro-titulo">Giro dos Poderes &amp; DOU</h2>')
    parte.append('          <ul class="giro-lista">')
    parte.append(_giro_html(por_eixo))
    parte.append('          </ul>')
    parte.append('        </section>')
    parte.append('      </aside>')
    parte.append('    </div>')
    return "\n".join(parte), total


def gerar_html(dados, data_str, data_br):
    editorias, por_eixo = _selecionar_itens(dados)
    corpo, total = _montar_noticias(editorias, por_eixo)

    with open(TEMPLATE_PATH, "r", encoding="utf-8") as f:
        t = f.read()

    t = re.sub(r"<title>.*?</title>", f"<title>Radar do Eixo — {data_br}</title>", t, count=1)
    t = re.sub(r'(<meta property="og:title" content=")[^"]*(">)', lambda m: m.group(1) + f"Radar do Eixo — {data_br}" + m.group(2), t, count=1)
    t = re.sub(r'<div class="masthead-sub">.*?</div>',
               f'<div class="masthead-sub">Brasília • Ações Ministeriais, Poderes &amp; DOU • Edição de {data_br} • 07h30</div>', t, count=1)
    t = re.sub(r'<div class="rodape-inner">.*?</div>',
               f'<div class="rodape-inner">Radar do Eixo • Edição de {data_br} • 07h30 • Brasília</div>', t, count=1)
    t = re.sub(r"(<!-- CONTEUDO_START -->)(.*?)(<!-- CONTEUDO_END -->)",
               lambda m: m.group(1) + "\n" + corpo + "\n" + m.group(3), t, count=1, flags=re.DOTALL)

    if FORM_URL:
        sep = "&" if "?" in FORM_URL else "?"
        embed = FORM_URL + sep + "embedded=true"
    else:
        embed = ""
    t = t.replace("__FORM_URL__", FORM_URL).replace("__FORM_EMBED_URL__", embed)

    os.makedirs(PASTA_SAIDA, exist_ok=True)
    caminho_html = os.path.join(PASTA_SAIDA, f"Briefing_Brasilia_{data_str}.html")
    with open(caminho_html, "w", encoding="utf-8") as f:
        f.write(t)
    return caminho_html


def coletar():
    agora = datetime.now(timezone.utc)
    agora_br = datetime.now()
    resultado = {}

    for eixo, fontes in FEEDS.items():
        itens_eixo = []
        for nome_fonte, url in fontes:
            try:
                req = urllib.request.Request(url, headers=HEADERS)
                with urllib.request.urlopen(req, timeout=12) as resp:
                    xml_data = resp.read()
                root = ET.fromstring(xml_data)
                for item in root.findall(".//item")[:8]:
                    titulo = _tirar_fonte(item.findtext("title"), item.findtext("source"))
                    link = (item.findtext("link") or "").strip()
                    desc = limpar_html(item.findtext("description"))
                    pub_raw = item.findtext("pubDate")

                    recente = True
                    hora = ""
                    if pub_raw:
                        try:
                            dt = parsedate_to_datetime(pub_raw)
                            if dt.tzinfo is None:
                                dt = dt.replace(tzinfo=timezone.utc)
                            hora = dt.astimezone(timezone(timedelta(hours=-3))).strftime("%H:%M")
                            if (agora - dt) > timedelta(hours=LIMITE_HORAS):
                                recente = False
                        except Exception:
                            pass

                    if recente and titulo and link:
                        itens_eixo.append({
                            "fonte": nome_fonte,
                            "titulo": titulo,
                            "resumo": desc,
                            "url": link,
                            "hora": hora
                        })
            except Exception as e:
                itens_eixo.append({"fonte": nome_fonte, "erro": str(e)})
        resultado[eixo] = itens_eixo

    arquivo_html = gerar_html(resultado, agora_br.strftime("%Y-%m-%d"), agora_br.strftime("%d/%m/%Y"))
    saida = {
        "arquivo_html": arquivo_html,
        "dados": resultado
    }
    print(json.dumps(saida, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    coletar()
