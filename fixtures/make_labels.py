"""Generate fictional test labels. Pillow is only used to regenerate fixtures."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

P=Path(__file__).resolve().parent
def font(size):
    return ImageFont.truetype("DejaVuSansMono.ttf",size)
def label(name, lines):
    im=Image.new("RGB",(1100,570),"#f5f2e8")
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((23,20,1077,550),radius=22,fill="white",outline="#111111",width=5)
    d.text((65,59),"FICTIONAL DELIVERY LABEL",fill="#454545",font=font(34))
    d.line((65,125,1035,125),fill="#151515",width=3)
    for idx,line in enumerate(lines):
        d.text((65,157+idx*69),line,fill="#101010",font=font(43))
    im.save(P/f"{name}.png",optimize=True)
if __name__=="__main__":
    base=["PO: GC-1042","ITEM: HX-480A","QTY: 12","BAY: B-04"]
    label("match",base)
    label("short",base[:2]+["QTY: 9",base[3]])
    label("wrong",[base[0],"ITEM: HX-480B",base[2],"BAY: B-07"])
    label("ambiguous",base[:2]+["QTY: 12","QTY: 18",base[3]])
