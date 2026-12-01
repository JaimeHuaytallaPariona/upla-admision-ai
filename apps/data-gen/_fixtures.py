"""Listas base sintéticas — apellidos y nombres plausibles para Junín.

Compiladas a partir de nombres y apellidos comunes en Perú, SIN usar
personas específicas. Combinaciones aleatorias generan identidades que suenan
verosímiles pero no corresponden a nadie real.
"""
import sys
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

APELLIDOS_PATERNOS = [
    "Perez", "Rojas", "Torres", "Quispe", "Mamani", "Huamán", "Ccanto",
    "Lavado", "Villena", "Baldeón", "Hinostroza", "Lizana", "Camargo",
    "Soto", "Navarro", "Zambrano", "Paucar", "Ñaupas", "Palomino", "Chávez",
    "Vargas", "Meza", "Yauri", "Astete", "Gonzáles", "Bendezú", "Antezana",
    "Lazo", "Gamarra", "Reyes", "Castro", "Flores", "Ramos", "Sánchez",
    "Vega", "Cornejo", "Espinoza", "Chuquillanqui", "Munguía", "Quintana",
    "Gavilán", "Bustamante", "Taipe", "Aguilar", "Sulca", "Pariona",
    "Yarasca", "Oré", "Mallma", "Nahuincopa",
]

APELLIDOS_MATERNOS = [
    "Villanueva", "Mendoza", "Ortega", "Cárdenas", "Salvatierra", "Chuquimantari",
    "Poma", "Inga", "Veliz", "Peña", "Alanya", "Lazo", "Casas", "Tovar",
    "Rivera", "Lagos", "Palomino", "Carrasco", "Sedano", "Astuhuamán",
    "Barzola", "Gallardo", "Zuñiga", "Guzmán", "Chuco", "Arroyo",
    "De la Cruz", "Hidalgo", "Montes", "Cárdenas", "Ñaupari", "Camarena",
    "Tucto", "Huamani", "Castro", "Tacuri", "Linares", "Prado", "Morales",
    "Álvarez", "Benito", "Cueva", "Cueto", "Blas", "Mosquera", "Osorio",
    "Capcha", "Ramos", "Egúsquiza",
]

NOMBRES_FEMENINOS = [
    "María", "Ana", "Rosa", "Isabel", "Lucía", "Milagros", "Carmen", "Patricia",
    "Fátima", "Elena", "Yesenia", "Katherine", "Nataly", "Diana", "Sofía",
    "Valeria", "Camila", "Nicole", "Yaqui", "Yovana", "Yuliana", "Mirella",
    "Rocío", "Pamela", "Angélica", "Giovanna", "Lizbeth", "Mariella", "Sandra",
    "Marisol", "Flor", "Pilar", "Ximena", "Alejandra", "Daniela", "Ariana",
    "Luciana", "Mariana", "Bianca", "Fiorella", "Melany", "Jessica", "Keila",
    "Gabriela", "Gianella", "Nayeli", "Rosmery", "Yanina", "Mayra", "Vanesa",
]

NOMBRES_MASCULINOS = [
    "José", "Luis", "Carlos", "Juan", "Jorge", "Víctor", "César", "Miguel",
    "Pedro", "Rolando", "Édgar", "Walter", "Marco", "Raúl", "Álvaro", "Diego",
    "Sebastián", "Alejandro", "Fabricio", "Mateo", "Enrique", "Rodrigo",
    "Daniel", "Manuel", "Alberto", "Hugo", "Alex", "Ángel", "Jhonatan",
    "Franco", "Erick", "Kevin", "Brayan", "Ricardo", "Fernando", "Ismael",
    "Christian", "Elvis", "Yuri", "Michael", "Henry", "Giancarlo", "Bruno",
    "Oscar", "Rafael", "Javier", "Gustavo", "Omar", "Edinson", "Renato",
]

# Carreras UPLA agrupadas por canal (del Reglamento 311-2025)
CANALES = {
    "I": {
        "nombre": "Ciencias Económicas y Administrativas",
        "carreras": [
            "Administración", "Administración y Gestión del Talento Humano",
            "Administración y Negocios Internacionales", "Contabilidad y Finanzas",
            "Economía",
        ],
    },
    "II": {
        "nombre": "Ingenierías y Arquitectura",
        "carreras": [
            "Arquitectura", "Ingeniería Civil", "Ingeniería de Sistemas y Computación",
            "Ingeniería Industrial", "Ingeniería Ambiental",
        ],
    },
    "III": {
        "nombre": "Ciencias de la Salud",
        "carreras": [
            "Enfermería", "Farmacia y Bioquímica", "Medicina Veterinaria y Zootecnia",
            "Obstetricia", "Odontología", "Psicología", "Tecnología Médica",
            "Nutrición Humana",
        ],
    },
    "IV": {
        "nombre": "Derecho y Educación",
        "carreras": [
            "Derecho", "Educación Inicial", "Educación Primaria",
        ],
    },
    "V": {
        "nombre": "Medicina Humana",
        "carreras": ["Medicina Humana"],
    },
}

MODALIDADES = [
    ("01-REGULAR", "Postulante Regular", 0.55),
    ("02-SEGUNDA-CARRERA", "Segunda Carrera", 0.05),
    ("03-TRASLADO-EXTERNO", "Traslado Externo", 0.04),
    ("04-TRASLADO-INTERNO", "Traslado Interno", 0.03),
    ("05-PRIMEROS-PUESTOS", "Primeros Puestos", 0.03),
    ("06-DEPORTISTAS", "Deportistas Destacados", 0.01),
    ("07-DISCAPACIDAD", "Personas con Discapacidad", 0.01),
    ("08-EGRESADOS-INSTITUTOS", "Egresados Institutos", 0.03),
    ("09-MAYORES-30", "Mayores de 30", 0.02),
    ("10-PRIMERA-SELECCION", "Primera Selección", 0.18),
    ("11-OFICIALES-FFAA", "Oficiales FF.AA. y FF.PP.", 0.01),
    ("12-SUBOFICIALES-FFAA", "Suboficiales FF.AA. y FF.PP.", 0.01),
    ("13-BECA-OPORTUNIDAD", "Beca Oportunidad (PRONABEC)", 0.03),
]

UBIGEOS_JUNIN = [
    ("120101", "Huancayo", "Huancayo"),
    ("120103", "Chilca", "Huancayo"),
    ("120114", "El Tambo", "Huancayo"),
    ("120115", "Pilcomayo", "Huancayo"),
    ("120109", "Huancán", "Huancayo"),
    ("120401", "Jauja", "Jauja"),
    ("120501", "Junín", "Junín"),
    ("120601", "Satipo", "Satipo"),
    ("120301", "Concepción", "Concepción"),
    ("120201", "Chanchamayo", "Chanchamayo"),
    ("120701", "Tarma", "Tarma"),
    ("120801", "Yauli", "Yauli"),
]

COLEGIOS_JUNIN = [
    ("Santa Isabel", "ESTATAL"),
    ("Mariscal Castilla", "ESTATAL"),
    ("Politécnico Nacional del Centro", "ESTATAL"),
    ("Salesiano Santa Rosa", "PRIVADO"),
    ("La Asunción", "PRIVADO"),
    ("San Antonio de Padua", "PRIVADO"),
    ("Claretiano", "PRIVADO"),
    ("San Jerónimo", "ESTATAL"),
    ("Nuestra Señora del Rosario", "PRIVADO"),
    ("Ramiro Villaverde Lazo", "ESTATAL"),
    ("Pedro Monge Córdova", "ESTATAL"),
    ("Daniel A. Carrión", "ESTATAL"),
    ("Pedro Peralta", "PRIVADO"),
    ("San Antonio de Jicamarca", "PRIVADO"),
    ("Saco Oliveros", "PRIVADO"),
    ("Colegio Andino", "PRIVADO"),
    ("San Vicente de Paul", "PRIVADO"),
]

# Rango seguro de DNIs: 99XXXXXX (RENIEC usa 0-7 como prefijos reales)
DNI_MIN = 99000000
DNI_MAX = 99999999

# Prefijo seguro para telefonos
TEL_PREFIX = "999999"

# Dominio ficticio de emails
EMAIL_DOMAIN = "test.synthetic.upla.local"

# Bancos y patrones de N° de operación
BANCOS = [
    ("BBCP", "BCP"),
    ("BBVA", "BBVA"),
    ("SCB", "Scotiabank"),
    ("BNP", "BNP"),
    ("IBK", "Interbank"),
]

# Montos de admisión por modalidad (soles)
MONTO_BY_MODALIDAD = {
    "01-REGULAR": 150,
    "02-SEGUNDA-CARRERA": 200,
    "03-TRASLADO-EXTERNO": 200,
    "04-TRASLADO-INTERNO": 150,
    "05-PRIMEROS-PUESTOS": 100,
    "06-DEPORTISTAS": 100,
    "07-DISCAPACIDAD": 0,
    "08-EGRESADOS-INSTITUTOS": 180,
    "09-MAYORES-30": 200,
    "10-PRIMERA-SELECCION": 150,
    "11-OFICIALES-FFAA": 150,
    "12-SUBOFICIALES-FFAA": 150,
    "13-BECA-OPORTUNIDAD": 0,
}
