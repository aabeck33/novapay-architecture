"""Junta os PNGs das opções (a) a (d) lado a lado, cada um com o seu título.

Rode a partir da raiz do repo, depois de gerar as opções (a primeiro: ela é o molde das outras):
    ~/.venvs/diagrams/bin/python architecture/options/side_by_side.py

Todas usam a MESMA escala e ficam alinhadas pelo topo, então as partes iguais aparecem na mesma altura.
"""
import glob

from PIL import Image, ImageDraw, ImageFont

OPT = [("a", "Opção (a): manter o servidor antigo de payouts, só que maior"),
       ("b", "Opção (b): aposentar o servidor antigo de payouts"),
       ("c", "Opção (c): a opção (b) mais uma segunda região para o Checkout"),
       ("d", "Opção (d): a opção (c) mais a NovaPay inteira na segunda região, com os payouts")]
SCALE, GAP, TOP = 0.5, 80, 200
font = ImageFont.truetype(glob.glob("/usr/share/fonts/**/DejaVuSans-Bold.ttf", recursive=True)[0], 64)
ims = []
for k, _ in OPT:
    im = Image.open(f"architecture/options/{k}/novapay-{k}.png").convert("RGB")
    ims.append(im.resize((round(im.width * SCALE), round(im.height * SCALE)), Image.LANCZOS))
W = sum(i.width for i in ims) + GAP * (len(ims) + 1)
H = max(i.height for i in ims)
out = Image.new("RGB", (W, H + TOP + GAP), "white")
d = ImageDraw.Draw(out)
x = GAP
for im, (_, t) in zip(ims, OPT):
    d.text((x, 60), t, fill="#232F3E", font=font)
    out.paste(im, (x, TOP))
    d.rectangle([x - 10, TOP - 10, x + im.width + 10, TOP + im.height + 10], outline="#9AA8BC", width=4)
    x += im.width + GAP
out.save("architecture/options/side-by-side.png", optimize=True)
print(out.size)
