# Projeto de Prospecção HG Automações

Sites demonstrativos criados para prospecção de pequenas empresas da Baixada Santista.

Cada pasta corresponde a uma empresa e é publicada via GitHub Pages em:
`https://hgautomacoes.github.io/projeto-master/<nome-da-pasta>/`

## Estrutura

- `_templates/academia-luta/`: template-mestre do nicho academia de luta (níveis 1, 2 e 3), com `build.py`, `site.html.j2`, `style.css.j2` e ícones.
- `_templates/hospedagem/`: template do nicho hotéis e pousadas, com cards de quartos (preço do Booking ou "sob consulta"), pop-up de reserva que calcula diárias e envia o pedido para o WhatsApp do hotel, galeria, avaliações e mapa.
- `_ferramentas/wordmark.py`: gera uma logo tipográfica quando a empresa não tem logo publicada (`python3 _ferramentas/wordmark.py "Pousada" "Nome" saida.png --cor "#hex" --acento "#hex"`).
- `_dados/<pasta>.json`: dados reais coletados de cada empresa (Google, Instagram), usados para gerar o site.
- `<pasta>/`: site publicado de cada empresa.

### Gerar ou atualizar um site

```bash
pip install jinja2 pillow
python3 _templates/academia-luta/build.py _dados/<pasta>.json --fotos <pasta-com-as-fotos>
# hotéis e pousadas
python3 _templates/hospedagem/build.py _dados/<pasta>.json --fotos <pasta-com-as-fotos>
```

O nível de robustez (1 a 3), a paleta da marca e todas as seções saem do JSON. Seção sem dado real não é renderizada.

### Logo
Todo site leva a logo no topo e no rodapé. O método de busca e tratamento (ampliação 4K por IA e PNG sem fundo) está em [`_ferramentas/LOGO.md`](_ferramentas/LOGO.md). Os masters 4K ficam em `_logos/`.
