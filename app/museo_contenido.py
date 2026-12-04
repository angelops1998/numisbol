"""Contenido editorial del Museo: piezas destacadas, lecciones y glosario.

Es texto, no datos del catálogo: las series y sus variantes salen de la base.
Para sumar una lección, una pieza o un término alcanza con agregarlo acá.
"""

# Piezas destacadas: la vitrina grande del Museo. Las imágenes viven en
# app/static/img/home (las mismas de la prensa del inicio).
PIEZAS = [
    {
        "slug": "fao-1968",
        "a": "img/home/fao1968_a.webp", "r": "img/home/fao1968_r.webp",
        "den": "1 Peso boliviano", "anio": "1968", "ceca": "Stuttgart",
        "titulo": "Guerra contra el Hambre",
        "bajada": "La única moneda boliviana del programa mundial de la FAO.",
        "texto": [
            "Se acuñaron apenas 25.000 ejemplares en Stuttgart, con grabados de Wolfgang Theodore Döehm.",
            "Unas 10.000 fueron a los paneles oficiales de la FAO; el resto nunca llegó a circular en los mercados bolivianos.",
        ],
        "fuente": "Círculo Numismático Cochabamba",
    },
    {
        "slug": "cincuenta-1937",
        "a": "img/home/cincuenta1937_a.webp", "r": "img/home/cincuenta1937_r.webp",
        "den": "50 Centavos", "anio": "1937", "ceca": "Viena",
        "titulo": "Una joya Art Déco",
        "bajada": "Considerada una de las monedas mejor diseñadas del país.",
        "texto": [
            "El anverso reúne el Cerro Rico, una alpaca, una palmera y un sol con rostro; el reverso, una mano que empuña una antorcha.",
            "La grabó Richard Placht, director del grabado de la Ceca de Viena desde 1916.",
        ],
        "fuente": "William Camacho Mendoza – Token King",
    },
    {
        "slug": "veinte-1907",
        "a": "img/home/veinte1907_a.webp", "r": "img/home/veinte1907_r.webp",
        "den": "20 Centavos", "anio": "1907", "ceca": "Potosí",
        "titulo": "Los 20 centavos de 1907",
        "bajada": "De 41.905 acuñadas, sobrevive poco más de una decena.",
        "texto": [
            "Su tirada fue un misterio hasta la investigación de Brian R. Stickney sobre la plata boliviana de 1870 a 1909.",
            "Plata · 4,6 g · 24 mm · canto estriado · giro moneda.",
        ],
        "fuente": "Círculo Numismático Cochabamba · Brian R. Stickney",
    },
]

# Escala de rareza que usa el catálogo (va en la nota de cada variante).
RAREZAS = [
    ("U",  "Una conocida",        "Se conoce un solo ejemplar."),
    ("ER", "Extremadamente rara", "Un puñado de piezas en todo el mundo."),
    ("RR", "Rarísima",            "Aparece muy de vez en cuando en subastas."),
    ("MR", "Muy rara",            "Difícil de conseguir; hay que esperarla."),
    ("R",  "Rara",                "Se consigue con paciencia."),
    ("E",  "Escasa",              "No abunda, pero aparece."),
    ("C",  "Común",               "Se encuentra sin mucho esfuerzo."),
    ("MC", "Muy común",           "Ideal para empezar una colección."),
]

# Lecciones de la Escuela. Cada bloque es ("p", texto), ("h", subtítulo),
# ("tip", texto destacado) o ("diagrama", nombre del dibujo en _diagramas.html).
LECCIONES = [
    {
        "slug": "que-es-la-numismatica",
        "num": "01",
        "titulo": "¿Qué es la numismática?",
        "bajada": "Mucho más que coleccionar monedas: una disciplina que lee la historia en el metal.",
        "minutos": 2,
        "bloques": [
            ("p", "La numismática es la disciplina que estudia y colecciona las monedas, medallas, fichas, condecoraciones y otros objetos relacionados con el dinero. Es a la vez una ciencia y una afición."),
            ("p", "Cada pieza representa un momento de la historia: a través de ella conocemos la cultura, la economía y los acontecimientos de su época."),
            ("h", "Qué abarca"),
            ("p", "Monedas circulantes, conmemorativas y antiguas, de plata, oro o cobre. Medallas conmemorativas, religiosas, civiles o militares. Fichas de transporte, de teléfono o comerciales. Condecoraciones, órdenes y preseas. Y también los objetos ligados a su fabricación: cuños, ensayos y patrones."),
            ("h", "Más que coleccionar"),
            ("p", "Coleccionar es solo el comienzo. La numismática también estudia la historia de cada pieza, cómo se fabricó, sus diseños, sus materiales, sus variantes y su valor."),
            ("tip", "Detrás de cada moneda hay una historia esperando ser descubierta: conservarla es mantenerla viva."),
        ],
    },
    {
        "slug": "partes-de-una-moneda",
        "num": "02",
        "titulo": "Las partes de una moneda",
        "bajada": "Anverso, reverso, canto y leyenda: el vocabulario básico para describir cualquier pieza.",
        "minutos": 3,
        "bloques": [
            ("p", "Antes de catalogar una moneda conviene saber nombrar cada una de sus partes. Así se describen las piezas en los libros, en las subastas y entre coleccionistas."),
            ("diagrama", "partes"),
            ("h", "Las dos caras"),
            ("p", "El anverso es la cara principal: en las monedas bolivianas suele llevar el escudo o el busto de Bolívar. El reverso es la cara opuesta, donde casi siempre va el valor."),
            ("h", "Lo que rodea al diseño"),
            ("p", "La leyenda es el texto que corre alrededor. El campo es el espacio liso donde se apoya el dibujo. El listel es el borde elevado que protege el diseño del desgaste, y el exergo es la franja inferior, separada por una línea, donde a menudo aparecen la fecha o la ceca."),
            ("h", "El canto"),
            ("p", "Es el borde, la tercera cara de la moneda. Puede ser liso, estriado, con leyenda o con un dibujo. En la época colonial el canto decorado servía para que nadie recortara plata de la pieza sin que se notara."),
            ("tip", "En una ficha, describe siempre primero el anverso y después el reverso."),
        ],
    },
    {
        "slug": "ceca-y-ensayador",
        "num": "03",
        "titulo": "Ceca y ensayador",
        "bajada": "Dónde se acuñó una moneda y quién garantizó su plata: dos letras que cambian todo.",
        "minutos": 4,
        "bloques": [
            ("p", "La ceca es la casa de moneda donde se fabricó la pieza. En Bolivia las grandes cecas históricas fueron Potosí y La Paz, y más tarde se encargaron monedas a cecas extranjeras como Viena, Stuttgart o Filadelfia."),
            ("p", "En las monedas de plata la ceca suele aparecer como un monograma: las letras P, T, S y I entrelazadas significan Potosí."),
            ("h", "El ensayador"),
            ("p", "El ensayador era el funcionario que verificaba la ley del metal, es decir, cuánta plata pura tenía la aleación. Firmaba la moneda con sus iniciales, y si la pieza salía falta de ley, respondía él."),
            ("p", "Por eso dos monedas del mismo año pueden ser variantes distintas: cambia el ensayador y cambia la pieza para el catálogo. Algunas combinaciones de año y ensayador son mucho más raras que otras."),
            ("tip", "Busca las iniciales del ensayador cerca de la leyenda, generalmente junto al valor o al año."),
        ],
    },
    {
        "slug": "grados-de-conservacion",
        "num": "04",
        "titulo": "Grados de conservación",
        "bajada": "De la pieza gastada a la sin circular: cómo se mide el estado de una moneda.",
        "minutos": 5,
        "bloques": [
            ("p", "El valor de una moneda depende de su rareza, pero también, y muchas veces más, de su estado. Para hablar todos el mismo idioma se usa una escala de grados."),
            ("diagrama", "grados"),
            ("h", "Cómo mirar una moneda"),
            ("p", "Fíjate primero en los puntos altos del diseño: el pelo de un busto, las plumas de un ave, las cumbres de un cerro. Son lo primero que se desgasta. Después mira el brillo original de acuñación, que se pierde con el uso o con la limpieza."),
            ("tip", "Una pieza limpiada pierde grado aunque se vea más brillante. Nunca limpies una moneda antigua."),
        ],
    },
    {
        "slug": "cuidar-tu-coleccion",
        "num": "05",
        "titulo": "Cómo cuidar tu colección",
        "bajada": "Guardar, manipular y conservar: hábitos simples que protegen el valor de cada pieza.",
        "minutos": 3,
        "bloques": [
            ("p", "Una colección se cuida desde el primer día. La mayoría de los daños no vienen del tiempo sino de cómo se guardan y se tocan las monedas."),
            ("h", "Manipular"),
            ("p", "Toma siempre la moneda por el canto, entre el pulgar y el índice, sobre una superficie blanda. La grasa de los dedos deja marcas que con los años se oxidan."),
            ("h", "Guardar"),
            ("p", "Usa cápsulas o carpetas sin PVC: ese plástico libera ácidos que manchan la plata y el cobre de verde. Un lugar seco y con temperatura estable es mejor que cualquier caja fuerte húmeda."),
            ("h", "Registrar"),
            ("p", "Anota de dónde salió cada pieza, cuánto pagaste y en qué estado llegó. En NumisBol puedes hacerlo en Mi Colección, vinculando cada moneda a su serie y variante."),
            ("tip", "Ni pulidor, ni vinagre, ni bicarbonato: una moneda se guarda como se encontró."),
        ],
    },
]

GRADOS = [
    ("G",   "BC-",  "Buena",            "Muy gastada; se ve el contorno del diseño y la fecha."),
    ("VG",  "BC",   "Muy buena",        "Desgaste fuerte, pero se leen las leyendas."),
    ("F",   "BC+",  "Fina",             "Desgaste parejo; los detalles grandes se distinguen."),
    ("VF",  "MBC",  "Muy fina",         "Desgaste leve en los puntos altos."),
    ("XF",  "EBC",  "Extra fina",       "Apenas roce en los relieves; buen detalle."),
    ("AU",  "EBC+", "Casi sin circular", "Restos de brillo original; rastros mínimos de uso."),
    ("UNC", "SC",   "Sin circular",     "Como salió de la ceca, sin desgaste."),
]

GLOSARIO = [
    ("Acuñación", "Proceso de fabricar una moneda golpeando un cospel entre dos cuños."),
    ("Anverso", "Cara principal de la moneda; en Bolivia, casi siempre la del escudo o el busto."),
    ("Busto", "Retrato de perfil o de frente de una persona en la moneda."),
    ("Canto", "Borde de la moneda. Puede ser liso, estriado o con leyenda."),
    ("Ceca", "Casa de moneda donde se acuñó la pieza, como Potosí o La Paz."),
    ("Cospel", "Disco de metal liso, antes de recibir el golpe de los cuños."),
    ("Cuño", "Pieza de acero grabada que imprime el diseño en el cospel."),
    ("Ensayador", "Funcionario que garantizaba la ley del metal y firmaba la moneda con sus iniciales."),
    ("Exergo", "Franja inferior de una cara, separada por una línea, donde suele ir la fecha o la ceca."),
    ("Feble", "Moneda acuñada con menos plata que la que marcaba la ley."),
    ("Leyenda", "Texto que rodea el diseño de la moneda."),
    ("Ley", "Proporción de metal fino en la aleación, por ejemplo 0.903 de plata."),
    ("Listel", "Borde elevado que rodea cada cara y protege el diseño."),
    ("Módulo", "Diámetro de la moneda, medido en milímetros."),
    ("Mula", "Moneda acuñada con dos cuños que no correspondían entre sí."),
    ("Resello", "Marca estampada después de la acuñación para revalidar o cambiar el valor de una pieza."),
    ("Reverso", "Cara opuesta al anverso; suele llevar el valor."),
    ("Sobrefecha", "Fecha regrabada sobre otra anterior en el mismo cuño, como 1854/3."),
    ("Tirada", "Cantidad de monedas acuñadas de un tipo y año."),
    ("Variante", "Versión de una serie que cambia en año, ensayador, ceca o algún detalle del cuño."),
]
