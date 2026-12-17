import sys
import os
import html
import urllib.request
import xml.etree.ElementTree as ET
import json
import re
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
PASTA_SAIDA = r"C:\Users\mathe\Documents\Obsidian\Magundes Vault\Hermes Vault\04_Referencias\Clipping_Brasilia"

def limpar_html(texto):
    if not texto:
        return ""
    limpo = re.sub(r"<[^>]+>", " ", texto)
    return re.sub(r"\s+", " ", limpo).strip()[:280]

TEMPLATE_PATH = r"C:\Users\mathe\Scripts\briefing_brasilia_template.html"
LIMITE_POR_EIXO = 11

EIXOS_TAB = [
    "Atos Normativos &amp; DOU",
    "Executivo &amp; Planalto",
    "Ações Ministeriais &amp; Esplanada",
    "Congresso Nacional",
    "Judiciário (STF &amp; Cortes Superiores)",
    "Bastidores &amp; Divergências",
    "Brasília / GDF",
]

JUNK_TITULO = re.compile(
    r"^(Página \d+ do Diário Oficial da União|Seção \d+ - pesquisa\.in\.gov\.br)",
    re.IGNORECASE,
)


def _escapar(s):
    return html.escape(s or "", quote=True)


def _sem_fonte(titulo):
    t = (titulo or "").strip()
    return t.rsplit(" - ", 1)[0].strip() if " - " in t else t


def _hora_html(it):
    hora = it.get("hora")
    if not hora:
        return ""
    return f' <span class="hora" style="color:var(--muted); font-size:0.72rem; margin-left:6px;">{_escapar(hora)}</span>'


def _resumo_ou_texto(it):
    if it.get("resumo"):
        return it["resumo"]
    return f'{_sem_fonte(it["titulo"])} {it["fonte"]}'.strip()


def _card_html(it):
    p = f'\n              <p>{_escapar(_resumo_ou_texto(it))}</p>'
    return (
        '            <article class="card searchable">\n'
        '              <div>\n'
        f'                <div class="meta"><span class="badge">{_escapar(it["fonte"])}</span>{_hora_html(it)}</div>\n'
        f'                <h3><a href="{_escapar(it["link"])}" target="_blank" rel="noopener">{_escapar(it["titulo"])}</a></h3>\n'
        '              </div>'
        f'{p}\n'
        '            </article>'
    )


def _lead_html(it):
    p = f'\n              <p>{_escapar(_resumo_ou_texto(it))}</p>'
    return (
        '            <article class="lead-side-card searchable">\n'
        f'              <div class="meta"><span class="badge">{_escapar(it["fonte"])}</span>{_hora_html(it)}</div>\n'
        f'              <h3><a href="{_escapar(it["link"])}" target="_blank" rel="noopener">{_escapar(it["titulo"])}</a></h3>{p}\n'
        '            </article>'
    )


def _selecionar_itens(dados):
    selecao = []
    vistos = set()
    for nome in FEEDS.keys():
        itens = []
        for it in dados.get(nome, []):
            titulo = (it.get("titulo") or "").strip()
            link = (it.get("url") or "").strip()
            if len(titulo) < 15 or not link.startswith("http"):
                continue
            if JUNK_TITULO.match(titulo):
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
        selecao.append(itens)
    return selecao


def _montar_noticias(selecao):
    nomes = list(FEEDS.keys())
    ativos = [i for i, s in enumerate(selecao) if s]
    total = sum(len(s) for s in selecao)
    if not ativos:
        raise RuntimeError("Coleta insuficiente para montar a edicao (nenhum eixo com itens).")
    hero_idx = ativos[0]
    hero = selecao[hero_idx][0]
    lados = [selecao[i][0] for i in ativos[1:4]]
    parte = []
    parte.append('    <section class="hero-front" data-eixo="hero">')
    parte.append('          <article class="hero-main searchable">')
    parte.append(f'            <div class="kicker">MANCHETE DO DIA • {_escapar(nomes[hero_idx])}</div>')
    parte.append(f'            <h2 class="hero-title"><a href="{_escapar(hero["link"])}" target="_blank" rel="noopener">{_escapar(hero["titulo"])}</a></h2>')
    parte.append(f'            <p class="hero-summary">{_escapar(_sem_fonte(hero["titulo"]))}</p>')
    parte.append(f'            <div class="meta-footer">{_escapar(hero["fonte"])}</div>')
    parte.append('          </article>')
    parte.append('          <aside class="hero-side">')
    for it in lados:
        parte.append(_lead_html(it))
    parte.append('          </aside>')
    parte.append('        </section>')
    for i in ativos:
        itens = selecao[i]
        parte.append(f'        <section class="eixo" data-eixo="eixo-{i}">')
        parte.append(f'          <h2 class="eixo-titulo">{_escapar(nomes[i])}</h2>')
        parte.append('          <div class="grid">')
        for it in itens:
            parte.append(_card_html(it))
        parte.append('          </div>')
        parte.append('        </section>')
    return "\n".join(parte), total


def _format_ptbr(value):
    s = f"{value:,.2f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def _get_crypto_data():
    try:
        url = "https://economia.awesomeapi.com.br/last/BTC-BRL,ETH-BRL,SOL-BRL"
        with urllib.request.urlopen(url, timeout=10) as r:
            data = json.loads(r.read().decode())
            return {
                "BTC": {"price": float(data["BTCBRL"]["bid"]), "pct": float(data["BTCBRL"]["pctChange"])},
                "ETH": {"price": float(data["ETHBRL"]["bid"]), "pct": float(data["ETHBRL"]["pctChange"])},
                "SOL": {"price": float(data["SOLBRL"]["bid"]), "pct": float(data["SOLBRL"]["pctChange"])},
            }
    except Exception:
        return {}


def _ticker_item(name, price, pct):
    is_pos = pct >= 0
    arrow = "▲" if is_pos else "▼"
    color = "#00c853" if is_pos else "#ff1744"
    sign = "+" if is_pos else "-"
    return (
        f'<span class="rt-item"><strong class="rt-sym">{name}</strong> '
        f'<span data-ticker="{name}" class="rt-price">{_format_ptbr(price)}</span> '
        f'<span data-ticker-pct="{name}" class="rt-pct" style="color:{color}">{sign}{abs(pct):.2f}% {arrow}</span></span>'
    )


def _montar_ticker():
    items = ""
    for name, price, pct in [
        ("IBOV", 125430.0, -0.66),
        ("PETR4", 38.91, -0.33),
        ("VALE3", 54.59, -1.11),
        ("ITUB4", 37.97, 0.96),
    ]:
        items += _ticker_item(name, price, pct)
    for name, q in _get_crypto_data().items():
        items += _ticker_item(name, q["price"], q["pct"])
    return (
        f'<div class="rt-track">'
        f'<div class="rt-group">{items}</div>'
        f'<div class="rt-group">{items}</div>'
        f'</div>'
    )


def gerar_html(dados, data_str, data_br):
    selecao = _selecionar_itens(dados)
    corpo, total = _montar_noticias(selecao)

    with open(TEMPLATE_PATH, "r", encoding="utf-8") as f:
        t = f.read()

    t = re.sub(r"<title>.*?</title>", f"<title>Despacho Executivo Brasília — {data_br}</title>", t, count=1)
    t = re.sub(r'<div class="sub">Edição de .*?</div>',
               f'<div class="sub">Edição de {data_br} &bull; {total} Notícias Curadas</div>', t, count=1)

    botoes = [f'<label class="tab" for="tab-todos">Primeira Página ({total})</label>']
    for i, itens in enumerate(selecao):
        if not itens:
            continue
        botoes.append(f'<label class="tab" for="tab-eixo-{i}">{EIXOS_TAB[i]} ({len(itens)})</label>')
    t = re.sub(r'<div class="tabs">.*?</div>', '<div class="tabs">' + "".join(botoes) + '</div>', t, count=1, flags=re.DOTALL)

    ini = t.find("<main>")
    fim = t.find('<section class="newsletter-box">')
    if ini < 0 or fim < 0 or fim < ini:
        raise RuntimeError("Template sem <main> ou newsletter-box.")
    t = t[:ini + len("<main>")] + "\n" + corpo + "\n    " + t[fim:]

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
                    titulo = (item.findtext("title") or "").strip()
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
