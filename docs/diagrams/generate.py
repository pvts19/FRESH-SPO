"""Generate FreshClean design diagrams as SVG and PNG. Requires Pillow."""
from functools import lru_cache
from html import escape
from math import atan2, cos, sin, hypot
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent
SCALE = 2
INK = "#172b45"
MUTED = "#50647c"
BORDER = "#c8d4e2"
PAPER = "#ffffff"
BACK = "#f4f7fb"
BLUE = "#285da8"
BLUE_BG = "#e8f0fd"
GREEN = "#22765e"
GREEN_BG = "#e5f4ed"
AMBER = "#986315"
AMBER_BG = "#fff2d9"
VIOLET = "#655394"
VIOLET_BG = "#f0ebfb"


@lru_cache(maxsize=64)
def font(size, bold=False):
    paths = [
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "Arial Bold.ttf" if bold else "Arial.ttf",
    ]
    for path in paths:
        try:
            return ImageFont.truetype(path, size * SCALE)
        except OSError:
            pass
    raise RuntimeError("Install Arial or DejaVu Sans")


class Diagram:
    def __init__(self, width, height, title, subtitle):
        self.image = Image.new("RGB", (width * SCALE, height * SCALE), BACK)
        self.draw = ImageDraw.Draw(self.image)
        self.svg = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img">',
            f'<title>{escape(title)}</title><rect width="100%" height="100%" fill="{BACK}"/>',
        ]
        self.text(44, 44, title, 34, bold=True, anchor="start")
        self.text(45, 80, subtitle, 19, MUTED, anchor="start")

    @staticmethod
    def box(coords):
        return tuple(round(v * SCALE) for v in coords)

    def rect(self, x, y, w, h, fill=PAPER, stroke=BORDER, radius=0, width=1):
        self.draw.rounded_rectangle(self.box((x, y, x+w, y+h)), radius=radius*SCALE,
                                    fill=fill, outline=stroke, width=width*SCALE)
        self.svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>')

    def ellipse(self, x, y, w, h, fill=PAPER, stroke=BLUE, width=2):
        self.draw.ellipse(self.box((x, y, x+w, y+h)), fill=fill, outline=stroke, width=width*SCALE)
        self.svg.append(f'<ellipse cx="{x+w/2}" cy="{y+h/2}" rx="{w/2}" ry="{h/2}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>')

    def polygon(self, points, fill, stroke=BLUE, width=2):
        self.draw.polygon([self.box(p) for p in points], fill=fill, outline=stroke, width=width*SCALE)
        p = " ".join(f"{x},{y}" for x, y in points)
        self.svg.append(f'<polygon points="{p}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>')

    def line(self, points, color=MUTED, width=2, arrow=False, dash=False):
        for (x1,y1),(x2,y2) in zip(points, points[1:]):
            if dash:
                length = hypot(x2-x1, y2-y1)
                if length:
                    for start in range(0, int(length), 12):
                        end = min(start+7, length)
                        a = (x1+(x2-x1)*start/length, y1+(y2-y1)*start/length)
                        b = (x1+(x2-x1)*end/length, y1+(y2-y1)*end/length)
                        self.draw.line([self.box(a), self.box(b)], fill=color, width=width*SCALE)
            else:
                self.draw.line([self.box((x1,y1)), self.box((x2,y2))], fill=color, width=width*SCALE)
        p = " ".join(f"{x},{y}" for x,y in points)
        dashed = ' stroke-dasharray="7 5"' if dash else ""
        self.svg.append(f'<polyline points="{p}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linejoin="round"{dashed}/>')
        if arrow:
            (ax,ay),(bx,by) = points[-2:]
            angle = atan2(by-ay, bx-ax)
            head = [(bx,by),(bx-11*cos(angle-.46),by-11*sin(angle-.46)),
                    (bx-11*cos(angle+.46),by-11*sin(angle+.46))]
            self.draw.polygon([self.box(p) for p in head], fill=color)
            p = " ".join(f"{x:.2f},{y:.2f}" for x,y in head)
            self.svg.append(f'<polygon points="{p}" fill="{color}"/>')

    def text(self, x, y, value, size=20, color=INK, bold=False, anchor="middle"):
        lines = str(value).split("\n")
        step = size * 1.28
        for i, line in enumerate(lines):
            cy = y + (i-(len(lines)-1)/2)*step
            pil_anchor = {"middle":"mm", "start":"lm", "end":"rm"}[anchor]
            self.draw.text(self.box((x,cy)), line, font=font(size,bold), fill=color, anchor=pil_anchor)
            weight = ' font-weight="700"' if bold else ""
            self.svg.append(f'<text x="{x}" y="{cy+size*.35:.2f}" text-anchor="{anchor}" font-family="Arial, DejaVu Sans, sans-serif" font-size="{size}" fill="{color}"{weight}>{escape(line)}</text>')

    def save(self, name):
        (OUT / f"{name}.svg").write_text("\n".join(self.svg) + "\n</svg>\n", encoding="utf-8")
        self.image.save(OUT / f"{name}.png", optimize=True)


def use_case():
    d = Diagram(1480, 1050, "FreshClean — варианты использования",
                "Действия клиента и оператора в пределах системы")
    d.rect(245, 125, 990, 850, PAPER, BORDER, 14, 2)
    d.text(740, 152, "Система FreshClean", 22, bold=True)

    def actor(x, y, label):
        d.ellipse(x-19, y-60, 38, 38, PAPER, INK, 2)
        d.line([(x,y-22),(x,y+32),(x-28,y+70)], INK, 3)
        d.line([(x,y+32),(x+28,y+70)], INK, 3)
        d.line([(x-32,y),(x+32,y)], INK, 3)
        d.text(x, y+98, label, 21, bold=True)

    client = [
        "Зарегистрироваться", "Войти в аккаунт", "Выйти из аккаунта",
        "Управлять профилем и адресами", "Рассчитать стоимость",
        "Оформить заказ и выбрать доставку", "Просмотреть свои заказы",
        "Отправить обращение", "Прочитать ответ по коду",
    ]
    operator = ["Войти в панель", "Просмотреть заказы", "Изменить статус заказа",
                "Просмотреть обращения", "Ответить на обращение"]
    # Associations have no arrowheads in a UML use case diagram.
    for i in range(len(client)):
        y = 205 + i*85
        d.line([(162,540),(307,y)], MUTED, 1)
    for i in range(len(operator)):
        y = 265 + i*155
        d.line([(1318,540),(1173,y)], MUTED, 1)
    for i, label in enumerate(client):
        y = 205 + i*85
        d.ellipse(307,y-31,410,62,BLUE_BG,BLUE,2)
        d.text(512,y,label,18,bold=True)
    for i, label in enumerate(operator):
        y = 265 + i*155
        d.ellipse(763,y-31,410,62,GREEN_BG,GREEN,2)
        d.text(968,y,label,18,bold=True)
    actor(130,540,"Клиент")
    actor(1350,540,"Оператор")
    d.text(45,1010,"Линии связывают участников с доступными им действиями.",17,MUTED,anchor="start")
    d.save("UseCase")


def erd():
    d = Diagram(1700, 1160, "FreshClean — схема базы данных",
                "Таблицы SQLite, типы полей и логические связи по номеру телефона")

    # Card positions and field rows follow docs/schema.sql.
    cards = {
        "credentials": (640,145,400,[("phone","TEXT","PK"),("password_hash","TEXT","")],BLUE_BG),
        "profiles": (55,395,425,[("phone","TEXT","PK"),("name","TEXT",""),("email","TEXT",""),
                                  ("addresses","TEXT · JSON","")],GREEN_BG),
        "sessions": (640,430,400,[("token_hash","TEXT","PK"),("phone","TEXT",""),
                                    ("expires","INTEGER","")],BLUE_BG),
        "orders": (1190,390,455,[("code","TEXT","PK"),("created","TEXT",""),("name","TEXT",""),
            ("phone","TEXT",""),("address","TEXT",""),("pickup_date","TEXT",""),("slot","TEXT",""),
            ("items","TEXT · JSON",""),("total","INTEGER",""),("status","INTEGER","= 0"),
            ("user_phone","TEXT","NULL"),("return_date","TEXT","NULL"),("return_time","TEXT","NULL")],GREEN_BG),
        "auth_attempts": (55,760,425,[("phone","TEXT",""),("ip","TEXT",""),("created","INTEGER","")],AMBER_BG),
        "support_tickets": (640,760,400,[("code","TEXT","PK"),("created","INTEGER",""),
            ("question","TEXT",""),("reply","TEXT","= ''"),("ip_hash","TEXT","")],AMBER_BG),
    }
    # Logical links run through the gutters. The database declares no foreign keys.
    d.line([(640,230),(560,230),(560,480),(480,480)],BLUE,2,dash=True)
    d.line([(560,480),(560,549),(640,549)],BLUE,2,dash=True)
    d.line([(1040,230),(1125,230),(1125,815),(1190,815)],BLUE,2,dash=True)
    for x,y,label in [(600,211,"1"),(520,460,"0..1"),(600,529,"0..*"),
                       (1080,211,"1"),(1158,795,"0..*")]:
        d.text(x,y,label,16,BLUE,bold=True)

    def card(name, spec):
        x,y,w,fields,tint = spec
        h = 70 + 34*len(fields)
        d.rect(x,y,w,h,PAPER,BORDER,8,2)
        d.rect(x,y,w,38,tint,BORDER,8,1)
        d.text(x+14,y+19,name,21,bold=True,anchor="start")
        d.text(x+14,y+54,"Поле",15,MUTED,bold=True,anchor="start")
        d.text(x+w*.58,y+54,"Тип",15,MUTED,bold=True,anchor="start")
        d.text(x+w-13,y+54,"Ключ / условие",15,MUTED,bold=True,anchor="end")
        for i,(field,kind,flag) in enumerate(fields):
            yy = y+70+i*34
            d.line([(x+1,yy),(x+w-1,yy)],BORDER,1)
            d.text(x+14,yy+17,field,17,bold=flag=="PK",anchor="start")
            d.text(x+w*.58,yy+17,kind,15,MUTED,anchor="start")
            if flag:
                d.text(x+w-13,yy+17,flag,15,BLUE if flag=="PK" else MUTED,
                       bold=flag=="PK",anchor="end")
    for name,spec in cards.items():
        card(name,spec)
    d.rect(55,1030,1590,92,PAPER,BORDER,10)
    d.line([(77,1056),(132,1056)],BLUE,2,dash=True)
    d.text(146,1056,"Логическая связь, без SQL FOREIGN KEY",17,MUTED,anchor="start")
    d.text(77,1091,"PK — первичный ключ. NULL — поле допускает отсутствие значения. 0..* — любое число записей.",
           17,MUTED,anchor="start")
    d.save("ERD")


def bpmn():
    d = Diagram(1720, 1650, "FreshClean — процесс заказа и возврата",
                "Упрощённая BPMN-схема с дорожками участников и компонентов")

    def lane(y, h, name, tint):
        d.rect(45,y,1630,h,tint,BORDER,0,1)
        d.rect(45,y,155,h,"#e0e9f4",BORDER,0,1)
        d.text(122,y+h/2,name,19,bold=True)

    def task(x,y,label,w=160,tint=PAPER,stroke=BLUE):
        d.rect(x-w/2,y-33,w,66,tint,stroke,10,2)
        d.text(x,y,label,17,bold=True)

    def event(x,y,label="",end=False):
        d.ellipse(x-19,y-19,38,38,PAPER,GREEN if not end else BLUE,3 if end else 2)
        if label:
            d.text(x,y,label,17,BLUE,bold=True)

    def flow(*pts):
        d.line(list(pts),MUTED,2,arrow=True)

    d.text(45,127,"01   Оформление заказа",23,bold=True,anchor="start")
    for y,name,tint in [(155,"Клиент",BLUE_BG),(295,"Веб-интерфейс",PAPER),
                         (435,"Сервер",AMBER_BG),(575,"SQLite",VIOLET_BG)]:
        lane(y,140,name,tint)
    # Main sequence and the validation error branch.
    flow((256,225),(265,225))
    flow((425,225),(440,225))
    flow((600,225),(620,225))
    flow((780,225),(800,225),(800,365),(805,365))
    flow((885,398),(885,505),(965,505))
    flow((1125,505),(1164,505))
    flow((1190,531),(1190,645),(1265,645))
    flow((1425,645),(1480,645),(1480,538))
    flow((1480,472),(1480,398))
    flow((1480,332),(1480,258))
    flow((1560,225),(1636,225))
    d.line([(1190,479),(1190,427),(1120,427),(1120,398)],BLUE,2,arrow=True)
    d.line([(1040,365),(1020,365),(1020,170),(345,170),(345,192)],BLUE,2,arrow=True)
    d.text(880,185,"Исправить данные",15,BLUE)
    event(237,225)
    task(345,225,"Выбрать вещи\nи адрес")
    task(520,225,"Выбрать даты\nи время")
    task(700,225,"Подтвердить\nзаказ")
    task(885,365,"Отправить\nзапрос")
    task(1120,365,"Показать\nошибку")
    task(1045,505,"Проверить\nданные")
    d.polygon([(1190,479),(1216,505),(1190,531),(1164,505)],AMBER_BG,AMBER,2)
    d.text(1190,505,"×",21,AMBER,bold=True)
    d.text(1230,489,"Верно?",15,AMBER,anchor="start")
    d.text(1205,565,"Да",15,BLUE,anchor="start")
    d.text(1155,444,"Нет",15,BLUE,anchor="end")
    task(1345,645,"Записать\nзаказ",tint=VIOLET_BG,stroke=VIOLET)
    task(1480,505,"Вернуть код\nи сумму")
    task(1480,365,"Показать\nподтверждение")
    task(1480,225,"Получить\nкод заказа")
    event(1655,225,"A",True)

    d.text(45,773,"02   Выполнение и обратная доставка",23,bold=True,anchor="start")
    for y,name,tint in [(800,"Оператор",GREEN_BG),(940,"Курьер",BLUE_BG),
                         (1080,"Химчистка",PAPER),(1220,"Сервер",AMBER_BG),
                         (1360,"SQLite",VIOLET_BG)]:
        lane(y,140,name,tint)
    # A continues the order created in the first part.
    flow((256,870),(265,870))
    flow((350,903),(350,1010),(445,1010))
    flow((605,1010),(610,1010),(610,870),(620,870))
    flow((700,903),(700,1150),(780,1150))
    flow((930,1150),(935,1150),(935,870),(940,870))
    flow((1030,903),(1030,1010),(1120,1010))
    flow((1280,1010),(1285,1010),(1285,870),(1295,870))
    flow((1370,903),(1370,1290),(1440,1290))
    flow((1515,1323),(1515,1397))
    flow((1590,1430),(1650,1430),(1650,1309))
    event(237,870,"A")
    task(350,870,"Принять заказ,\nназначить курьера",170,GREEN_BG,GREEN)
    task(525,1010,"Забрать\nвещи")
    task(700,870,"Отметить\n«В чистке»",160,GREEN_BG,GREEN)
    task(855,1150,"Почистить\nвещи",150,PAPER,GREEN)
    task(1030,870,"Отметить\n«Готов к доставке»",180,GREEN_BG,GREEN)
    task(1200,1010,"Вернуть\nвещи")
    task(1370,870,"Отметить\n«Доставлен»",150,GREEN_BG,GREEN)
    task(1515,1290,"Проверить\nстатус",150)
    task(1515,1430,"Сохранить\nстатус",150,VIOLET_BG,VIOLET)
    event(1650,1290,"",True)
    d.text(45,1550,"A — продолжение заказа. Каждое изменение статуса проходит через сервер и сохраняется в SQLite.",
           17,MUTED,anchor="start")
    d.text(45,1585,"Перед заказом клиент входит и заполняет профиль. Чистка и перевозка выполняются вне сайта.",
           17,MUTED,anchor="start")
    d.save("BPMN")


if __name__ == "__main__":
    use_case()
    erd()
    bpmn()
