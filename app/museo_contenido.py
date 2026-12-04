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
        "bajada": "Del bolsillo al museo: qué estudia esta disciplina y por qué vale la pena coleccionar.",
        "minutos": 4,
        "bloques": [
            ("p", "La palabra viene del latín nummus, moneda. La numismática se ocupa del dinero en su forma física: lo investiga, lo ordena y lo conserva. Hay quienes la practican como estudio y quienes la disfrutan como pasatiempo, y casi siempre ambas cosas van juntas."),
            ("p", "Una moneda guarda pistas de su tiempo: quién gobernaba, qué metal abundaba, qué símbolos unían a un país o cuánto valía el trabajo de la gente. Leerlas es otra manera de aprender historia."),
            ("h", "Su campo de estudio"),
            ("p", "El centro son las monedas, de cualquier época y metal. Alrededor aparecen las medallas que recuerdan un hecho o a una persona, las fichas que se usaban en lugar de dinero en minas, haciendas o comercios, y las condecoraciones. También interesan las herramientas del oficio, como los cuños, y las pruebas que se hicieron antes de acuñar una serie."),
            ("h", "Juntar no es lo mismo que estudiar"),
            ("p", "Reunir piezas es el primer paso. Lo que convierte una caja de monedas en una colección es preguntarse de dónde salió cada una, cómo se fabricó, qué cambia entre una variante y otra y por qué unas valen más que otras."),
            ("h", "¿Por qué coleccionar?"),
            ("p", "Porque se aprende sin darse cuenta. Detrás de una serie aparecen presidentes, guerras, crisis, minas que se agotaron y artistas que grabaron los cuños. Con cada pieza nueva se suma un poco de economía, de arte y de historia."),
            ("p", "Porque está la búsqueda. Revisar un lote, una feria o la caja de un familiar y dar con la variante que faltaba es una alegría que todo coleccionista conoce."),
            ("p", "Porque no se hace solo. Coleccionar lleva a conversar, a intercambiar, a preguntar a quien sabe más y a enseñar a quien empieza."),
            ("p", "Algunas piezas ganan valor con los años, pero ese es el resultado, no el motivo. Una buena colección se mide por lo que su dueño sabe de ella, no solo por lo que costaría venderla."),
            ("tip", "Elige una pieza que ya tengas y averigua su año, su ceca y qué pasaba en Bolivia cuando se acuñó."),
        ],
    },
    {
        "slug": "que-es-la-notafilia",
        "num": "02",
        "titulo": "¿Qué es la notafilia?",
        "bajada": "El papel también es dinero: la rama que se dedica a los billetes y sus parientes.",
        "minutos": 3,
        "bloques": [
            ("p", "Notafilia viene del latín nota, documento, y del griego philos, el que ama. Es el estudio y el coleccionismo del papel moneda: billetes, vales, bonos, pruebas de impresión y otros papeles que alguna vez sirvieron para pagar."),
            ("p", "Un billete vale mucho más que la cifra impresa. Sus retratos, paisajes y escudos muestran a quién quería recordar un país en ese momento, y sus cambios acompañan las crisis, las devaluaciones y los cambios de moneda."),
            ("h", "Qué mira un notafilista"),
            ("p", "El diseño y el grabado, las firmas de las autoridades que lo emitieron, la serie y el número, el papel, la marca de agua, los hilos y tintas de seguridad. Dos billetes del mismo valor pueden ser piezas distintas si cambia una firma o una letra de serie."),
            ("h", "Más allá del billete"),
            ("p", "También entran los bonos y títulos de valor, los vales que emitían empresas o municipios cuando faltaba circulante, los bocetos y las muestras que se imprimían para aprobar un diseño antes de producirlo."),
            ("h", "¿Es lo mismo que la numismática?"),
            ("p", "No, aunque muchos usan las dos palabras como sinónimos. La numismática es el mundo completo del dinero físico; la notafilia es la parte que se ocupa del papel. Quien colecciona billetes ya está dentro de la numismática, pero un coleccionista de monedas no tiene por qué interesarse por los billetes."),
            ("p", "Las dos se complementan: la moneda y el billete de una misma época suelen contar la misma historia desde dos lados, el metal que faltaba y el papel que lo reemplazó."),
            ("tip", "Un billete se guarda plano, sin doblar ni planchar, en una funda sin PVC: un pliegue nuevo le baja el grado para siempre."),
        ],
    },
    {
        "slug": "que-hace-valiosa-una-pieza",
        "num": "03",
        "titulo": "¿Qué hace valiosa una pieza?",
        "bajada": "Dos monedas o billetes casi iguales pueden valer cien veces distinto. Estas son las razones.",
        "minutos": 5,
        "bloques": [
            ("p", "Quien empieza suele pensar que una moneda vale por su antigüedad o por su metal. Ayuda, pero no alcanza: el precio sale de varios factores que se suman y se cruzan."),
            ("h", "Rareza"),
            ("p", "Cuantos menos ejemplares sobreviven, más difícil es conseguir uno. No importa solo cuántas se acuñaron, sino cuántas llegaron hasta hoy: muchas tiradas de plata terminaron fundidas. En el catálogo cada variante lleva su grado de rareza."),
            ("h", "Estado de conservación"),
            ("p", "La misma pieza puede valer poco gastada y muchísimo sin circular. Es el factor que más mueve el precio dentro de una misma variante."),
            ("h", "Demanda"),
            ("p", "Una pieza rara que nadie busca se vende poco. En cambio, las monedas de una época popular, o las que completan una serie muy coleccionada, siempre encuentran comprador."),
            ("h", "Metal"),
            ("p", "El oro y la plata ponen un piso al precio: aunque la pieza esté gastada, el metal fino vale por sí mismo. La ley y el peso indican cuánto metal fino tiene realmente."),
            ("h", "Historia"),
            ("p", "Las piezas ligadas a un hecho clave, como una guerra, un cambio de gobierno o una crisis que obligó a cambiar de moneda, despiertan más interés que otras del mismo tipo."),
            ("h", "Errores y variantes"),
            ("p", "Una sobrefecha, una mula, un cuño desplazado o una letra distinta convierten una moneda corriente en una pieza buscada."),
            ("h", "En los billetes"),
            ("p", "Valen los mismos principios, con matices propios del papel. El estado pesa todavía más: un solo doblez, una mancha o un borde roto bajan mucho el precio, y un billete muy gastado puede valer menos que lo que dice."),
            ("p", "El número de serie también cuenta. Se buscan los que se leen igual al derecho y al revés, los que repiten un mismo dígito, los muy bajos y los que usan solo dos cifras. También los de reposición, que se imprimían para reemplazar hojas falladas y suelen llevar una marca especial."),
            ("p", "Además influyen las firmas de las autoridades, que cambian entre emisiones; las tiradas cortas; los errores de impresión auténticos, como cortes desplazados o tintas dobles; y los billetes de familias ya retiradas o ligados a un momento histórico."),
            ("h", "Todo junto"),
            ("p", "Ningún factor decide solo. Una moneda rara en mal estado puede valer menos que una común impecable, y una pieza de plata sin demanda puede quedarse en su valor de metal. Evaluar una pieza es pesar todo a la vez."),
            ("tip", "Antes de comprar o vender, busca la variante exacta en el catálogo: año, ceca, ensayador y estado cambian el precio más que cualquier otra cosa."),
        ],
    },
    {
        "slug": "conservar-tu-coleccion",
        "num": "04",
        "titulo": "Cómo conservar tu colección",
        "bajada": "Guardar, tocar y registrar: hábitos simples que protegen cada pieza por décadas.",
        "minutos": 4,
        "bloques": [
            ("p", "Conseguir una buena pieza es la mitad del trabajo; la otra mitad es que siga igual dentro de veinte años. Casi todo el daño viene de cómo se guarda y se toca, no del paso del tiempo."),
            ("h", "Al tocarlas"),
            ("p", "Una moneda se sostiene por el canto, entre dos dedos, sobre una superficie blanda. La grasa y el sudor de la piel dejan huellas que con los años se oxidan. Para piezas valiosas conviene usar guantes de algodón o de nitrilo."),
            ("p", "Un billete nunca se dobla, se abrocha ni se sujeta con clips o ligas: cada marca así queda para siempre."),
            ("h", "Dónde guardarlas"),
            ("p", "Para monedas, cápsulas, cartones o álbumes pensados para numismática. Para billetes, fundas de Mylar o de polipropileno. En ambos casos, nada de PVC: ese plástico suelta con el tiempo sustancias que manchan el metal y el papel."),
            ("p", "El lugar importa tanto como el envase: limpio, seco, fresco y lejos del sol directo. La humedad es el enemigo principal, y la luz destiñe los billetes."),
            ("h", "Nunca limpiarlas"),
            ("p", "Es la regla de oro. Frotar, pulir o sumergir una moneda le quita la pátina y deja rayas finas que un coleccionista nota enseguida. Una pieza limpiada pierde buena parte de su valor, aunque brille más."),
            ("h", "Llevar un registro"),
            ("p", "Anota de cada pieza cuándo y dónde la conseguiste, cuánto pagaste y en qué estado estaba. En NumisBol puedes hacerlo en Mi Colección, vinculando cada una a su serie y variante."),
            ("tip", "Si dudas sobre cómo tratar una pieza, déjala como está y consulta antes: casi todo error de conservación es irreversible."),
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
    ("Notafilia", "Estudio y coleccionismo de billetes, vales y otros papeles monetarios."),
    ("Resello", "Marca estampada después de la acuñación para revalidar o cambiar el valor de una pieza."),
    ("Reverso", "Cara opuesta al anverso; suele llevar el valor."),
    ("Sobrefecha", "Fecha regrabada sobre otra anterior en el mismo cuño, como 1854/3."),
    ("Tirada", "Cantidad de monedas acuñadas de un tipo y año."),
    ("Variante", "Versión de una serie que cambia en año, ensayador, ceca o algún detalle del cuño."),
]
