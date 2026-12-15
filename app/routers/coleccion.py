import re
import os, shutil, uuid
from urllib.parse import urlencode
from typing import Optional
from ..templates_config import templates
from fastapi import APIRouter, Depends, Request, Form, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy import or_, func
from ..cambio import a_usd, tasa
from ..database import get_db
from ..models.coin import Coin, CustomOption
from ..models.serie import Serie, SerieVariante
from ..auth import get_current_user, get_current_user_optional
from ..paises import COUNTRY_INFO, CONTINENTS
from .. import denominaciones as D

router = APIRouter(prefix="/coleccion", tags=["coleccion"])

from ..imagenes import save_upload as _save_upload
from ..museo_contenido import RAREZAS as RAREZAS_MUSEO

CONDITIONS = [
    ("Circuladas", [
        "1 – Poor → Muy mala conservación (casi ilegible, desgaste extremo)",
        "2 – Fair → Regular (muy desgastada, diseño apenas reconocible)",
        "3 – About Good → Casi buena (contornos visibles, mucho desgaste)",
        "4 – Good → Buena (diseño principal visible, fuerte desgaste)",
        "6 – Very Good → Muy buena (detalles importantes aún claros)",
        "8 – Fine → Fina (desgaste medio, buen nivel de detalle)",
        "12 – Very Fine → Muy fina (desgaste leve, detalles completos en su mayoría)",
        "20 – Extremely Fine → Extremadamente fina (desgaste mínimo, casi todos los detalles visibles)",
    ]),
    ("Sin circular", [
        "40 – About Uncirculated → Casi sin circular (leve desgaste por manejo)",
        "50 – BU (Brilliant Uncirculated) → Sin circular brillante (sin desgaste de circulación, conserva brillo de ceca, puede tener pequeñas marcas de contacto)",
        "60 – Uncirculated → Sin circular (sin desgaste, acuñación intacta)",
        "63 – Choice Uncirculated → Sin circular selecta (excelente estado, mínimos defectos)",
        "65 – Gem Uncirculated → Gema sin circular (estado superior, casi perfecta)",
        "67 – Superb Gem → Gema superb (calidad excepcional, casi perfecta incluso bajo lupa)",
        "70 – Perfect Proof / Mint State → Perfecta (sin defectos visibles, máxima calidad)",
    ]),
]

ASSAYER_GROUPS = [
    ("Potosí", [
        "JM — Juan Palomo y Sierra; Diego Miguel López (1827-1829)",
        "J — Juan Palomo y Sierra (1830)",
        "JF — Juan Palomo y Sierra; Francisco José de Matos (1830-1831)",
        "JL — Juan Palomo y Sierra; Luis de Aguilar (1830-1852)",
        "L — Luis de Aguilar (1833)",
        "LM — Luis de Aguilar; Diego Miguel López (1833-1855)",
        "LR — Luis de Aguilar; Rafael Mariano Bustillos (1839-1844)",
        "R — Rafael Mariano Bustillos (1844-1847)",
        "M — Manuel Berrios (1848-1855)",
        "R — Manuel Telésforo Ramírez (1848)",
        "M — Fortunato Eguivar; Manuel Berrios (1848-1852)",
        "FR — Fortunato Eguivar; Manuel Telésforo Ramírez (1851)",
        "FP — Fortunato Eguivar; Pedro Zambrana (1852-1857)",
        "MF — Manuel Berrios; Fortunato Eguivar (1851-1855)",
        "MJ — Manuel Berrios; Joaquín Zenobraín (1852-1856)",
        "FS — Fortunato Eguivar; 2do ensayador desconocido (1855-1856)",
        "FJ — Fortunato Eguivar; Joaquín Zenobraín (1856-1862)",
        "FP — Fortunato Eguivar; Pedro Zambrana (1862-1871)",
        "FE — Fortunato Eguivar (1867-1890)",
        "ER — Fortunato Eguivar; Manuel Telésforo Ramírez (1870-1872)",
        "EF — Fortunato Eguivar (1871)",
        "CB — Carlos Bogen (1890-1893)",
        "ES — Edmundo Sleverlink (1894-1897)",
        "CB — Carlos Bogen (1896-1899)",
        "MM — Mariano Mattos (1898-1908)",
        "AB — Arturo Berrios (1905-1906)",
    ]),
    ("Oruro", [
        "JM — Joaquín Zenobraín; Manuel Berrios (1849)",
    ]),
    ("La Paz", [
        "J — Joaquín Zenobraín (1853)",
        "F — Fortunato Eguivar (1854-1855)",
        "P — Pedro Zambrana (1855-1859)",
    ]),
    ("La Plata", [
        "J — Joaquín Zenobraín (1853)",
    ]),
    ("La Paz-Potosí", [
        "CT — Clemente Torretti (1868; 1870)",
    ]),
]

ASSAYERS = [a for _, items in ASSAYER_GROUPS for a in items]

MATERIAL_GROUPS = [
    ("Metales puros", [
        "Plata", "Electro", "Platino", "Paladio", "Cobre", "Bronce", "Latón",
        "Níquel", "Aluminio", "Zinc", "Hierro", "Acero", "Acero inoxidable",
        "Estaño", "Plomo", "Titanio", "Magnesio", "Cobalto",
    ]),
    ("Aleaciones de dos metales", [
        "Oro y cobre", "Oro y plata", "Plata y cobre", "Plata y níquel",
        "Cobre y níquel", "Cobre y zinc", "Cobre y aluminio",
        "Níquel y latón", "Bronce de aluminio",
    ]),
    ("Aleaciones históricas", [
        "Billón", "Vellón", "Potín",
    ]),
    ("Aleaciones especiales", [
        "Cuproníquel", "Nordic Gold", "Alpaca", "Metal blanco",
    ]),
    ("Acero tratado", [
        "Acero niquelado", "Acero cobrizado", "Acero latonado", "Acero zincado",
    ]),
    ("Compuestas", [
        "Bimetálica", "Trimetálica",
    ]),
]

MATERIALS = [m for _, items in MATERIAL_GROUPS for m in items]

CATEGORY_GROUPS = [
    ("Tipo de emisión", [
        "Circulación", "Conmemorativa", "Coleccionista", "Bullion", "Inversión",
        "No circulada", "Proof", "BU", "Prooflike",
    ]),
    ("Período histórico", [
        "Colonial", "Virreinal", "Republicana", "Imperial", "Monárquica",
        "Moderna", "Contemporánea", "Antigua", "Medieval",
    ]),
    ("Composición especial", [
        "Bimetálica", "Trimetálica", "Colorizada",
    ]),
    ("Sustitutos monetarios", [
        "Token", "Ficha", "Jetón", "Vale", "Moneda local", "Dinero privado",
    ]),
    ("Medallas", [
        "Medalla", "Medalla religiosa", "Medalla militar", "Medalla deportiva",
    ]),
    ("Errores y variedades", [
        "Error", "Error de acuñación", "Error de cospel", "Error de troquel",
        "Error de centrado", "Doble acuñación", "Doble troquel",
        "Troquel roto", "Troquel desplazado", "Sobrefecha",
    ]),
    ("Marcas adicionales", [
        "Resello", "Contramarca", "Contramarcada",
    ]),
    ("Técnica de acuñación", [
        "Macuquina", "A martillo", "Mecanizada",
    ]),
    ("Patrones y pruebas", [
        "Patrón", "Pattern", "Prueba", "Ensayo", "Trial", "Experimental",
        "Prototipo", "Proyecto no emitido", "No emitida",
    ]),
    ("Acabado especial", [
        "UNC", "Brilliant Uncirculated", "Reverse Proof", "Matte Proof",
        "Specimen", "SMS", "Special Mint Set", "Antique Finish",
        "High Relief", "Ultra High Relief", "Low Relief",
    ]),
    ("Tratamiento superficial", [
        "Dorada", "Plateada", "Chapada", "Bañada en oro", "Bañada en plata",
        "Holográfica", "Con inserto", "Con gema", "Con cristal", "Con esmalte",
    ]),
    ("Forma y estructura", [
        "Multimetálica", "Perforada", "Recortada", "Poligonal", "Cuadrada",
        "Rectangular", "Ovalada", "Escalonada", "Piedfort",
    ]),
    ("Proceso de fabricación", [
        "Sobreacuñación", "Reacuñada", "Regrabada", "Reutilizada",
        "Fundida", "A molino", "A volante", "A prensa",
    ]),
    ("Nivel gubernamental", [
        "Real", "Provincial", "Federal", "Nacional", "Estatal",
        "Municipal", "Local", "Autonómica",
    ]),
    ("Período numismático", [
        "Clásica", "Helenística", "Romana", "Bizantina", "Renacentista",
        "Feudal", "Principesca", "Ducal", "Eclesiástica", "Papal", "Cruzada",
    ]),
    ("Colonialismo", [
        "Colonial española", "Colonial portuguesa", "Colonial británica",
        "Colonial francesa", "Colonial neerlandesa",
    ]),
    ("Emergencia y conflicto", [
        "Ocupación", "Militar", "Campaña militar", "Asedio", "Emergencia",
        "Necesidad", "Guerra", "Posguerra", "Refugiados",
        "Campo de prisioneros", "Campo de concentración", "Gueto",
    ]),
    ("Emisores privados", [
        "Empresa", "Comercial", "Minera", "Ferroviaria", "Transporte",
        "Plantación", "Hacienda", "Cooperativa", "Sindical",
        "Casino", "Juego", "Apuesta",
    ]),
    ("Moneda alternativa", [
        "Voucher", "Bono monetario", "Moneda comunitaria",
        "Moneda alternativa", "Moneda complementaria", "Moneda digital física",
    ]),
    ("Coleccionismo moderno", [
        "Fantasía", "Fantasía numismática", "Réplica", "Copia",
        "Reproducción", "Restrike", "Nueva acuñación", "Reacuñación moderna",
    ]),
    ("Conmemorativas por tema", [
        "Conmemorativa deportiva", "Conmemorativa militar", "Conmemorativa religiosa",
        "Conmemorativa histórica", "Conmemorativa política", "Conmemorativa cultural",
    ]),
    ("Ocasiones especiales", [
        "Aniversario", "Jubileo", "Coronación", "Independencia",
        "Centenario", "Bicentenario", "Milenario", "Inaugural",
    ]),
    ("Propósito especial", [
        "Promocional", "Publicitaria", "Turística", "Educativa",
        "Benéfica", "Caritativa", "Propaganda",
    ]),
    ("Medallas especializadas", [
        "Medalla académica", "Medalla masónica", "Medalla de exposición",
        "Medalla de premio", "Medalla artística",
    ]),
    ("Objetos monetiformes", [
        "Decoración", "Insignia monetiforme",
    ]),
]

CATEGORIES = [c for _, items in CATEGORY_GROUPS for c in items]

CURRENCY_UNITS = [
    "Real", "Escudo", "Peso", "Sol", "Boliviano", "Dólar", "Cent", "Centavo", "Centésimo",
    "Euro", "Franco", "Centime", "Libra", "Pound", "Penny", "Pence", "Farthing", "Halfpenny",
    "Crown", "Shilling", "Guinea", "Sovereign", "Noble", "Angel", "Groat",
    "Florín", "Florin", "Gulden", "Guilder", "Ducat", "Ducado",
    "Thaler", "Taler", "Mark", "Marco", "Pfennig", "Fenig", "Groschen", "Grosz",
    "Kreuzer", "Heller", "Corona", "Krona", "Krone", "Koruna",
    "Rublo", "Kopek", "Denga", "Poltina", "Altyn", "Grivna", "Hryvnia",
    "Zloty", "Forint", "Lei", "Ban", "Lev", "Stotinka",
    "Dinar", "Dirham", "Fils", "Piastre", "Qirsh", "Kurus", "Para", "Akçe",
    "Riyal", "Halala", "Toman", "Rial", "Shekel", "Agora", "Agorot",
    "Rupia", "Rupee", "Paisa", "Anna", "Pice", "Pie", "Mohur", "Fanam", "Pagoda", "Cash",
    "Tael", "Liang", "Mace", "Candareen", "Yuan", "Renminbi", "Jiao", "Fen", "Wen",
    "Yen", "Sen", "Rin", "Mon", "Won", "Jeon", "Mun",
    "Dong", "Hao", "Xu", "Baht", "Satang", "Tical", "Kip", "Att",
    "Ringgit", "Pataca", "Avo", "Riel", "Santeem", "Kyat", "Pyas",
    "Ngultrum", "Chhertum", "Tenge", "Tiyn", "Som", "Tyiyn", "Manat", "Qepik",
    "Lari", "Tetri", "Afghani", "Pul",
    "Sucre", "Balboa", "Quetzal", "Colón", "Córdoba", "Guaraní",
    "Cruzeiro", "Cruzado", "Cruzado Novo", "Real Brasileiro", "Austral",
    "Peso Convertible", "Inti", "Nuevo Sol", "Sol Peruano",
    "Escudo Chileno", "Escudo Portugués", "Peseta",
    "Maravedí", "Blanca", "Cornado", "Ochavo", "Dobla", "Excelente", "Enrique",
    "Reale", "Lira", "Testone", "Scudo",
    "Denario", "Denier", "Livre", "Sou", "Liard", "Écu",
    "Dracma", "Lepton", "Obolo", "Estatero", "Tetradracma", "Didracma",
    "Denarius", "Sestercio", "Dupondio", "As", "Semis", "Quadrans",
    "Aureus", "Solidus", "Follis", "Tremissis", "Bezant", "Hyperpyron",
    "Prutah", "Daric", "Siglos",
    "Sapèque", "Mohar", "Pagode", "Fanon", "Pagoda de Oro", "Mohur de Oro",
    "Trade Dollar", "Straits Dollar", "Peso Fuerte", "Real de a Ocho",
    "Piece of Eight", "Patagón", "Lion Dollar", "Riksdaler", "Speciedaler",
    "Banco", "Mithqal", "Doblón", "Onza", "Escalin", "Stuiver", "Rappen",
    "Ore", "Öre", "Heller Austriaco", "Krajczár", "Pengő",
    "Mil", "Mils", "Fenin", "Fenin Bosnio", "Markka", "Penni",
    "Dalasi", "Butut", "Lempira", "Ariary", "Iraimbilanja",
    "Ouguiya", "Khoums", "Leone", "Cedi", "Pesewa",
    "Naira", "Kobo", "Rand", "Pula", "Thebe", "Metical",
    "Kwacha", "Tambala", "Ngwee",
]

DENOMINATIONS = [
    "1", "2", "3", "4", "5", "6", "8", "10", "12", "15",
    "20", "25", "30", "40", "50", "60", "75", "80",
    "100", "125", "200", "250", "500", "1000", "2000", "5000",
    "10000", "20000", "50000", "100000", "1000000",
    "1/2", "1/4", "1/8", "1/10", "1/12", "1/16", "3/4",
]

# Solo países/territorios que han emitido monedas propias (oficiales o de curso legal).
# Se excluyen territorios ISO que solo usan la moneda de otro país (Guam, Åland, Mayotte...).
COUNTRIES = [
    "Afganistán", "Albania", "Alemania", "Andorra", "Angola", "Anguila",
    "Antigua y Barbuda", "Arabia Saudita", "Argelia", "Argentina",
    "Armenia", "Aruba", "Australia", "Austria", "Azerbaiyán",
    "Bahamas", "Bangladés", "Barbados", "Baréin", "Bélgica", "Belice", "Benín",
    "Bermudas", "Bielorrusia", "Bolivia", "Bosnia y Herzegovina", "Botsuana", "Brasil", "Brunéi", "Bulgaria",
    "Burkina Faso", "Burundi", "Bután",
    "Cabo Verde", "Camboya", "Camerún", "Canadá", "Catar", "Chad", "Chile",
    "China", "Chipre", "Colombia", "Comoras", "Corea del Norte", "Corea del Sur",
    "Costa de Marfil", "Costa Rica", "Croacia", "Cuba", "Curazao",
    "Dinamarca", "Dominica",
    "Ecuador", "Egipto", "El Salvador", "Emiratos Árabes Unidos", "Eritrea",
    "Eslovaquia", "Eslovenia", "España", "Estados Unidos", "Estonia", "Etiopía",
    "Filipinas", "Finlandia", "Fiyi", "Francia",
    "Gabón", "Gambia", "Georgia", "Ghana", "Gibraltar", "Granada", "Grecia",
    "Groenlandia", "Guadalupe", "Guatemala", "Guayana Francesa",
    "Guernsey", "Guinea", "Guinea Ecuatorial", "Guinea-Bisáu", "Guyana",
    "Haití", "Honduras", "Hong Kong", "Hungría",
    "India", "Indonesia", "Irak", "Irán", "Irlanda", "Isla de Man", "Islandia", "Islas Caimán", "Islas Cocos",
    "Islas Cook", "Islas Georgias del Sur y Sandwich del Sur",
    "Islas Malvinas", "Islas Marshall", "Islas Pitcairn", "Islas Salomón", "Islas Turcas y Caicos",
    "Islas Vírgenes Británicas",
    "Israel", "Italia",
    "Jamaica", "Japón", "Jersey", "Jordania",
    "Kazajistán", "Kenia", "Kirguistán", "Kiribati", "Kuwait",
    "Laos", "Lesoto", "Letonia", "Líbano", "Liberia", "Libia", "Liechtenstein",
    "Lituania", "Luxemburgo",
    "Macao", "Macedonia", "Madagascar", "Malasia", "Malaui", "Maldivas", "Malí",
    "Malta", "Marruecos", "Martinica", "Mauricio", "Mauritania", "México", "Micronesia", "Moldavia", "Mónaco", "Mongolia", "Montenegro",
    "Montserrat", "Mozambique", "Myanmar",
    "Namibia", "Nauru", "Nepal", "Nicaragua", "Níger", "Nigeria", "Niue",
    "Noruega", "Nueva Caledonia", "Nueva Zelanda",
    "Omán",
    "Países Bajos", "Pakistán", "Palaos", "Palestina", "Panamá",
    "Papúa Nueva Guinea", "Paraguay", "Perú", "Polinesia Francesa", "Polonia",
    "Portugal", "Puerto Rico",
    "Reino Unido", "República Árabe Saharaui Democrática", "República Centroafricana",
    "República Checa", "República del Congo", "República Democrática del Congo",
    "República Dominicana", "Reunión", "Ruanda", "Rumania", "Rusia",
    "Samoa", "San Cristóbal y Nieves",
    "San Marino", "San Pedro y Miquelón",
    "San Vicente y las Granadinas", "Santa Elena, Ascensión y Tristán de Acuña",
    "Santa Lucía", "Santo Tomé y Príncipe", "Senegal", "Serbia", "Seychelles",
    "Sierra Leona", "Singapur", "Sint Maarten", "Siria", "Somalia", "Sri Lanka",
    "Suazilandia", "Sudáfrica", "Sudán", "Sudán del Sur", "Suecia", "Suiza",
    "Surinam", "Tailandia", "Taiwán (República de China)", "Tanzania", "Tayikistán",
    "Territorio Británico del Océano Índico", "Timor Oriental", "Togo", "Tokelau", "Tonga", "Trinidad y Tobago", "Túnez",
    "Turkmenistán", "Turquía", "Tuvalu",
    "Ucrania", "Uganda", "Uruguay", "Uzbekistán",
    "Vanuatu", "Vaticano, Ciudad del", "Venezuela", "Vietnam",
    "Yemen", "Yibuti",
    "Zambia", "Zimbabue",
]

MINTS_BOLIVIA = [
    "Potosí",
    "Oruro",
    "La Paz",
    "La Paz - Potosí",
]

MINTS_WORLD = [
    "Lima", "México", "Bogotá", "Santiago", "Guatemala", "Santo Domingo",
    "Popayán", "Cuzco", "La Plata",
    "Madrid", "Sevilla", "Segovia", "Barcelona", "Granada", "Valencia",
    "Toledo", "Burgos", "Pamplona", "Zaragoza",
    "París", "Lyon", "Burdeos", "Lille", "Marsella", "Rouen",
    "Londres", "Tower Hill", "Birmingham", "Edimburgo", "Cardiff", "Dublín",
    "Berlín", "Múnich", "Hamburgo", "Dresde", "Stuttgart", "Karlsruhe",
    "Viena", "Praga", "Budapest",
    "Varsovia", "Cracovia",
    "Moscú", "San Petersburgo", "Ekaterimburgo",
    "Helsinki", "Estocolmo", "Oslo", "Copenhague",
    "Ámsterdam", "Utrecht", "Bruselas", "Amberes",
    "Lisboa", "Oporto",
    "Roma", "Milán", "Turín", "Nápoles", "Venecia", "Florencia", "Génova", "Palermo",
    "Atenas", "Constantinopla", "Antioquía", "Alejandría", "Cartago",
    "Nicomedia", "Tesalónica", "Tréveris", "Lugdunum",
    "Filadelfia", "Denver", "San Francisco", "West Point", "Carson City",
    "Nueva Orleans", "Charlotte", "Dahlonega",
    "Ottawa", "Winnipeg",
    "Perth", "Sídney", "Melbourne", "Canberra", "Wellington", "Auckland",
    "Pekín", "Shanghái", "Nankín", "Cantón", "Hong Kong",
    "Tokio", "Osaka", "Kioto", "Seúl", "Pyongyang", "Taipéi",
    "Bangkok", "Manila", "Yakarta", "Singapur",
    "Calcuta", "Mumbai", "Hyderabad", "Lahore", "Karachi", "Colombo",
    "El Cairo", "Pretoria", "Ciudad del Cabo", "Johannesburgo",
    "Casablanca", "Argel", "Túnez", "Addis Abeba",
    "México DF", "Buenos Aires", "Córdoba", "Montevideo", "Asunción",
    "Quito", "Caracas", "La Habana", "San José", "Panamá",
    "Managua", "Tegucigalpa", "Santiago de Chile",
    "Brasilia", "Río de Janeiro", "São Paulo", "Salvador", "Recife",
]


ALL_MINTS = set(MINTS_BOLIVIA) | set(MINTS_WORLD)
ALL_CURRENCY_UNITS = set(CURRENCY_UNITS)


def save_custom_option(db: Session, field_name: str, value: str, predefined: set):
    """Persiste un valor personalizado si no está en la lista predefinida."""
    if not value or value in predefined:
        return
    exists = db.query(CustomOption).filter_by(field_name=field_name, value=value).first()
    if not exists:
        db.add(CustomOption(field_name=field_name, value=value))


def get_custom_options(db: Session, field_name: str) -> list:
    return [
        r.value for r in
        db.query(CustomOption).filter_by(field_name=field_name)
        .order_by(CustomOption.value).all()
    ]


def save_upload(file: UploadFile) -> Optional[str]:
    """Fotos de monedas: WebP de 1200 px como máximo."""
    return _save_upload(file, max_side=1200)


PER_PAGE = 24

# ── Listar / filtrar ─────────────────────────────────────────
# ── Búsqueda de la colección ─────────────────────────────────
_SIN_TILDE = ("áéíóúüàèìòùâêîôû", "aeiouuaeiouaeiou")
_CAMPOS_BUSQUEDA = (Coin.name, Coin.denomination, Coin.currency_unit, Coin.mint, Coin.country,
                    Coin.material, Coin.assayer, Coin.category, Coin.description)


def _frase_denominacion(ws: list[str]) -> tuple[str, list[str]]:
    """Si la búsqueda trae "8 soles" o "medio sol", devuelve su clave y el resto
    de las palabras: así "2 soles" no encuentra "1/2 sol" ni cualquier cosa con un 2."""
    for i in range(len(ws) - 1):
        v = D.valor(ws[i])
        if not v or (v.isdigit() and 1500 <= int(v) <= 2100):   # "1830 sol" es un año
            continue
        for n in (2, 1):   # "1 peso boliviano" antes que "1 peso"
            if i + n < len(ws):
                texto = " ".join(ws[i + 1:i + 1 + n])
                u = D.unidad(texto) if n == 2 else D.unidad(D.raiz(texto))
                if u and (n == 1 or u == "Peso boliviano"):
                    return D.clave(v, u), ws[:i] + ws[i + 1 + n:]
    return "", ws


def _filtro_palabra(w: str):
    """Cada palabra tiene que aparecer en algún campo (principio de palabra, sin
    tildes, singular o plural). Los números van enteros: "8" no encuentra "1834"."""
    def num(n):
        return r"(^|[^0-9/])" + re.escape(n) + r"($|[^0-9/])"
    alts = []
    if re.fullmatch(r"[0-9][0-9/.]*", w):
        alts.append(num(w))
    else:
        r = D.raiz(w)
        alts += [r"\m" + re.escape(r), r"\m" + re.escape(w)]
        if w in D.NUMEROS:
            alts.append(num(D.NUMEROS[w]))
    patron = "(" + "|".join(dict.fromkeys(alts)) + ")"
    conds = [func.translate(func.lower(col), *_SIN_TILDE).op("~")(patron) for col in _CAMPOS_BUSQUEDA]
    if w.isdigit() and len(w) <= 4:
        conds.append(Coin.year == int(w))
    return or_(*conds)


@router.get("", response_class=HTMLResponse)
async def coleccion(
    request: Request,
    q: str = "",
    categoria: str = "",
    pais: str = "Bolivia",
    material: str = "",
    denominacion: str = "",
    anio_desde: str = "",
    anio_hasta: str = "",
    orden: str = "reciente",
    pagina: int = 1,
    db: Session = Depends(get_db),
):
    user = get_current_user(request, db)

    query = db.query(Coin).filter(Coin.user_id == user.id)

    # Denominación de cada moneda (de sus campos o del nombre). Las opciones del
    # select salen solo de lo que hay en el país elegido, con cuántas piezas.
    piezas = (db.query(Coin.id, Coin.name, Coin.denomination, Coin.currency_unit, Coin.country, Coin.quantity)
              .filter(Coin.user_id == user.id).all())
    claves, pares = {}, []
    for c in piezas:
        v, u = D.de_moneda(c)
        claves[c.id] = D.clave(v, u)
        if u and (not pais or c.country == pais):
            pares.append((v, u, 1))
    denominaciones = D.opciones(pares)

    ws = D.palabras(q)
    frase, ws = _frase_denominacion(ws)
    for w in ws:
        query = query.filter(_filtro_palabra(w))
    for f in (frase, denominacion.strip()):
        if f:
            query = query.filter(Coin.id.in_([i for i, k in claves.items() if k and D.coincide(k, f)] or [0]))

    if categoria:
        query = query.filter(Coin.category == categoria)
    if pais:
        query = query.filter(Coin.country == pais)
    if material:
        query = query.filter(Coin.material == material)
    if anio_desde.isdigit():
        query = query.filter(Coin.year >= int(anio_desde))
    if anio_hasta.isdigit():
        query = query.filter(Coin.year <= int(anio_hasta))

    if orden == "nombre":
        query = query.order_by(Coin.name)
    elif orden == "anio_asc":
        query = query.order_by(Coin.year.asc().nullslast())
    elif orden == "anio_desc":
        query = query.order_by(Coin.year.desc().nullslast())
    elif orden == "valor":
        query = query.order_by(Coin.estimated_value.desc().nullslast())
    else:
        query = query.order_by(Coin.created_at.desc())

    has_filters = any([q.strip(), categoria, pais, material, denominacion, anio_desde.isdigit(), anio_hasta.isdigit()])
    total_col = db.query(func.count(Coin.id)).filter(Coin.user_id == user.id).scalar()
    total_filtrado = query.count() if has_filters else total_col
    pagina = max(1, pagina)
    total_paginas = max(1, -(-total_filtrado // PER_PAGE))
    pagina = min(pagina, total_paginas)
    coins = query.offset((pagina - 1) * PER_PAGE).limit(PER_PAGE).all()

    filters = {
        "q": q, "categoria": categoria, "pais": pais,
        "material": material, "denominacion": denominacion, "anio_desde": anio_desde,
        "anio_hasta": anio_hasta, "orden": orden,
    }

    flat_categories = [c for _, items in CATEGORY_GROUPS for c in items]

    # Resumen de toda la colección (sin filtros) para la cabecera.
    valor_total, n_paises = db.query(
        func.coalesce(func.sum(Coin.estimated_value * Coin.quantity), 0),
        func.count(func.distinct(Coin.country)),
    ).filter(Coin.user_id == user.id).one()

    return templates.TemplateResponse(request, "coleccion/lista.html", {
        "valor_total": float(valor_total or 0),
        "n_paises": n_paises,
        "user": user,
        "coins": coins,
        "total": total_col,
        "total_filtrado": total_filtrado,
        "pagina": pagina,
        "total_paginas": total_paginas,
        "filters": filters,
        "countries": COUNTRIES,
        "categories": flat_categories,
        "materials": MATERIALS,
        "denominaciones": denominaciones,
        # "Todos los países" es pais="" y tiene que viajar, si no vuelve Bolivia.
        "filters_qs": urlencode({k: v for k, v in filters.items() if v or k == "pais"}),
        "denominacion_nombre": D.nombre_filtro(denominacion, denominaciones),
    })


# ── Estadísticas ─────────────────────────────────────────────
@router.get("/estadisticas", response_class=HTMLResponse)
async def estadisticas(request: Request, tipo: str = "", db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    tipo_filter = tipo if tipo in ("moneda", "billete") else None

    def base():
        q = db.query(Coin).filter(Coin.user_id == user.id)
        if tipo_filter:
            q = q.filter(Coin.tipo == tipo_filter)
        return q

    def agg():
        q = db.query(func.count(Coin.id), func.sum(Coin.estimated_value)).filter(Coin.user_id == user.id)
        if tipo_filter:
            q = q.filter(Coin.tipo == tipo_filter)
        return q.one()

    def group_count(attr):
        col = getattr(Coin, attr)
        q = (db.query(col, func.count(Coin.id))
             .filter(Coin.user_id == user.id, col != None, col != ""))
        if tipo_filter:
            q = q.filter(Coin.tipo == tipo_filter)
        return q.group_by(col).order_by(func.count(Coin.id).desc()).all()

    # Totales por tipo (una sola query con GROUP BY tipo)
    tipo_rows = (db.query(Coin.tipo, func.count(Coin.id))
                 .filter(Coin.user_id == user.id)
                 .group_by(Coin.tipo).all())
    tipo_map = {(t or "moneda"): n for t, n in tipo_rows}
    total_monedas  = tipo_map.get("moneda", 0)
    total_billetes = tipo_map.get("billete", 0)

    total_raw, _ = agg()
    total = total_raw or 0

    total_usd, count_con_valor = (
        db.query(func.coalesce(func.sum(Coin.estimated_value), 0), func.count(Coin.id))
        .filter(Coin.user_id == user.id, Coin.estimated_value != None)
        .filter(*([Coin.tipo == tipo_filter] if tipo_filter else []))
        .one())
    total_usd = float(total_usd)
    promedio_usd = total_usd / count_con_valor if count_con_valor else 0

    por_pais      = group_count("country")
    por_material  = group_count("material")
    por_categoria = group_count("category")
    por_ceca      = group_count("mint")
    cond_raw      = group_count("condition")
    por_condicion = [(c.split(" → ")[0] if c else c, n) for c, n in cond_raw]

    # Distribución por década
    decada_expr = (func.floor(Coin.year / 10) * 10).label("decada")
    decada_rows = (db.query(decada_expr, func.count(Coin.id))
                   .filter(Coin.user_id == user.id, Coin.year != None))
    if tipo_filter:
        decada_rows = decada_rows.filter(Coin.tipo == tipo_filter)
    decada_rows = decada_rows.group_by(decada_expr).order_by(func.count(Coin.id).desc()).all()
    por_decada = [(f"{int(d)}s", n) for d, n in decada_rows]

    sin_anio_q = db.query(func.count(Coin.id)).filter(Coin.user_id == user.id, Coin.year == None)
    if tipo_filter:
        sin_anio_q = sin_anio_q.filter(Coin.tipo == tipo_filter)
    sin_anio = sin_anio_q.scalar() or 0
    if sin_anio:
        por_decada.append(("Sin año", sin_anio))

    # Top 5 monedas más valiosas
    top_q = (db.query(Coin)
             .filter(Coin.user_id == user.id, Coin.estimated_value != None))
    if tipo_filter:
        top_q = top_q.filter(Coin.tipo == tipo_filter)

    top_coins = top_q.order_by(Coin.estimated_value.desc()).limit(5).all()

    return templates.TemplateResponse(request, "coleccion/estadisticas.html", {
        "user": user,
        "tipo": tipo,
        "total": total,
        "total_monedas": total_monedas,
        "total_billetes": total_billetes,
        "total_usd": total_usd,
        "promedio_usd": promedio_usd,
        "por_pais": por_pais,
        "por_material": por_material,
        "por_categoria": por_categoria,
        "por_condicion": por_condicion,
        "por_ceca": por_ceca,
        "por_decada": por_decada,
        "top_coins": top_coins,
    })


# ── Países del mundo ─────────────────────────────────────────
@router.get("/paises", response_class=HTMLResponse)
async def paises(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    rows = (db.query(Coin.country, Coin.tipo, func.count(Coin.id))
            .filter(Coin.user_id == user.id, Coin.country != None, Coin.country != "")
            .group_by(Coin.country, Coin.tipo)
            .all())
    # tienen[country] = {"moneda": n, "billete": n, "total": n}
    tienen = {}
    for country, tipo, cnt in rows:
        t = tipo or "moneda"
        if country not in tienen:
            tienen[country] = {"moneda": 0, "billete": 0, "total": 0}
        tienen[country][t] = tienen[country].get(t, 0) + cnt
        tienen[country]["total"] += cnt
    grupos = []
    for cont in CONTINENTS:
        paises_c = [c for c in COUNTRIES if COUNTRY_INFO[c][1] == cont]
        grupos.append({
            "nombre": cont,
            "paises": paises_c,
            "tienen": sum(1 for c in paises_c if c in tienen),
        })
    return templates.TemplateResponse(request, "coleccion/paises.html", {
        "user": user,
        "grupos": grupos,
        "country_info": COUNTRY_INFO,
        "tienen": tienen,
        "total_paises": len(COUNTRIES),
        "tienen_count": len(tienen),
        "total_monedas": sum(i["moneda"] for i in tienen.values()),
        "total_billetes": sum(i["billete"] for i in tienen.values()),
        "continentes_con": sum(1 for g in grupos if g["tienen"]),
        # Para el mapa: iso → [nombre, continente, monedas, billetes]
        "mapa": {COUNTRY_INFO[c][0]: [c, COUNTRY_INFO[c][1],
                                      tienen.get(c, {}).get("moneda", 0),
                                      tienen.get(c, {}).get("billete", 0)]
                 for c in COUNTRIES},
    })


# ── Series: progreso de la colección ─────────────────────────
def _album(serie, rareza) -> dict:
    """Variantes de la serie agrupadas por ensayador, como planchas de álbum.
    "FE — Fortunato Eguivar (1867-1890)" → código FE, nombre y período."""
    grupos = {}
    for v in sorted(serie.variantes, key=lambda v: (v.anio or 9999, v.id)):
        cod, nom, per = "", (v.ensayador or "").strip(), ""
        if "—" in nom:
            a, b = (x.strip() for x in nom.split("—", 1))
            if len(a) <= 8:
                cod, nom = a, b
        m = re.search(r"\(([^)]*)\)\s*$", nom)
        if m:
            per, nom = m.group(1).replace("-", "–"), nom[:m.start()].strip()
        g = grupos.setdefault(cod or nom, {"cod": cod, "nombre": nom, "periodos": [], "vars": []})
        if per and per not in g["periodos"]:
            g["periodos"].append(per)
        g["vars"].append({"v": v, "r": rareza(v.nota)})
    cecas = {v.ceca for v in serie.variantes if v.ceca}
    return {"grupos": list(grupos.values()), "ceca": cecas.pop() if len(cecas) == 1 else None}

@router.get("/series", response_class=HTMLResponse)
async def series_progreso(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)

    # Las series se agrupan por sala igual que en el museo, con la misma ficha
    # (moneda, años) y el avance del usuario encima.
    from .museo import _salas, rareza, _FOTOS_VARIANTE
    salas, series, fichas = _salas(db)

    # Variantes que el usuario posee: {variante_id: coin_id}, y sus fotos para
    # el álbum: {variante_id: (anverso, reverso)}, de la primera que tenga foto.
    rows = (db.query(Coin.variante_id, Coin.id, Coin.image_url, Coin.image_back_url)
            .filter(Coin.user_id == user.id, Coin.variante_id != None)
            .order_by(Coin.id).all())
    tengo, fotos = {}, {}
    for vid, cid, img, img_r in rows:
        tengo.setdefault(vid, cid)
        if img and vid not in fotos:
            fotos[vid] = (img, img_r)
            tengo[vid] = cid   # "Ver mi moneda" lleva a la que tiene la foto

    # Denominación de cada variante: la del nombre de la serie ("8 SOLES 1827…")
    # o, si la serie mezcla varias (Reales 1825), la del principio de su nota.
    dens, pares, unidades, cecas = {}, [], {}, {}
    for s in series:
        sv, su = D.de_texto(s.nombre)
        propias = set()
        for v in s.variantes:
            vv, vu = (sv, su) if su else D.de_texto(v.nota)
            if vu:
                dens[v.id] = D.clave(vv, vu)
                propias.add((vv, vu))
            if v.ceca:
                cecas.setdefault(v.ceca, set()).add(s.id)
        pares += [(vv, vu, 1) for vv, vu in propias]
        for vu in {u for _, u in propias}:
            unidades[vu] = unidades.get(vu, 0) + 1
    denominaciones = D.opciones(pares)
    for g in denominaciones:   # el total del grupo cuenta series, no denominaciones
        g["n"] = next(n for u, n in unidades.items() if D.clave(None, u) == g["clave"])
    # Para la búsqueda: "8 soles" → filtro por denominación, no por palabras sueltas.
    formas = {}
    for u in unidades:
        n = D.norm(u)
        for f in (n, n + "s", n + "es", D.norm(D.plural(u))):
            formas[f] = D.slug(u)

    por_id = {s.id: s for s in series}
    progreso = []
    for f in fichas:
        s = por_id[f["id"]]
        f["dens"] = sorted({dens[v.id] for v in s.variantes if v.id in dens})
        f["cecas"] = sorted({v.ceca for v in s.variantes if v.ceca})
        total = len(s.variantes)
        tenidas = sum(1 for v in s.variantes if v.id in tengo)
        pct = round(tenidas * 100 / total) if total else 0
        f.update(serie=s, total=total, tenidas=tenidas, pct=pct, album=_album(s, rareza),
                 estado="completa" if total and pct == 100 else ("vacia" if not tenidas else "empezada"))
        progreso.append(f)
    for sala in salas:
        sala["tenidas"] = sum(f["tenidas"] for f in sala["series"])
        sala["completas"] = sum(1 for f in sala["series"] if f["estado"] == "completa")

    # Resumen general que se muestra en la cabecera.
    total_variantes = sum(p["total"] for p in progreso)
    total_tenidas   = sum(p["tenidas"] for p in progreso)
    resumen = {
        "series":          len(progreso),
        "completas":       sum(1 for p in progreso if p["estado"] == "completa"),
        "empezadas":       sum(1 for p in progreso if p["estado"] == "empezada"),
        "sin_empezar":     sum(1 for p in progreso if p["tenidas"] == 0),
        "variantes":       total_variantes,
        "variantes_tengo": total_tenidas,
        "pct": round(total_tenidas * 100 / total_variantes) if total_variantes else 0,
    }

    return templates.TemplateResponse(request, "coleccion/series.html", {
        "user": user, "progreso": progreso, "salas": salas, "tengo": tengo, "fotos": fotos,
        "resumen": resumen, "rarezas": RAREZAS_MUSEO, "fotos_ref": _FOTOS_VARIANTE,
        "dens": dens, "denominaciones": denominaciones,
        "cecas": sorted(cecas, key=lambda c: (-len(cecas[c]), D.norm(c))),
        "cecas_n": {c: len(ids) for c, ids in cecas.items()},
        "busqueda_js": {"unidades": formas, "numeros": D.NUMEROS, "sinonimos": D.SINONIMOS},
    })


# ── API: búsqueda de monedas ─────────────────────────────────
@router.get("/api/search")
async def api_search_coins(request: Request, q: str = "", id: int = 0, limit: int = 15, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    base = db.query(Coin).filter(Coin.user_id == user.id, Coin.quantity > 0)
    if id:
        base = base.filter(Coin.id == id)
    else:
        for w in D.palabras(q):
            base = base.filter(_filtro_palabra(w))
    coins = base.order_by(Coin.name).limit(limit).all()
    return JSONResponse([{
        "id":        c.id,
        "name":      c.name,
        "year":      c.year,
        "country":   c.country or "",
        "condition": c.condition or "",
        "material":  c.material or "",
        "tipo":      c.tipo or "moneda",
        "img":       c.image_url or "",
    } for c in coins])


# ── Agregar ──────────────────────────────────────────────────
def _form_ctx(db: Session, extra: dict) -> dict:
    """Contexto base para el formulario de moneda."""
    series = db.query(Serie).filter(Serie.activo == True).order_by(Serie.orden, Serie.nombre).all()
    return {
        "usd_bob_rate": tasa(),
        "conditions": CONDITIONS,
        "assayer_groups": ASSAYER_GROUPS,
        "category_groups": CATEGORY_GROUPS,
        "materials": MATERIALS,
        "material_groups": MATERIAL_GROUPS,
        "denominations": DENOMINATIONS,
        "currency_units": CURRENCY_UNITS,
        "custom_currency_units": get_custom_options(db, "currency_unit"),
        "countries": COUNTRIES,
        "mints_bolivia": MINTS_BOLIVIA,
        "mints_world": MINTS_WORLD,
        "custom_mints": get_custom_options(db, "mint"),
        "series": series,
        "series_data": {
            str(s.id): {
                "nombre": s.nombre,
                "variantes": [{"id": v.id, "label": v.etiqueta} for v in s.variantes],
            }
            for s in series
        },
        **extra,
    }


@router.get("/agregar", response_class=HTMLResponse)
async def agregar_page(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    return templates.TemplateResponse(request, "coleccion/form.html",
        _form_ctx(db, {"user": user, "coin": None,
                       "action": "/coleccion/agregar", "title": "Agregar moneda",
                       # Desde el álbum de series: la variante que falta ya viene elegida.
                       "prefill_variante": int(v) if (v := request.query_params.get("variante", "")).isdigit() else None})
    )


@router.post("/agregar", response_class=HTMLResponse)
async def agregar(
    request: Request,
    tipo: str = Form("moneda"),
    name: str = Form(...),
    denomination: str = Form(""),
    currency_unit: str = Form(""),
    assayer: str = Form(""),
    year: str = Form(""),
    country: str = Form("Bolivia"),
    mint: str = Form(""),
    material: str = Form(""),
    condition: str = Form(""),
    category: str = Form(""),
    estimated_value: str = Form(""),
    value_currency: str = Form("USD"),
    purchase_price: str = Form(""),
    purchase_currency: str = Form("USD"),
    quantity: str = Form("1"),
    description: str = Form(""),
    is_public: str = Form(""),
    variante_id: str = Form(""),
    image: UploadFile = File(None),
    image_back: UploadFile = File(None),
    db: Session = Depends(get_db),
):
    user = get_current_user(request, db)
    errors = []

    if not name.strip():
        errors.append("El nombre es obligatorio.")

    def to_int(v): return int(v) if v.strip().isdigit() else None
    def to_decimal(v):
        try: return float(v.strip()) if v.strip() else None
        except: return None

    if errors:
        return templates.TemplateResponse(request, "coleccion/form.html",
            _form_ctx(db, {"user": user, "errors": errors, "action": "/coleccion/agregar",
                           "title": "Agregar moneda",
                           "coin": {
                               "tipo": tipo, "name": name, "denomination": denomination,
                               "currency_unit": currency_unit, "assayer": assayer,
                               "year": year, "country": country, "mint": mint,
                               "material": material, "condition": condition,
                               "category": category, "estimated_value": estimated_value,
                               "purchase_price": purchase_price,
                               "value_currency": value_currency,
                               "purchase_currency": purchase_currency,
                               "quantity": quantity,
                               "description": description, "is_public": bool(is_public),
                           }}),
            status_code=422)

    save_custom_option(db, "mint", mint.strip(), ALL_MINTS)
    save_custom_option(db, "currency_unit", currency_unit.strip(), ALL_CURRENCY_UNITS)

    es_billete = tipo == "billete"
    vid = int(variante_id) if variante_id.strip().isdigit() else None
    if vid and not db.query(SerieVariante.id).filter(SerieVariante.id == vid).first():
        vid = None
    coin = Coin(
        user_id          = user.id,
        tipo             = "billete" if es_billete else "moneda",
        name             = name.strip(),
        denomination     = denomination.strip() or None,
        currency_unit    = currency_unit.strip() or None,
        assayer          = None if es_billete else (assayer.strip() or None),
        year             = to_int(year),
        country          = country.strip() or "Bolivia",
        mint             = None if es_billete else (mint.strip() or None),
        material         = None if es_billete else (material.strip() or None),
        condition        = condition or None,
        category         = category or None,
        estimated_value  = a_usd(to_decimal(estimated_value), value_currency),
        purchase_price   = a_usd(to_decimal(purchase_price), purchase_currency),
        purchase_currency= "USD",
        value_currency   = "USD",
        quantity         = max(1, to_int(quantity) or 1),
        description      = description.strip() or None,
        is_public        = bool(is_public),
        variante_id      = None if es_billete else vid,
        image_url        = save_upload(image),
        image_back_url   = save_upload(image_back),
    )
    db.add(coin)
    db.commit()
    db.refresh(coin)
    return RedirectResponse(url="/coleccion", status_code=302)


# ── Ver detalle ───────────────────────────────────────────────
@router.get("/{coin_id}", response_class=HTMLResponse)
async def detalle(coin_id: int, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    coin = db.query(Coin).filter(Coin.id == coin_id).first()
    # El admin ve cualquier pieza (desde el panel de colecciones), pero solo de lectura
    es_dueno = bool(coin and coin.user_id == user.id)
    if not coin or (not es_dueno and not user.is_admin):
        raise HTTPException(status_code=404, detail="Moneda no encontrada")

    # Progreso de la serie a la que pertenece esta moneda, según el dueño de la pieza
    serie_info = None
    if coin.variante:
        serie = coin.variante.serie
        rows = (db.query(Coin.variante_id, Coin.id)
                .filter(Coin.user_id == coin.user_id, Coin.variante_id != None)
                .all())
        tengo = {}
        for vid, cid in rows:
            tengo.setdefault(vid, cid)
        total = len(serie.variantes)
        tenidas = sum(1 for v in serie.variantes if v.id in tengo)
        serie_info = {
            "serie": serie, "tengo": tengo, "total": total, "tenidas": tenidas,
            "pct": round(tenidas * 100 / total) if total else 0,
        }

    return templates.TemplateResponse(request, "coleccion/detalle.html", {
        "user": user, "coin": coin, "serie_info": serie_info, "es_dueno": es_dueno,
    })


# ── Editar ────────────────────────────────────────────────────
@router.get("/{coin_id}/editar", response_class=HTMLResponse)
async def editar_page(coin_id: int, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    coin = db.query(Coin).filter(Coin.id == coin_id, Coin.user_id == user.id).first()
    if not coin:
        raise HTTPException(status_code=404, detail="Moneda no encontrada")
    return templates.TemplateResponse(request, "coleccion/form.html",
        _form_ctx(db, {"user": user, "coin": coin,
                       "action": f"/coleccion/{coin_id}/editar",
                       "title": "Editar moneda"})
    )


@router.post("/{coin_id}/editar", response_class=HTMLResponse)
async def editar(
    coin_id: int,
    request: Request,
    tipo: str = Form("moneda"),
    name: str = Form(...),
    denomination: str = Form(""),
    currency_unit: str = Form(""),
    assayer: str = Form(""),
    year: str = Form(""),
    country: str = Form("Bolivia"),
    mint: str = Form(""),
    material: str = Form(""),
    condition: str = Form(""),
    category: str = Form(""),
    estimated_value: str = Form(""),
    value_currency: str = Form("USD"),
    purchase_price: str = Form(""),
    purchase_currency: str = Form("USD"),
    quantity: str = Form("1"),
    description: str = Form(""),
    is_public: str = Form(""),
    variante_id: str = Form(""),
    image: UploadFile = File(None),
    image_back: UploadFile = File(None),
    db: Session = Depends(get_db),
):
    user = get_current_user(request, db)
    coin = db.query(Coin).filter(Coin.id == coin_id, Coin.user_id == user.id).first()
    if not coin:
        raise HTTPException(status_code=404, detail="Moneda no encontrada")

    def to_int(v): return int(v) if v.strip().isdigit() else None
    def to_decimal(v):
        try: return float(v.strip()) if v.strip() else None
        except: return None

    save_custom_option(db, "mint", mint.strip(), ALL_MINTS)
    save_custom_option(db, "currency_unit", currency_unit.strip(), ALL_CURRENCY_UNITS)

    es_billete = tipo == "billete"
    coin.tipo            = "billete" if es_billete else "moneda"
    coin.name            = name.strip()
    coin.denomination    = denomination.strip() or None
    coin.currency_unit   = currency_unit.strip() or None
    coin.assayer         = None if es_billete else (assayer.strip() or None)
    coin.year            = to_int(year)
    coin.country         = country.strip() or "Bolivia"
    coin.mint            = None if es_billete else (mint.strip() or None)
    coin.material        = None if es_billete else (material.strip() or None)
    coin.condition       = condition or None
    coin.category        = category or None
    coin.estimated_value = a_usd(to_decimal(estimated_value), value_currency)
    coin.purchase_price  = a_usd(to_decimal(purchase_price), purchase_currency)
    coin.purchase_currency = "USD"
    coin.value_currency  = "USD"
    coin.quantity       = max(1, to_int(quantity) or 1)
    coin.description    = description.strip() or None
    coin.is_public      = bool(is_public)

    vid = int(variante_id) if variante_id.strip().isdigit() else None
    if vid and not db.query(SerieVariante.id).filter(SerieVariante.id == vid).first():
        vid = None
    coin.variante_id    = None if es_billete else vid

    new_img  = save_upload(image)
    new_back = save_upload(image_back)
    if new_img:  coin.image_url      = new_img
    if new_back: coin.image_back_url = new_back

    db.commit()
    return RedirectResponse(url=f"/coleccion/{coin_id}", status_code=302)


# ── Eliminar ──────────────────────────────────────────────────
@router.post("/{coin_id}/eliminar")
async def eliminar(coin_id: int, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    coin = db.query(Coin).filter(Coin.id == coin_id, Coin.user_id == user.id).first()
    if not coin:
        raise HTTPException(status_code=404, detail="Moneda no encontrada")
    db.delete(coin)
    db.commit()
    return RedirectResponse(url="/coleccion", status_code=302)


# ── Toggle público ────────────────────────────────────────────
@router.post("/{coin_id}/toggle-publico")
async def toggle_publico(coin_id: int, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    coin = db.query(Coin).filter(Coin.id == coin_id, Coin.user_id == user.id).first()
    if not coin:
        raise HTTPException(status_code=404)
    coin.is_public = not coin.is_public
    db.commit()
    return RedirectResponse(url=f"/coleccion/{coin_id}", status_code=302)
