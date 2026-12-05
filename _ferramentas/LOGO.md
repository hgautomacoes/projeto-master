# Método de logo (obrigatório em todo site)

A logo entra no **topo** (no lugar do nome por extenso) e, em tamanho pequeno, no **rodapé** junto dos contatos.
No JSON do prospect: `"logo": "logo-<slug>.png"` (arquivo na pasta de fotos). Para manter o nome ao lado da logo no topo, use `"logo_com_texto": true`.

## 1. Onde buscar (nesta ordem)
1. **Web scraping**: Google Imagens com `"<nome da empresa> <cidade> logo"`. Abrir o resultado e ler o `imgurl` original (o tamanho real vem nos parâmetros `w`/`h`). As melhores fontes são:
   - a foto de perfil da página no Facebook (até 1000 px, via `lookaside.fbsbx.com/.../media/?media_id=...`);
   - os apps de benefício (Gurupass, Wellhub, TotalPass), que costumam ter até 1080 px;
   - a foto de perfil do Instagram, que é o último recurso (só 150 a 320 px).
2. **WhatsApp Web** (só visualizar o perfil ou o catálogo, nunca enviar nada). Observação: o navegador embutido do Claude não é aceito pelo WhatsApp Web, então este passo depende do navegador do Henrique.
3. **Google Imagens** com `"<nome da empresa> - <cidade> - LOGO"`: baixar a imagem de melhor resolução.

Quando o servidor de imagens é bloqueado no ambiente, a imagem é lida pelo navegador (fetch na própria origem → base64) e salva localmente.

## 2. Tratamento
`python3 _ferramentas/logo_pipeline.py <entrada> <saida_base> --modo circulo|quadrado|rembg|disco`

O script faz:
- a ampliação por IA (EDSR x4 para entradas abaixo de 1000 px, FSRCNN x4 acima disso), seguida de Lanczos até **3840 px (4K)** e um leve unsharp;
- a remoção do fundo:
  - `circulo`: selo redondo sobre fundo liso, com máscara circular antialias;
  - `quadrado`: logo-ilustração com fundo próprio, recortada em cantos arredondados;
  - `rembg`: logos soltas sobre fundo liso (modelo isnet);
  - `disco`: corte circular da imagem inteira.
- a geração de `<saida>-4k.png` (master, guardado em `_logos/`) e de `<saida>.png` com 512 px (versão web, copiada para a pasta de fotos).

Dependências: `pip install "opencv-contrib-python-headless<5" "rembg[cpu]"` e os modelos `EDSR_x4.pb` e `FSRCNN_x4.pb` (repositórios Saafke no GitHub) em `~/models/` ou em `$SR_MODELS`.

## 3. Conferência
Antes de publicar, conferir a logo sobre fundo claro e sobre fundo escuro, com o topo normal, o topo rolado, a versão mobile e o rodapé. O `rembg` falha em logos-ilustração com fundo detalhado; nesse caso, use `quadrado`.

## Atualização (lote 2)
- `logo_pipeline.py` ganhou os modos `branco` (logo escura em fundo branco) e `preto` (logo clara em fundo preto).
- `finalize_logo.py <in-4k> <master> <web> [--limiar-preto N]`: recorta bordas transparentes, remove fundo escuro residual e gera master 4K + versão web (600 px).
- Logos escuras em header transparente: usar `"logo_chip": true` no JSON (fundo branco arredondado atrás da logo no topo e no rodapé).
