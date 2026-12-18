"""Generate the three documentation diagrams. Requires Pillow."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import math

OUT = Path(__file__).resolve().parent
S = 2
INK = "#172a45"
MUTED = "#53657d"
BLUE = "#285de5"
LINE = "#cdd9e8"
BG = "#f5f8fd"
WHITE = "#ffffff"
MINT = "#e3f5ef"
PALE = "#e8f0ff"
GOLD = "#fff1d9"


def font(size, bold=False):
    candidates = [
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "Arial Bold.ttf" if bold else "Arial.ttf",
    ]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size * S)
        except OSError:
            pass
    raise RuntimeError("Install Arial or DejaVu Sans")


class Canvas:
    def __init__(self, width, height, title, subtitle):
        self.im = Image.new("RGB", (width*S, height*S), BG)
        self.d = ImageDraw.Draw(self.im)
        self.text((48, 37), title, 34, bold=True, anchor="lm")
        self.text((48, 76), subtitle, 18, fill=MUTED, anchor="lm")

    def coords(self, xy):
        return tuple(round(v*S) for v in xy)

    def text(self, xy, text, size=20, fill=INK, bold=False, anchor="mm"):
        self.d.text(self.coords(xy), text, font=font(size, bold), fill=fill, anchor=anchor,
                    align="center", spacing=5*S)

    def rect(self, box, fill=WHITE, stroke=LINE, radius=12, width=2):
        self.d.rounded_rectangle(self.coords(box), radius=radius*S, fill=fill,
                                 outline=stroke, width=width*S)

    def ellipse(self, box, fill=WHITE, stroke=BLUE, width=2):
        self.d.ellipse(self.coords(box), fill=fill, outline=stroke, width=width*S)

    def line(self, points, color=MUTED, width=2, arrow=False, dashed=False):
        for a, b in zip(points, points[1:]):
            if not dashed:
                self.d.line([self.coords(a), self.coords(b)], fill=color, width=width*S)
            else:
                length = math.dist(a, b)
                for start in range(0, int(length), 12):
                    end = min(start+7, length)
                    p = (a[0]+(b[0]-a[0])*start/length, a[1]+(b[1]-a[1])*start/length)
                    q = (a[0]+(b[0]-a[0])*end/length, a[1]+(b[1]-a[1])*end/length)
                    self.d.line([self.coords(p), self.coords(q)], fill=color, width=width*S)
        if arrow:
            a, b = points[-2:]
            angle = math.atan2(b[1]-a[1], b[0]-a[0])
            p = (b[0]-12*math.cos(angle-.45), b[1]-12*math.sin(angle-.45))
            q = (b[0]-12*math.cos(angle+.45), b[1]-12*math.sin(angle+.45))
            self.d.polygon([self.coords(b), self.coords(p), self.coords(q)], fill=color)

    def save(self, name):
        self.im.save(OUT / name, optimize=True)


def erd():
    c = Canvas(1800, 1100, "FreshClean · ERD", "Физические таблицы SQLite и логические связи по номеру аккаунта")
    def table(x, y, w, name, fields, color=PALE):
        h = 50 + 34*len(fields)
        c.rect((x,y,x+w,y+h), WHITE)
        c.rect((x,y,x+w,y+49), color, LINE, radius=10)
        c.text((x+15,y+25), name, 23, bold=True, anchor="lm")
        for i, (field, kind) in enumerate(fields):
            yy = y+50+i*34
            if i:
                c.line([(x+10,yy),(x+w-10,yy)], LINE, 1)
            c.text((x+15,yy+17), field, 18, anchor="lm")
            c.text((x+w-14,yy+17), kind, 16, fill=MUTED, anchor="rm")
    # Dashed lines indicate application-level associations, not SQL foreign keys.
    c.line([(420,210),(650,210)], BLUE, 2, arrow=True, dashed=True)
    c.line([(1050,210),(1220,210)], BLUE, 2, arrow=True, dashed=True)
    c.line([(240,268),(240,650)], BLUE, 2, arrow=True, dashed=True)
    table(60,150,360,"credentials",[("phone","TEXT · PK"),("password_hash","TEXT")])
    table(650,150,400,"profiles",[("phone","TEXT · PK"),("name","TEXT"),("email","TEXT"),("addresses","TEXT · JSON")],MINT)
    table(1220,150,520,"orders",[("code","TEXT · PK"),("created","TEXT"),("name","TEXT"),
        ("phone","TEXT"),("address","TEXT"),("pickup_date","TEXT"),("slot","TEXT"),
        ("items","TEXT · JSON"),("total","INTEGER"),("status","INTEGER"),("user_phone","TEXT · NULL"),
        ("return_date","TEXT · NULL"),("return_time","TEXT · NULL")],MINT)
    table(60,650,360,"sessions",[("token_hash","TEXT · PK"),("phone","TEXT"),("expires","INTEGER")])
    table(650,650,400,"auth_attempts",[("phone","TEXT"),("ip","TEXT"),("created","INTEGER")],GOLD)
    table(1220,730,520,"support_tickets",[("code","TEXT · PK"),("created","INTEGER"),
        ("question","TEXT"),("reply","TEXT"),("ip_hash","TEXT")],GOLD)
    c.text((535,188), "phone", 15, fill=BLUE)
    c.text((1135,188), "user_phone", 15, fill=BLUE)
    c.text((260,480), "phone", 15, fill=BLUE, anchor="lm")
    c.text((60,990), "Пунктир — связь в коде по phone / user_phone. В SQLite внешние ключи не объявлены.", 19, fill=MUTED, anchor="lm")
    c.text((60,1025), "auth_attempts и support_tickets могут существовать без аккаунта. Подробные поля и индексы описаны в database.md.", 18, fill=MUTED, anchor="lm")
    c.save("ERD.png")


def usecase():
    c = Canvas(1600, 1040, "FreshClean · Use Case", "Варианты использования сайта клиентом и оператором")
    c.rect((230,120,1370,970), WHITE, LINE, 18)
    c.text((800,150), "Система FreshClean", 22, bold=True)
    def actor(x,y,label):
        c.ellipse((x-17,y-49,x+17,y-15), WHITE, INK)
        c.line([(x,y-15),(x,y+34),(x-25,y+66)], INK, 3)
        c.line([(x,y+34),(x+25,y+66)], INK, 3)
        c.line([(x-30,y+1),(x+30,y+1)], INK, 3)
        c.text((x,y+90),label,20,bold=True)
    actor(105,480,"Клиент")
    actor(1495,480,"Оператор")
    left = ["Регистрация, вход и выход","Редактировать профиль и адреса","Рассчитать стоимость","Оформить заказ и выбрать доставку",
            "Посмотреть статус заказа","Задать вопрос и прочитать ответ"]
    right = ["Посмотреть заказы","Изменить статус заказа","Прочитать обращения","Ответить на обращение"]
    for i, label in enumerate(left):
        y = 225+i*125
        c.line([(135,480),(200,480),(200,y),(350,y)], MUTED, 2)
        c.ellipse((350,y-38,785,y+38), PALE, BLUE)
        c.text((567,y), label, 19, bold=True)
    for i, label in enumerate(right):
        y = 280+i*165
        c.line([(1465,480),(1400,480),(1400,y),(1280,y)], MUTED, 2)
        c.ellipse((840,y-38,1280,y+38), MINT, "#33866d")
        c.text((1060,y), label, 20, bold=True)
    c.text((800,1008), "Линии показывают доступные действия. Оператор входит в отдельную панель.", 18, fill=MUTED)
    c.save("UseCase.png")


def bpmn():
    c = Canvas(2520, 1150, "FreshClean · BPMN", "Заказ и обратная доставка · упрощённая схема с дорожками участников")
    lanes = [(120,350,PALE,"Клиент"),(350,580,WHITE,"Сайт"),
             (580,810,MINT,"Оператор"),(810,1040,GOLD,"Курьер")]
    for y0,y1,color,label in lanes:
        c.rect((45,y0,2475,y1),color,LINE,0,1)
        c.rect((45,y0,185,y1),"#dce7f5",LINE,0,1)
        c.text((115,(y0+y1)/2),label,20,bold=True)

    def task(x,y,label):
        c.rect((x-75,y-36,x+75,y+36),WHITE,BLUE,13)
        c.text((x,y),label,17,bold=True)

    def event(x,y,end=False):
        c.ellipse((x-18,y-18,x+18,y+18),WHITE,"#a94545" if end else BLUE,4 if end else 2)

    def flow(points):
        c.line(points,MUTED,2,arrow=True)

    event(210,235)
    task(350,235,"Выбрать вещи\nи адрес")
    task(540,235,"Выбрать даты\nи время")
    task(730,235,"Подтвердить\nзаказ")
    task(910,465,"Проверить\nданные")
    c.d.polygon([c.coords(p) for p in [(1060,431),(1094,465),(1060,499),(1026,465)]],fill=GOLD,outline=BLUE)
    c.text((1060,465),"×",25,bold=True)
    c.text((1060,521),"Данные верны?",16,fill=MUTED)
    task(1215,465,"Сохранить\nзаказ")
    task(1365,695,"Назначить\nкурьера")
    task(1530,925,"Забрать\nвещи")
    task(1690,695,"Отметить\nначало чистки")
    task(1850,695,"Отметить\nготовность")
    task(2020,925,"Доставить\nвещи")
    task(2170,695,"Отметить\nдоставку")
    task(2330,465,"Сохранить\nстатус")
    task(2330,235,"Посмотреть\nстатус")
    event(2450,235,True)

    flow([(228,235),(275,235)])
    flow([(425,235),(465,235)])
    flow([(615,235),(655,235)])
    flow([(805,235),(820,235),(820,465),(835,465)])
    flow([(985,465),(1026,465)])
    flow([(1094,465),(1140,465)])
    flow([(1215,501),(1215,695),(1290,695)])
    flow([(1440,695),(1450,695),(1450,925),(1455,925)])
    flow([(1605,925),(1610,925),(1610,695),(1615,695)])
    flow([(1765,695),(1775,695)])
    flow([(1925,695),(1935,695),(1935,925),(1945,925)])
    flow([(2095,925),(2170,925),(2170,731)])
    flow([(2245,695),(2250,695),(2250,465),(2255,465)])
    flow([(2330,429),(2330,271)])
    flow([(2405,235),(2432,235)])
    c.line([(1060,431),(1060,320),(540,320),(540,271)],BLUE,2,arrow=True,dashed=True)
    c.text((805,307),"Нет · исправить данные",16,fill=BLUE)
    c.text((1117,446),"Да",15,fill=BLUE)
    c.text((48,1090),"Предусловие · клиент вошёл и заполнил профиль. Оператор обновляет статус вручную. Чистка выполняется между отметками оператора.",18,fill=MUTED,anchor="lm")
    c.save("BPMN.png")


if __name__ == "__main__":
    erd()
    usecase()
    bpmn()
