"""Render actual workbook cell values/styles for compact visual QA, not data export."""
from pathlib import Path
import math
import textwrap
from PIL import Image,ImageDraw,ImageFont
from openpyxl import load_workbook


def render(path):
    wb=load_workbook(path,data_only=False);out=Path(path).parent/'workbook_previews';out.mkdir(exist_ok=True)
    font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',14)
    title=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',20)
    thumbs=[]
    for ws in wb:
        cols=min(ws.max_column,5);widths=[min(340,max(140,int(ws.column_dimensions[ws.cell(1,c).column_letter].width*7))) for c in range(1,cols+1)]
        heights=[max(55,min(155,int(ws.row_dimensions[r].height or 30)*2)) for r in range(1,min(ws.max_row,6)+1)]
        image=Image.new('RGB',(sum(widths)+40,sum(heights)+70),'white');draw=ImageDraw.Draw(image)
        draw.text((20,15),ws.title,fill='#173E4B',font=title);y=60
        for r,height in enumerate(heights,1):
            x=20
            for c,width in enumerate(widths,1):
                cell=ws.cell(r,c);bg='#173E4B' if r==1 else '#F0F6F7' if r%2==0 else '#FFFFFF'
                draw.rectangle((x,y,x+width,y+height),fill=bg)
                value=str(cell.value if cell.value is not None else '—')
                lines=textwrap.wrap(value,width=max(10,int((width-16)/7.5)))
                draw.multiline_text((x+8,y+8),'\n'.join(lines[:max(1,(height-16)//17)]),font=font,fill='white' if r==1 else '#19343D',spacing=2)
                x+=width
            y+=height
        image.save(out/(ws.title+'.png'))
        thumb=image.copy();thumb.thumbnail((550,340));thumbs.append((ws.title,thumb))
    contact=Image.new('RGB',(1120,math.ceil(len(thumbs)/2)*370),'#DDE7EA');d=ImageDraw.Draw(contact)
    for i,(name,img) in enumerate(thumbs):
        x=(i%2)*560;y=(i//2)*370;d.text((x+10,y+6),name,font=title,fill='#173E4B');contact.paste(img,(x+5,y+30))
    target=out/'all_sheets.png';contact.save(target);print(target)

if __name__=='__main__':
    import sys
    render(sys.argv[1])
