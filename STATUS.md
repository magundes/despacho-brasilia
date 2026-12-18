# STATUS.md — Radar Brasil (ex despacho-brasilia)

Clipping diário de Brasília (Poderes, Congresso, Judiciário, DOU) parte do
ecossistema Radar do Eixo. Coleta real via RSS (Google News + fontes oficiais)
→ funil estrutural (`funil_estrutural.py`) → `validacao_links.py` → template →
`index.html` (GitHub Pages).

## Repo / Deploy

- Remote: `https://github.com/magundes/radar-brasilia.git` (renomeado de `despacho-brasilia`).
- Domínio: `radardoeixo.com.br` (CNAME).
- Fonte de verdade dos coletores: `C:\Users\mathe\Scripts\`. Este repo guarda a
  cópia publicada (`index.html` + `template_base.html` + `coletar_clipping.py` +
  `funil_estrutural.py` + `validacao_links.py`).

## Funil

Sequência rígida: Importância (fato estrutural concreto) → Relevância (corte de
ruído/linguiça) → Utilidade Pública (etiqueta + ranking). Foco `brasilia`
privilegia regulação/legislativo. Regra de ouro PL 743/2025 (eVTOL/carros
voadores) sobe para abertura (Hero).

## Segurança

- `PIX_CODE` vem de `.env` (fora do Git) via `os.getenv`. `.env` no `.gitignore`.
- `validacao_links.py` e `funil_estrutural.py` mantidos com hash idêntico ao de `Scripts/`.
- Coleta com `--no-email` nos testes.

## Regras que não podem quebrar

1. Zero mock, zero placeholder, zero "Exemplo" no `index.html`.
2. `py_compile` sem erro em `coletar_clipping.py`, `funil_estrutural.py`, `validacao_links.py`.
3. 5 editorias via template; selo Assinante com contraste AA.
4. Links aprovados validados com HTTP < 400.
