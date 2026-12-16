#!/usr/bin/env python3
"""
Generates:
1. web/data/world-map.json — simplified Natural Earth 110m vector paths for world countries
   (excluding Antarctica) projected onto an 1100x560 SVG viewBox (kept if already built).
2. web/data/world-universities.json — 26 fact-checked global Engineering Physics & Equivalent
   programs across 18 countries and all 6 inhabited continents, including exact vs. equivalent
   justifications, course details, step-by-step admission guides, and local offline campus photos.
3. web/assets/world/<id>-photo.(jpg|png) + <id>.svg — real campus photographs fetched from
   Wikipedia/Wikimedia Commons (stored 100% locally for offline use) + bespoke SVG technical card.
Pure Python stdlib (uses curl -fsSL for macOS TLS trust).
"""

import html
import json
import math
import subprocess
import time
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAP_OUT = ROOT / "web" / "data" / "world-map.json"
UNI_OUT = ROOT / "web" / "data" / "world-universities.json"
WORLD_ASSETS = ROOT / "web" / "assets" / "world"
WORLD_ASSETS.mkdir(parents=True, exist_ok=True)

USER_AGENT = "EngFisicaBrasil/1.9 (https://brunohdmacedo.tech/; contact: brunohdmacedo@gmail.com)"
GEOJSON_URLS = [
    "https://raw.githubusercontent.com/johan/world.geo.json/master/countries.geo.json",
    "https://raw.githubusercontent.com/datasets/geo-countries/master/data/countries.geojson",
]

PROJECTION = {
    "minLon": -180.0,
    "maxLon": 180.0,
    "minLat": -58.0,
    "maxLat": 82.0,
    "width": 1100,
    "height": 560,
    "pad": 12,
}

# Verified official degree names, exact-vs-equivalent classification, detailed admission steps,
# and Wikipedia article titles + Wikimedia fallback queries for real campus photographs.
WORLD_UNIVERSITIES = [
    # ===================== AMÉRICA DO SUL =====================
    {
        "id": "brasil-rede", "acronym": "Brasil (11+)", "name": "Rede Pública Brasileira de Engenharia Física (UFSCar, USP·EEL, UNICAMP, UFRGS, UNILA e +)",
        "city": "São Carlos / Foz do Iguaçu", "country": "Brasil", "iso": "BRA", "flag": "🇧🇷", "continent": "América do Sul",
        "lat": -22.5, "lon": -49.5, "accentColor": "#10b981",
        "matchType": "exact",
        "degreeName": "Bacharelado em Engenharia Física",
        "duration": "5 anos (10 semestres)", "languages": "Português",
        "tuitionNote": "100% Gratuita (Pública)",
        "courseUrl": "https://www.df.ufscar.br/", "admissionUrl": "https://acessounico.mec.gov.br/sisu",
        "equivalenceNote": "Nomenclatura oficial direta no MEC/e-MEC ('Bacharelado em Engenharia Física'), com registro profissional no sistema CREA/CONFEA.",
        "courseDetails": "Graduações públicas de 5 anos (~3.600h a 4.900h) combinando física teórica/experimental avançada, cálculo, materiais, eletrônica, óptica e projeto de engenharia.",
        "admissionSummary": "Ingresso gratuito via SiSU (ENEM), FUVEST (USP), Vestibular UNICAMP (Comvest), Vestibular UFRGS e Seleção Internacional da UNILA.",
        "admissionSteps": [
            "Realize o ENEM (para UFSCar, UFRGS, UNILA, UFLA, UFVJM, UFG, UFMS, UFOPA) ou vestibulares próprios (FUVEST/USP, Comvest/UNICAMP, UFRGS, UEMS).",
            "Verifique os pesos de Matemática e Ciências da Natureza e a reserva de 50% pela Lei de Cotas (escola pública, renda, PPI e PcD).",
            "Estudantes da América Latina e Caribe podem concorrer às vagas internacionais específicas da UNILA em Foz do Iguaçu."
        ],
        "highlights": ["Materiais Avançados", "Fotônica & Óptica", "Instrumentação", "Energia & Nano"],
        "partnerLabs": ["CNPEM / Sirius", "Itaipu / PTI", "Embraer", "Petrobras CENPES", "INPE"],
        "wiki": [("pt", "Universidade_Federal_da_Integração_Latino-Americana"), ("pt", "Universidade_Federal_de_São_Carlos")],
        "commonsQuery": "Universidade Federal de São Carlos campus",
    },
    {
        "id": "uc-chile", "acronym": "UC Chile", "name": "Pontificia Universidad Católica de Chile",
        "city": "Santiago", "country": "Chile", "iso": "CHL", "flag": "🇨🇱", "continent": "América do Sul",
        "lat": -33.498, "lon": -70.614, "accentColor": "#38bdf8",
        "matchType": "exact",
        "degreeName": "Ingeniería Civil — Major en Ingeniería Física",
        "duration": "4–5,5 anos", "languages": "Espanhol",
        "tuitionNote": "Bolsas ANID / Intercâmbio",
        "courseUrl": "https://fisica.uc.cl/", "admissionUrl": "https://admision.uc.cl/",
        "equivalenceNote": "Na UC Chile o currículo de Engenharia usa sistema Major/Minor: o estudante ingressa em Ingeniería Civil e escolhe oficialmente o Major em Ingeniería Física (Licenciado en Ciencias de la Ingeniería).",
        "courseDetails": "Integra física moderna, mecânica quântica, eletromagnetismo e ciência de materiais com engenharia elétrica/mecânica e sistemas de controle no Campus San Joaquín.",
        "admissionSummary": "Ingresso por prova nacional PAES (Chile), admissão especial internacional ou intercâmbio acadêmico (CINDA / convênios com universidades brasileiras).",
        "admissionSteps": [
            "Para graduação completa: candidate-se pela Admisión Especial Internacional (diploma do ensino médio + histórico + exame/entrevista) ou via PAES.",
            "Para intercâmbio de 1–2 semestres: inscreva-se pelo escritório de Relações Internacionais da sua universidade brasileira (convênios UC).",
            "Escolha o Major en Ingeniería Física dentro da Escuela de Ingeniería."
        ],
        "highlights": ["Astrofísica Instrumental", "Óptica Quântica", "Materiais", "Energia Solar"],
        "partnerLabs": ["Observatórios ESO / ALMA", "Instituto Milenio MIRO", "Codelco P&D"],
        "wiki": [("en", "Pontifical_Catholic_University_of_Chile"), ("es", "Pontificia_Universidad_Católica_de_Chile")],
        "commonsQuery": "Pontificia Universidad Catolica de Chile San Joaquin",
    },
    {
        "id": "unal-medellin", "acronym": "UNAL", "name": "Universidad Nacional de Colombia (Sede Medellín)",
        "city": "Medellín", "country": "Colômbia", "iso": "COL", "flag": "🇨🇴", "continent": "América do Sul",
        "lat": 6.262, "lon": -75.577, "accentColor": "#f59e0b",
        "matchType": "exact",
        "degreeName": "Pregrado en Ingeniería Física",
        "duration": "5 anos (~170 créditos)", "languages": "Espanhol",
        "tuitionNote": "Pública (taxas sociais)",
        "courseUrl": "https://ciencias.medellin.unal.edu.co/", "admissionUrl": "https://admisiones.unal.edu.co/",
        "equivalenceNote": "Nomenclatura oficial direta ('Pregrado en Ingeniería Física') oferecida pela Facultad de Ciencias da UNAL Medellín, referência histórica na América Latina.",
        "courseDetails": "Currículo de 10 semestres (~170–173 créditos) focado em óptica moderna, fotônica, novos materiais, instrumentação biomédica e modelagem computacional, com opção de Maestría en Ingeniería Física.",
        "admissionSummary": "Ingresso via exame próprio de admissão da UNAL (2 vezes ao ano) ou programas de mobilidade internacional latino-americana.",
        "admissionSteps": [
            "Inscreva-se no processo semestral da Dirección Nacional de Admisiones (admisiones.unal.edu.co).",
            "Realize a prova geral da UNAL (Matemática, Ciências Naturais, Análise Textual e Imagem).",
            "Para intercâmbio a partir do Brasil, utilize os acordos bilaterais da ORI (Oficina de Relaciones Interinstitucionales)."
        ],
        "highlights": ["Nanotecnologia", "Óptica & Processamento", "Instrumentação Biomédica", "Plasma"],
        "partnerLabs": ["Ruta N Medellín", "Centro de Excelencia en Nuevos Materiales", "EPM"],
        "wiki": [("es", "Universidad_Nacional_de_Colombia_sede_Medellín"), ("en", "National_University_of_Colombia_at_Medellín")],
        "commonsQuery": "Universidad Nacional de Colombia Medellin campus",
    },
    {
        "id": "uni-lima", "acronym": "UNI Peru", "name": "Universidad Nacional de Ingeniería",
        "city": "Lima", "country": "Peru", "iso": "PER", "flag": "🇵🇪", "continent": "América do Sul",
        "lat": -12.019, "lon": -77.049, "accentColor": "#ef4444",
        "matchType": "exact",
        "degreeName": "Ingeniería Física (Acreditação ABET)",
        "duration": "5 anos (10 ciclos)", "languages": "Espanhol",
        "tuitionNote": "Pública Gratuita",
        "courseUrl": "https://fc.uni.edu.pe/", "admissionUrl": "https://admision.uni.edu.pe/",
        "equivalenceNote": "Nomenclatura oficial direta ('Ingeniería Física') ministrada pela Facultad de Ciencias da UNI com acreditação internacional de engenharia ABET.",
        "courseDetails": "Formação rigorosa em física experimental, matemática e química aplicada, com ênfases em instrumentação avançada, energias renováveis, física médica e ciência dos materiais.",
        "admissionSummary": "Ingresso pelo exigente Concurso de Admisión UNI (3 provas: Aptidão, Matemática e Física/Química) ou convênios de mobilidade sul-americana.",
        "admissionSteps": [
            "Acompanhe o edital semestral (fevereiro/agosto) em admision.uni.edu.pe.",
            "Prepare-se para as 3 etapas presenciais de admissão (Física e Matemática têm alto peso).",
            "Para mobilidade/pós, verifique convênios sul-americanos via Facultad de Ciencias."
        ],
        "highlights": ["Energias Renováveis", "Física de Materiais", "Física Médica", "Instrumentação"],
        "partnerLabs": ["IPEN Peru", "IGP (Instituto Geofísico)", "Centros de Energia Solar"],
        "wiki": [("en", "National_University_of_Engineering"), ("es", "Universidad_Nacional_de_Ingeniería_(Perú)")],
        "commonsQuery": "Universidad Nacional de Ingenieria Lima",
    },
    {
        "id": "balseiro-ar", "acronym": "Balseiro", "name": "Instituto Balseiro (UNCUYO / CNEA)",
        "city": "Bariloche", "country": "Argentina", "iso": "ARG", "flag": "🇦🇷", "continent": "América do Sul",
        "lat": -41.122, "lon": -71.409, "accentColor": "#60a5fa",
        "matchType": "equivalent",
        "degreeName": "Licenciatura en Física / Ingeniería Nuclear, Mecánica ou Telecomunicaciones",
        "duration": "3,5 anos (entra no 3º ano)", "languages": "Espanhol",
        "tuitionNote": "Gratuita + Bolsa Integral CNEA",
        "courseUrl": "https://www.ib.edu.ar/", "admissionUrl": "https://www.ib.edu.ar/ingreso/",
        "equivalenceNote": "NÃO possui graduação com o nome 'Ingeniería Física'; equivale pelo modelo único que integra física experimental pesada e engenharias de fronteira (Nuclear, Telecomunicações e Mecânica) dentro do Centro Atómico Bariloche.",
        "courseDetails": "Os alunos entram no 3º ano após cursar 2 anos de exatas/engenharia em outra universidade (inclusive no Brasil!). Turmas pequenas, dedicação exclusiva em laboratórios da CNEA e bolsa integral.",
        "admissionSummary": "Exame de admissão anual em Matemática e Física (realizado também para estrangeiros da América Latina), seguido de entrevista; 100% dos aprovados recebem bolsa CNEA.",
        "admissionSteps": [
            "Conclua os 2 primeiros anos de Engenharia Física ou Física em sua universidade (cálculos, álgebra linear e físicas básicas).",
            "Inscreva-se no edital anual (março–abril) em ib.edu.ar/ingreso/ e faça a prova de Matemática e Física.",
            "Se aprovado na prova e entrevista, mude-se para Bariloche com bolsa mensal e moradia estudantil."
        ],
        "highlights": ["Engenharia Nuclear", "Criogenia & Supercond.", "Telecom & Óptica", "Materiais"],
        "partnerLabs": ["Centro Atómico Bariloche (CNEA)", "INVAP (Satélites & Reatores)"],
        "wiki": [("en", "Balseiro_Institute"), ("es", "Instituto_Balseiro")],
        "commonsQuery": "Instituto Balseiro Bariloche",
    },
    # ===================== AMÉRICA DO NORTE =====================
    {
        "id": "stanford-us", "acronym": "Stanford", "name": "Stanford University",
        "city": "Stanford, CA", "country": "Estados Unidos", "iso": "USA", "flag": "🇺🇸", "continent": "América do Norte",
        "lat": 37.427, "lon": -122.169, "accentColor": "#ef4444",
        "matchType": "exact",
        "degreeName": "B.S. in Engineering Physics",
        "duration": "4 anos", "languages": "Inglês",
        "tuitionNote": "Privada (Financial Aid / Bolsas)",
        "courseUrl": "https://engineering.stanford.edu/", "admissionUrl": "https://admission.stanford.edu/",
        "equivalenceNote": "Nomenclatura oficial direta ('Bachelor of Science in Engineering Physics') na School of Engineering de Stanford, integrando Física Aplicada e Engenharias.",
        "courseDetails": "Currículo de 4 anos com núcleo rigoroso de Física Quântica, Eletromagnetismo e Mecânica Estatística combinado a especializações em Fotônica, Aeroespacial, Semicondutores ou Computação.",
        "admissionSummary": "Admissão holística internacional via Common App (histórico escolar, redações, cartas de recomendação e testes opcionais/SAT), com bolsas baseadas em necessidade financeira.",
        "admissionSteps": [
            "Inscreva-se via Common App (novembro para Restrictive Early Action ou janeiro para Regular Decision).",
            "Envie histórico escolar traduzido, cartas de recomendação de professores, redações pessoais e proficiência em inglês.",
            "Solicite International Financial Aid (CSS Profile) caso precise de bolsa parcial ou integral."
        ],
        "highlights": ["Física Quântica Aplicada", "Fotônica & Lasers", "Semicondutores", "Energia"],
        "partnerLabs": ["SLAC National Accelerator Lab", "Stanford Nano Shared Facilities", "Silicon Valley"],
        "wiki": [("en", "Stanford_University")],
        "commonsQuery": "Stanford University Main Quad",
    },
    {
        "id": "cornell-us", "acronym": "Cornell AEP", "name": "Cornell University — Applied & Engineering Physics",
        "city": "Ithaca, NY", "country": "Estados Unidos", "iso": "USA", "flag": "🇺🇸", "continent": "América do Norte",
        "lat": 42.453, "lon": -76.473, "accentColor": "#f97316",
        "matchType": "exact",
        "degreeName": "B.S. in Engineering Physics (School of AEP)",
        "duration": "4 anos", "languages": "Inglês",
        "tuitionNote": "Privada (Financial Aid)",
        "courseUrl": "https://www.aep.cornell.edu/", "admissionUrl": "https://admissions.cornell.edu/",
        "equivalenceNote": "Nomenclatura oficial direta ('B.S. in Engineering Physics') na renomada School of Applied and Engineering Physics (AEP), historicamente ranqueada no topo dos EUA.",
        "courseDetails": "Combina física matemática, mecânica quântica, óptica e eletrônica de precisão com acesso direto à sala limpa Cornell NanoScale Facility (CNF) e ao síncrotron CHESS.",
        "admissionSummary": "Admissão para o College of Engineering via Common App (com afiliação ao major de Engineering Physics no 2º ano) ou Mestrado Profissional (M.Eng. Engineering Physics).",
        "admissionSteps": [
            "Candidate-se ao Cornell College of Engineering pelo Common App (Early Decision em nov. ou Regular em jan.).",
            "Apresente forte histórico em Matemática/Física, TOEFL/IELTS e cartas de recomendação.",
            "Para quem já é graduado no Brasil, há também o M.Eng. (1 ano) e PhD direto em Applied Physics."
        ],
        "highlights": ["Nanofabricação", "Biofísica & Microscopia", "Física de Plasma", "Aceleradores"],
        "partnerLabs": ["Cornell NanoScale Facility (CNF)", "CHESS Synchrotron", "IBM / Intel"],
        "wiki": [("en", "Cornell_University")],
        "commonsQuery": "Cornell University McGraw Tower",
    },
    {
        "id": "berkeley-us", "acronym": "UC Berkeley", "name": "University of California, Berkeley",
        "city": "Berkeley, CA", "country": "Estados Unidos", "iso": "USA", "flag": "🇺🇸", "continent": "América do Norte",
        "lat": 37.871, "lon": -122.259, "accentColor": "#3b82f6",
        "matchType": "exact",
        "degreeName": "B.S. in Engineering Physics",
        "duration": "4 anos", "languages": "Inglês",
        "tuitionNote": "Pública Estadual (taxas int.)",
        "courseUrl": "https://engineeringscience.berkeley.edu/engineering-physics/", "admissionUrl": "https://admissions.berkeley.edu/",
        "equivalenceNote": "Nomenclatura oficial direta ('B.S. in Engineering Physics') oferecida pelo Engineering Science Program do College of Engineering da UC Berkeley.",
        "courseDetails": "Conecta o College of Engineering ao Departamento de Física e ao Lawrence Berkeley National Lab, com forte pesquisa em materiais quânticos, semicondutores e fusão.",
        "admissionSummary": "Inscrição pelo portal próprio UC Application (prazo em novembro para ingresso no outono seguinte); foco em excelência acadêmica em exatas e projetos científicos.",
        "admissionSteps": [
            "Preencha o UC Application (outubro–novembro) selecionando Engineering Physics no College of Engineering.",
            "Comprove proficiência em inglês (TOEFL/IELTS) e envie as 4 respostas pessoais (Personal Insight Questions).",
            "Para pós-graduação/pesquisa sanduíche, consulte bolsas CAPES/FAPESP/Fulbright."
        ],
        "highlights": ["Materiais Quânticos", "Microeletrônica", "Fusão & Plasma", "Nanociência"],
        "partnerLabs": ["Lawrence Berkeley National Lab (LBNL)", "Molecular Foundry", "NVIDIA / Apple"],
        "wiki": [("en", "University_of_California,_Berkeley")],
        "commonsQuery": "UC Berkeley Sather Tower Campanile",
    },
    {
        "id": "caltech-us", "acronym": "Caltech", "name": "California Institute of Technology",
        "city": "Pasadena, CA", "country": "Estados Unidos", "iso": "USA", "flag": "🇺🇸", "continent": "América do Norte",
        "lat": 34.137, "lon": -118.125, "accentColor": "#fb923c",
        "matchType": "equivalent",
        "degreeName": "B.S. in Applied Physics / Engineering & Applied Science (EAS)",
        "duration": "4 anos", "languages": "Inglês",
        "tuitionNote": "Privada (Need-based Aid)",
        "courseUrl": "https://aphms.caltech.edu/", "admissionUrl": "https://www.admissions.caltech.edu/",
        "equivalenceNote": "Na graduação do Caltech o título oficial é 'Applied Physics' ou 'Engineering and Applied Science (EAS)' (e não 'Engineering Physics' isolado), mas a grade é integralmente equivalente ao unir física quântica, fotônica e engenharia de dispositivos.",
        "courseDetails": "Turmas muito reduzidas, base matemática e física entre as mais intensas do mundo, pesquisa de iniciação científica (SURF) obrigatória e integração direta com o NASA JPL.",
        "admissionSummary": "Admissão altamente seletiva via Common App ou QuestBridge, com foco profundo em olimpíadas científicas, pesquisa prévia e domínio de cálculo/física.",
        "admissionSteps": [
            "Inscreva-se via Common App (Restrictive Early Action em nov. ou Regular em jan.) com ênfase em projetos STEM.",
            "Envie recomendações de professores de Matemática/Física e histórico escolar completo.",
            "Solicite Financial Aid internacional se necessário (Caltech atende 100% da necessidade demonstrada dos admitidos)."
        ],
        "highlights": ["Óptica Quântica", "Nanofotônica", "Aeroespacial & Sensores", "Supercondutores"],
        "partnerLabs": ["NASA Jet Propulsion Laboratory (JPL)", "Kavli Nanoscience Institute", "LIGO"],
        "wiki": [("en", "California_Institute_of_Technology")],
        "commonsQuery": "Caltech Beckman Auditorium",
    },
    {
        "id": "ubc-ca", "acronym": "UBC", "name": "University of British Columbia",
        "city": "Vancouver", "country": "Canadá", "iso": "CAN", "flag": "🇨🇦", "continent": "América do Norte",
        "lat": 49.260, "lon": -123.246, "accentColor": "#06b6d4",
        "matchType": "exact",
        "degreeName": "B.A.Sc. in Engineering Physics",
        "duration": "5 anos (com Co-op remunerado)", "languages": "Inglês",
        "tuitionNote": "Pública (Co-op ajuda a custear)",
        "courseUrl": "https://www.engphys.ubc.ca/", "admissionUrl": "https://you.ubc.ca/",
        "equivalenceNote": "Nomenclatura oficial direta ('Bachelor of Applied Science in Engineering Physics'), acreditado pela Engineers Canada e famoso pelo laboratório prático de robótica e projetos.",
        "courseDetails": "Duração de 5 anos incluindo 16 meses obrigatórios de estágio remunerado (Co-op) em empresas/laboratórios, além de cursos práticos de design de robôs, fotônica e física teórica.",
        "admissionSummary": "Ingresso inicial no 1º ano comum de Applied Science (Engineering) via portal you.ubc.ca, seguido de seleção interna competitiva (média + entrevista) para Engineering Physics no 2º ano.",
        "admissionSteps": [
            "Candidate-se ao Bachelor of Applied Science (Engineering) em you.ubc.ca até janeiro.",
            "Comprove proficiência em inglês (IELTS/TOEFL) e bom desempenho em Física, Química e Matemática no Ensino Médio.",
            "Ao fim do 1º ano comum na UBC, aplique para a especialização Engineering Physics."
        ],
        "highlights": ["Robótica & Controle", "Fotônica & Quântica", "Sistemas Embarcados", "Aceleradores"],
        "partnerLabs": ["TRIUMF (Física de Partículas)", "D-Wave Quantum", "Stewart Blusson QMI"],
        "wiki": [("en", "University_of_British_Columbia")],
        "commonsQuery": "University of British Columbia Vancouver campus",
    },
    {
        "id": "utoronto-ca", "acronym": "U of T", "name": "University of Toronto (EngSci — Physics)",
        "city": "Toronto", "country": "Canadá", "iso": "CAN", "flag": "🇨🇦", "continent": "América do Norte",
        "lat": 43.662, "lon": -79.395, "accentColor": "#818cf8",
        "matchType": "exact",
        "degreeName": "B.A.Sc. Engineering Science — Engineering Physics Major",
        "duration": "4 anos (+1 ano PEY Co-op opcional)", "languages": "Inglês",
        "tuitionNote": "Pública (Bolsas Lester B. Pearson)",
        "courseUrl": "https://engsci.utoronto.ca/", "admissionUrl": "https://discover.engineering.utoronto.ca/",
        "equivalenceNote": "O programa 'Engineering Science' (EngSci) possui oficialmente o 'Engineering Physics Major' nos dois anos finais, acreditado em engenharia no Canadá.",
        "courseDetails": "2 anos de núcleo científico avançado (Foundation Years) + 2 anos de especialização no Major de Engineering Physics (quântica, fotônica, astrofísica instrumental e dispositivos).",
        "admissionSummary": "Candidatura via OUAC (Ontario Universities' Application Centre) + perfil extracurricular online; estudantes brasileiros podem concorrer à bolsa integral Lester B. Pearson.",
        "admissionSteps": [
            "Aplique via OUAC escolhendo Engineering Science na University of Toronto (prazo entre nov. e jan.).",
            "Complete o Online Student Profile (entrevista gravada + atividades extracurriculares) e envie IELTS/TOEFL.",
            "Para bolsa integral, solicite indicação da sua escola para o Lester B. Pearson International Scholarship."
        ],
        "highlights": ["Computação Quântica", "Física Médica", "Aeroespacial", "Fotônica"],
        "partnerLabs": ["Xanadu Quantum", "Perimeter Institute (parceria)", "Vector Institute"],
        "wiki": [("en", "University_of_Toronto")],
        "commonsQuery": "University of Toronto University College",
    },
    {
        "id": "tec-monterrey", "acronym": "Tec MTY", "name": "Tecnológico de Monterrey",
        "city": "Monterrey", "country": "México", "iso": "MEX", "flag": "🇲🇽", "continent": "América do Norte",
        "lat": 25.651, "lon": -100.289, "accentColor": "#22c55e",
        "matchType": "exact",
        "degreeName": "Ingeniería Física Industrial (IFI) / B.S. in Engineering Physics",
        "duration": "4 anos (modelo Tec21)", "languages": "Espanhol / Inglês",
        "tuitionNote": "Privada (Bolsas de Talento)",
        "courseUrl": "https://tec.mx/es/innovacion-y-transformacion/ingeniero-fisico-industrial", "admissionUrl": "https://tec.mx/es/admisiones",
        "equivalenceNote": "Nomenclatura oficial direta ('Ingeniería Física Industrial' / 'B.S. in Engineering Physics'), com forte orientação a inovação tecnológica e parceria empresarial.",
        "courseDetails": "Modelo Tec21 de 8 semestres baseado em desafios reais com empresas, cobrindo óptica, materiais, energia, nanotecnologia e modelagem matemática aplicada.",
        "admissionSummary": "Admissão própria online (avaliação PAA/aptidão + currículo + entrevista) e ampla rede de intercâmbio com universidades brasileiras.",
        "admissionSteps": [
            "Crie sua candidatura em tec.mx/es/admisiones e envie histórico escolar + currículo de atividades.",
            "Realize a prova de aptidão acadêmica (PAA) ou apresente SAT equivalente.",
            "Solicite bolsa de talento acadêmico/liderança ou participe de intercâmbio semestral."
        ],
        "highlights": ["Fotônica Industrial", "Energia & Sustentabilidade", "Materiais", "Ciência de Dados"],
        "partnerLabs": ["Centro de Óptica Aplicada", "Indústria Automotiva & Aeroespacial MX"],
        "wiki": [("en", "Monterrey_Institute_of_Technology_and_Higher_Education")],
        "commonsQuery": "Tecnologico de Monterrey Rectoria",
    },
    # ===================== EUROPA =====================
    {
        "id": "ist-lisboa", "acronym": "IST Lisboa", "name": "Instituto Superior Técnico — Universidade de Lisboa",
        "city": "Lisboa", "country": "Portugal", "iso": "PRT", "flag": "🇵🇹", "continent": "Europa",
        "lat": 38.736, "lon": -9.139, "accentColor": "#14b8a6",
        "matchType": "exact",
        "degreeName": "Licenciatura em Engenharia Física Tecnológica (LEFT) + Mestrado (MEFT)",
        "duration": "3 + 2 anos (180 + 120 ECTS)", "languages": "Português / Inglês",
        "tuitionNote": "Pública (aceita ENEM)",
        "courseUrl": "https://fenix.tecnico.ulisboa.pt/cursos/left", "admissionUrl": "https://tecnico.ulisboa.pt/pt/ensino/estudar-no-tecnico/concursos-de-acesso/",
        "equivalenceNote": "Nomenclatura oficial direta em língua portuguesa ('Engenharia Física Tecnológica' — LEFT/MEFT), uma das graduações mais prestigiadas e concorridas de Portugal.",
        "courseDetails": "Estrutura de Bolonha: 3 anos de Licenciatura (180 ECTS) com física avançada, eletrônica, programação e laboratórios + 2 anos de Mestrado (MEFT) com forte atuação no CERN e fusão nuclear (IPFN).",
        "admissionSummary": "Estudantes brasileiros podem ingressar diretamente com a nota do ENEM através do Concurso Especial para Estudantes Internacionais do IST/ULisboa.",
        "admissionSteps": [
            "Realize o ENEM (as notas de Matemática e Ciências da Natureza têm peso principal na fórmula de ingresso).",
            "Acompanhe o edital do Estatuto do Estudante Internacional no portal do Técnico Lisboa (geralmente jan.–mar.).",
            "Caso já tenha cidadania europeia, concorra pelo Concurso Nacional de Acesso português (DGES)."
        ],
        "highlights": ["Fusão Nuclear & Plasma", "Física de Partículas", "Fotônica & Lasers", "Quântica"],
        "partnerLabs": ["IPFN (Fusão / ITER)", "LIP / CERN", "INESC Microsistemas e Nanotecnologias"],
        "wiki": [("en", "Instituto_Superior_Técnico"), ("pt", "Instituto_Superior_Técnico")],
        "commonsQuery": "Instituto Superior Tecnico Lisboa Alameda",
    },
    {
        "id": "ucoimbra-pt", "acronym": "U. Coimbra", "name": "Universidade de Coimbra (FCTUC)",
        "city": "Coimbra", "country": "Portugal", "iso": "PRT", "flag": "🇵🇹", "continent": "Europa",
        "lat": 40.207, "lon": -8.426, "accentColor": "#f59e0b",
        "matchType": "exact",
        "degreeName": "Licenciatura em Engenharia Física (LEF) + Mestrado (MEF)",
        "duration": "3 + 2 anos (180 + 120 ECTS)", "languages": "Português / Inglês",
        "tuitionNote": "Pública (aceita ENEM)",
        "courseUrl": "https://www.uc.pt/fctuc/df/", "admissionUrl": "https://www.uc.pt/candidatos-internacionais/",
        "equivalenceNote": "Nomenclatura oficial direta ('Licenciatura em Engenharia Física' — LEF), ministrada pela Faculdade de Ciências e Tecnologia da Universidade de Coimbra.",
        "courseDetails": "180 ECTS na Licenciatura (6 semestres) cobrindo física clássica/moderna, instrumentação nuclear, detectores de radiação, computação e materiais, com continuidade no Mestrado (MEF).",
        "admissionSummary": "A Universidade de Coimbra foi pioneira em aceitar o ENEM para estudantes brasileiros (1ª, 2ª e 3ª fases de candidatura online).",
        "admissionSteps": [
            "Utilize sua nota do ENEM dos últimos 3 anos (verifique nota mínima em Matemática e Ciências da Natureza).",
            "Submeta a candidatura 100% online em uc.pt/candidatos-internacionais/ (fases entre jan. e jul.).",
            "Também possui convênios ativos de mobilidade de graduação com diversas universidades federais brasileiras."
        ],
        "highlights": ["Instrumentação Nuclear", "Detectores de Radiação", "Materiais", "Física Médica"],
        "partnerLabs": ["LIP Coimbra / CERN", "CFisUC", "ESA (Agência Espacial Europeia)"],
        "wiki": [("en", "University_of_Coimbra"), ("pt", "Universidade_de_Coimbra")],
        "commonsQuery": "Universidade de Coimbra Patio das Escolas",
    },
    {
        "id": "eth-zurich", "acronym": "ETH Zürich", "name": "ETH Zürich — Swiss Federal Institute of Technology",
        "city": "Zurique", "country": "Suíça", "iso": "CHE", "flag": "🇨🇭", "continent": "Europa",
        "lat": 47.376, "lon": 8.548, "accentColor": "#38bdf8",
        "matchType": "equivalent",
        "degreeName": "B.Sc. in Physik + M.Sc. Quantum Engineering / Physics",
        "duration": "3 + 2 anos (180 + 120 ECTS)", "languages": "Alemão (BSc) / Inglês (MSc)",
        "tuitionNote": "Pública (~CHF 1.500/ano)",
        "courseUrl": "https://www.phys.ethz.ch/", "admissionUrl": "https://ethz.ch/en/studies.html",
        "equivalenceNote": "A ETH Zürich não oferece graduação intitulada 'Engineering Physics'; o caminho equivalente é o rigoroso B.Sc. in Physik (em alemão) seguido do M.Sc. in Quantum Engineering ou M.Sc. Physics (em inglês), que integram física aplicada e engenharia elétrica/materiais.",
        "courseDetails": "Instituição de Albert Einstein. Base matemática/experimental de altíssimo nível no B.Sc. (180 ECTS) e mestrados internacionais em Engenharia Quântica, Fotônica e Materiais.",
        "admissionSummary": "Para B.Sc.: exige proficiência C1 em alemão + exame de admissão ETH (para diplomas do ensino médio brasileiro). Para M.Sc.: candidatura em inglês com graduação em Engenharia Física/Física.",
        "admissionSteps": [
            "Para graduação (B.Sc.): obtenha certificado C1 de alemão (Goethe/TestDaF) e prepare-se para o ETH Entrance Exam.",
            "Para mestrado (M.Sc. Quantum Engineering / Physics — caminho mais comum para brasileiros): aplique em novembro–dezembro com diploma de Eng. Física, histórico, GRE/TOEFL e cartas.",
            "Bolsas de excelência (ESOP) estão disponíveis para candidatos ao mestrado."
        ],
        "highlights": ["Engenharia Quântica", "Nanofotônica", "Física de Materiais", "Aceleradores"],
        "partnerLabs": ["CERN (Genebra)", "Paul Scherrer Institut (PSI)", "IBM Research Zürich"],
        "wiki": [("en", "ETH_Zurich")],
        "commonsQuery": "ETH Zurich Hauptgebaude",
    },
    {
        "id": "imperial-uk", "acronym": "Imperial", "name": "Imperial College London",
        "city": "Londres", "country": "Reino Unido", "iso": "GBR", "flag": "🇬🇧", "continent": "Europa",
        "lat": 51.498, "lon": -0.174, "accentColor": "#60a5fa",
        "matchType": "equivalent",
        "degreeName": "BSc / MSci Physics (Acreditado IOP)",
        "duration": "3 anos (BSc) ou 4 anos (MSci)", "languages": "Inglês",
        "tuitionNote": "Bolsas Chevening / President's",
        "courseUrl": "https://www.imperial.ac.uk/physics/", "admissionUrl": "https://www.imperial.ac.uk/study/apply/",
        "equivalenceNote": "No Reino Unido o título autônomo 'Engineering Physics' é raro; o MSci Physics do Imperial (acreditado pelo Institute of Physics) equivale pelo foco intensivo em fotônica, fusão/plasma, instrumentação e engenharia aplicada.",
        "courseDetails": "Programa de 3 ou 4 anos no Blackett Laboratory (South Kensington) com forte carga de laboratórios avançados, computação científica e especializações em lasers, plasma e quântica.",
        "admissionSummary": "Candidatura de graduação via sistema UCAS (com A-Levels/IB ou Foundation Year para ensino médio brasileiro) + teste ESAT; pós-graduação (MSc Optics & Photonics / Quantum) direta pelo portal do Imperial.",
        "admissionSteps": [
            "Para graduação: aplique via UCAS (até janeiro) com qualificação equivalente (IB/A-Levels ou ano universitário) + IELTS.",
            "Realize o exame de admissão ESAT (Engineering and Science Admissions Test).",
            "Para graduados brasileiros: considere o MSc Optics and Photonics ou MSc Quantum Fields & Fundamental Forces."
        ],
        "highlights": ["Fusão & Plasma", "Fotônica", "Computação Quântica", "Finanças Quantitativas"],
        "partnerLabs": ["UKAEA / JET Fusion", "CERN", "Blackett Laboratory"],
        "wiki": [("en", "Imperial_College_London")],
        "commonsQuery": "Imperial College London Queen's Tower",
    },
    {
        "id": "tum-munich", "acronym": "TU Munich", "name": "Technical University of Munich (TUM)",
        "city": "Munique", "country": "Alemanha", "iso": "DEU", "flag": "🇩🇪", "continent": "Europa",
        "lat": 48.262, "lon": 11.668, "accentColor": "#0ea5e9",
        "matchType": "equivalent",
        "degreeName": "B.Sc. Physik (3a) + M.Sc. Applied and Engineering Physics (2a)",
        "duration": "3 + 2 anos (180 + 120 ECTS)", "languages": "Alemão (BSc) / Inglês (MSc)",
        "tuitionNote": "Pública (Bolsas DAAD)",
        "courseUrl": "https://www.ph.nat.tum.de/", "admissionUrl": "https://www.tum.de/en/studies/application",
        "equivalenceNote": "Na graduação o título é B.Sc. Physik (com módulos técnicos 'Technische Grundlagen'), mas a TUM oferece oficialmente o mestrado 'M.Sc. Applied and Engineering Physics' (em inglês) — equivalência plena à Engenharia Física.",
        "courseDetails": "Sediada no campus científico de Garching (Munique), ao lado de institutos Max Planck e do reator de pesquisa FRM II, unindo semicondutores, lasers, fusão nuclear e biofísica.",
        "admissionSummary": "Para B.Sc.: exige Studienkolleg (ou 1 ano de graduação no Brasil) + alemão C1. Para o M.Sc. Applied and Engineering Physics: candidatura direta em inglês com graduação em Engenharia Física.",
        "admissionSteps": [
            "Para B.Sc.: verifique equivalência no banco Anabin (1 ano de faculdade no Brasil dispensa Studienkolleg) + certificado de alemão.",
            "Para o M.Sc. Applied & Engineering Physics (em inglês): aplique pelo portal TUMonline (março–maio) com histórico e ementas.",
            "Pesquise bolsas do DAAD (Serviço Alemão de Intercâmbio Acadêmico) e isenções de taxa internacional."
        ],
        "highlights": ["Semicondutores", "Fusão Nuclear (IPP)", "Biofísica", "Nêutrons & Materiais"],
        "partnerLabs": ["Max Planck Institute (IPP/MPQ)", "FRM II Reactor", "Siemens / Infineon / BMW"],
        "wiki": [("en", "Technical_University_of_Munich")],
        "commonsQuery": "Technical University of Munich Garching",
    },
    {
        "id": "rwth-aachen", "acronym": "RWTH Aachen", "name": "RWTH Aachen University",
        "city": "Aachen", "country": "Alemanha", "iso": "DEU", "flag": "🇩🇪", "continent": "Europa",
        "lat": 50.778, "lon": 6.060, "accentColor": "#818cf8",
        "matchType": "equivalent",
        "degreeName": "B.Sc. Physics (6 sem.) + M.Sc. Physics (4 sem.)",
        "duration": "3 + 2 anos", "languages": "Alemão (BSc) / Inglês (MSc)",
        "tuitionNote": "Pública Gratuita (sem anuidade)",
        "courseUrl": "https://www.physik.rwth-aachen.de/", "admissionUrl": "https://www.rwth-aachen.de/cms/root/studium/Vor-dem-Studium/Bewerbung-um-einen-Studienplatz/",
        "equivalenceNote": "O curso de graduação chama-se 'B.Sc. Physics' (não 'Engineering Physics'), mas por estar na maior universidade técnica da Alemanha (RWTH) e integrado ao Fraunhofer ILT e FZ Jülich, possui forte perfil tecnológico equivalente.",
        "courseDetails": "Sem cobrança de mensalidade mesmo para estudantes internacionais (apenas taxa semestral de transporte). Forte em estado sólido, lasers industriais, nanoeletrônica e supercomputação.",
        "admissionSummary": "Ingresso gratuito via portal RWTHonline (com 1 ano de graduação no Brasil + alemão para B.Sc., ou direto em inglês para o M.Sc. Physics).",
        "admissionSteps": [
            "Verifique reconhecimento do diploma/histórico (1 ano de Engenharia Física no Brasil habilita entrada direta no B.Sc.).",
            "Para o M.Sc. Physics (100% em inglês): candidate-se até 1º de março (semestre de inverno) com TOEFL/IELTS e GRE.",
            "Pague apenas a contribuição semestral estudantil (~€300, que inclui transporte público)."
        ],
        "highlights": ["Tecnologia Laser", "Física do Estado Sólido", "Supercomputação", "Nanoeletrônica"],
        "partnerLabs": ["Fraunhofer ILT (Lasers)", "Forschungszentrum Jülich", "CERN"],
        "wiki": [("en", "RWTH_Aachen_University")],
        "commonsQuery": "RWTH Aachen Hauptgebaude",
    },
    {
        "id": "kth-sweden", "acronym": "KTH", "name": "KTH Royal Institute of Technology",
        "city": "Estocolmo", "country": "Suécia", "iso": "SWE", "flag": "🇸🇪", "continent": "Europa",
        "lat": 59.349, "lon": 18.070, "accentColor": "#2563eb",
        "matchType": "exact",
        "degreeName": "Civilingenjör i Teknisk Fysik (Engineering Physics — CTFYS)",
        "duration": "5 anos integrados (300 ECTS)", "languages": "Sueco (BSc) / Inglês (MSc)",
        "tuitionNote": "Bolsas Swedish Institute / KTH",
        "courseUrl": "https://www.kth.se/en/studies/master/engineering-physics", "admissionUrl": "https://www.kth.se/en/studies/master/how-to-apply",
        "equivalenceNote": "Nomenclatura oficial direta na Suécia ('Teknisk Fysik' = Engineering Physics), um dos programas mais antigos e prestigiados do mundo (300 ECTS integrados).",
        "courseDetails": "3 anos de ciclo básico (180 ECTS, em sueco) + 2 anos de Mestrado em Engineering Physics (120 ECTS, 100% em inglês) com trilhas em Fotônica, Teórica, Biomédica e Subatômica.",
        "admissionSummary": "Para estudantes internacionais/brasileiros, o ingresso mais direto é no M.Sc. Engineering Physics (em inglês) via portal nacional UniversityAdmissions.se.",
        "admissionSteps": [
            "Inscreva-se em UniversityAdmissions.se (outubro–janeiro) para o M.Sc. in Engineering Physics (2 anos em inglês).",
            "Envie diploma/histórico de Engenharia Física ou Física, proficiência em inglês (IELTS/TOEFL) e carta de motivação.",
            "Concorra à bolsa KTH Scholarship (cobre anuidade) ou Swedish Institute Scholarship."
        ],
        "highlights": ["Nanofísica", "Óptica & Fotônica", "Física Computacional", "Energia Nuclear"],
        "partnerLabs": ["AlbaNova University Center", "MAX IV / ESS", "Ericsson / ABB"],
        "wiki": [("en", "KTH_Royal_Institute_of_Technology")],
        "commonsQuery": "KTH Royal Institute of Technology Stockholm",
    },
    {
        "id": "tudelft-nl", "acronym": "TU Delft", "name": "Delft University of Technology",
        "city": "Delft", "country": "Países Baixos", "iso": "NLD", "flag": "🇳🇱", "continent": "Europa",
        "lat": 52.002, "lon": 4.370, "accentColor": "#06b6d4",
        "matchType": "equivalent",
        "degreeName": "B.Sc. Technische Natuurkunde (Applied Physics) + M.Sc. Applied Physics",
        "duration": "3 + 2 anos (180 + 120 ECTS)", "languages": "Holandês (BSc) / Inglês (MSc)",
        "tuitionNote": "Pública (Bolsas Justus & Louise)",
        "courseUrl": "https://www.tudelft.nl/en/education/programmes/masters/ap/msc-applied-physics", "admissionUrl": "https://www.tudelft.nl/en/education/admission-and-application",
        "equivalenceNote": "'Technische Natuurkunde' (Física Técnica / Applied Physics) é o nome oficial holandês equivalente à Engenharia Física — forma engenheiros (título ir.) voltados a computação quântica (QuTech), óptica e nanolitografia.",
        "courseDetails": "Graduação de 3 anos (em holandês) e Mestrado de 2 anos (em inglês) na Faculty of Applied Sciences, com acesso direto à QuTech e parceria com a ASML (líder mundial de litografia EUV).",
        "admissionSummary": "Candidatura pelo portal nacional Studielink; para brasileiros, o M.Sc. Applied Physics (em inglês) aceita graduação em Engenharia Física e oferece bolsas de mérito.",
        "admissionSteps": [
            "Crie conta no Studielink (studielink.nl) e submeta os documentos na plataforma Osiaan da TU Delft.",
            "Para o M.Sc. Applied Physics (em inglês): apresente diploma/histórico (média ≥ 75%), TOEFL/IELTS e carta de motivação.",
            "Aplique até 1º de dezembro se quiser concorrer à bolsa Justus & Louise van Effen."
        ],
        "highlights": ["Computação Quântica (QuTech)", "Nanolitografia", "Óptica", "Física de Fluidos"],
        "partnerLabs": ["QuTech", "ASML", "Kavli Institute of Nanoscience Delft"],
        "wiki": [("en", "Delft_University_of_Technology")],
        "commonsQuery": "TU Delft campus Aula",
    },
    {
        "id": "upc-barcelona", "acronym": "UPC", "name": "Universitat Politècnica de Catalunya",
        "city": "Barcelona", "country": "Espanha", "iso": "ESP", "flag": "🇪🇸", "continent": "Europa",
        "lat": 41.389, "lon": 2.113, "accentColor": "#a855f7",
        "matchType": "exact",
        "degreeName": "Grau en Enginyeria Física (Bachelor's in Engineering Physics)",
        "duration": "4 anos (240 ECTS)", "languages": "Espanhol / Catalão / Inglês",
        "tuitionNote": "Pública (taxas UE acessíveis)",
        "courseUrl": "https://enginyeriafisica.etsetb.upc.edu/", "admissionUrl": "https://www.upc.edu/en/bachelors/access-and-admission",
        "equivalenceNote": "Nomenclatura oficial direta ('Grau en Enginyeria Física' / Engineering Physics), ministrada pela ETSETB-UPC em Barcelona.",
        "courseDetails": "240 ECTS em 4 anos com forte carga em fotônica (próxima ao ICFO), nanotecnologia, modelagem computacional e biofísica, além de mestrado em Engineering Physics em inglês.",
        "admissionSummary": "Ingresso na graduação por homologação do ensino médio + provas UNEDasiss (PCE) ou transferência/intercâmbio; mestrado em Engineering Physics com admissão direta em inglês.",
        "admissionSteps": [
            "Para graduação: solicite homologação do Ensino Médio brasileiro e realize as provas específicas UNEDasiss (Matemática e Física).",
            "Para mestrado (Master's in Engineering Physics, 60 ECTS em inglês): inscreva-se diretamente no portal da UPC.",
            "Aproveite convênios de mobilidade Ibero-Americanos (Santander / Erasmus+)."
        ],
        "highlights": ["Fotônica (ICFO)", "Nanotecnologia", "Supercomputação", "Biofísica"],
        "partnerLabs": ["ICFO (Institute of Photonic Sciences)", "ALBA Synchrotron", "BSC Supercomputing"],
        "wiki": [("en", "Polytechnic_University_of_Catalonia")],
        "commonsQuery": "Universitat Politecnica de Catalunya Campus Nord",
    },
    # ===================== ÁSIA =====================
    {
        "id": "utokyo-jp", "acronym": "UTokyo", "name": "The University of Tokyo",
        "city": "Tóquio", "country": "Japão", "iso": "JPN", "flag": "🇯🇵", "continent": "Ásia",
        "lat": 35.712, "lon": 139.762, "accentColor": "#ec4899",
        "matchType": "equivalent",
        "degreeName": "B.Eng. in Applied Physics (Faculty of Engineering — 物理工学科)",
        "duration": "4 anos", "languages": "Japonês (grad.) / Inglês (pós)",
        "tuitionNote": "Pública (Bolsas MEXT integrais)",
        "courseUrl": "https://www.ap.t.u-tokyo.ac.jp/en/", "admissionUrl": "https://www.u-tokyo.ac.jp/en/prospective-students/",
        "equivalenceNote": "Embora se chame 'Applied Physics' (物理工学科), o curso pertence oficialmente à Faculdade de Engenharia e confere o título de Bachelor of Engineering (B.Eng.) — equivalência direta à Engenharia Física.",
        "courseDetails": "Referência mundial em spintrônica, semicondutores, óptica quântica e matéria condensada aplicada, no histórico Campus Hongo em Tóquio.",
        "admissionSummary": "Brasileiros podem ingressar com bolsa integral do governo japonês (MEXT — Embaixada/Consulado do Japão no Brasil) tanto na graduação quanto no mestrado/doutorado (em inglês).",
        "admissionSteps": [
            "Inscreva-se na Bolsa MEXT (abertura anual via Consulado do Japão no Brasil — cobre passagens, anuidade e mensalidade).",
            "Para pós-graduação em inglês (M.Eng./Ph.D. Applied Physics): contate um laboratório do Dept. of Applied Physics e realize o exame de ingresso.",
            "Para graduação em japonês: exige prova EJU (Examination for Japanese University Admission)."
        ],
        "highlights": ["Spintrônica", "Semicondutores", "Óptica Quântica", "Supercondutividade"],
        "partnerLabs": ["RIKEN", "NIMS", "Sony / NTT Basic Research Labs"],
        "wiki": [("en", "University_of_Tokyo")],
        "commonsQuery": "University of Tokyo Yasuda Auditorium",
    },
    {
        "id": "nus-sg", "acronym": "NUS", "name": "National University of Singapore",
        "city": "Singapura", "country": "Singapura", "iso": "SGP", "flag": "🇸🇬", "continent": "Ásia",
        "lat": 1.296, "lon": 103.776, "accentColor": "#f59e0b",
        "matchType": "equivalent",
        "degreeName": "B.Eng. in Engineering Science (ESP)",
        "duration": "4 anos", "languages": "Inglês",
        "tuitionNote": "Bolsas ASEAN / SINGA (PhD)",
        "courseUrl": "https://cde.nus.edu.sg/esp/", "admissionUrl": "https://www.nus.edu.sg/oam",
        "equivalenceNote": "O título oficial é 'Engineering Science' (ESP), programa criado na Faculdade de Engenharia da NUS especificamente como equivalente a Engineering Physics, com especializações em Nanoscience, Photonics e Computational Engineering.",
        "courseDetails": "Currículo de 4 anos (Honours) que une física quântica, matemática avançada e projetos multidisciplinares de engenharia com acesso ao Centre for Quantum Technologies (CQT).",
        "admissionSummary": "Admissão internacional via portal NUS Office of Admissions (OAM) com histórico escolar + SAT/AP ou IB; para PhD com bolsa integral, há o programa SINGA.",
        "admissionSteps": [
            "Aplique online em nus.edu.sg/oam (outubro–fevereiro) selecionando Engineering Science.",
            "Envie histórico escolar, SAT/ACT (ou IB) e proficiência em inglês (IELTS/TOEFL).",
            "Para doutorado em Engenharia Física/Quântica com bolsa completa: candidate-se ao programa SINGA (A*STAR + NUS)."
        ],
        "highlights": ["Nanociência & 2D Materials", "Energia Solar", "Fotônica", "Quântica (CQT)"],
        "partnerLabs": ["Centre for Quantum Technologies (CQT)", "A*STAR", "SERIS Solar Energy"],
        "wiki": [("en", "National_University_of_Singapore")],
        "commonsQuery": "National University of Singapore UTown",
    },
    {
        "id": "iit-bombay", "acronym": "IIT Bombay", "name": "Indian Institute of Technology Bombay",
        "city": "Mumbai", "country": "Índia", "iso": "IND", "flag": "🇮🇳", "continent": "Ásia",
        "lat": 19.133, "lon": 72.913, "accentColor": "#eab308",
        "matchType": "exact",
        "degreeName": "B.Tech in Engineering Physics (4a) / Dual Degree (5a)",
        "duration": "4 ou 5 anos", "languages": "Inglês",
        "tuitionNote": "Pública Federal (Bolsas ICCR)",
        "courseUrl": "https://www.phy.iitb.ac.in/", "admissionUrl": "https://www.iitb.ac.in/newacadhome/toadmission.jsp",
        "equivalenceNote": "Nomenclatura oficial direta ('B.Tech in Engineering Physics'), um dos cursos de Engenharia Física mais concorridos da Ásia, sediado no Departamento de Física do IIT Bombay.",
        "courseDetails": "Combina física fundamental rigorosa, eletrônica, nanoeletrônica, fotônica e ciência de dados, com opção de Dual Degree (B.Tech + M.Tech em Nanoscience).",
        "admissionSummary": "Ingresso nacional via JEE Advanced; estudantes estrangeiros podem ingressar por vagas internacionais (JEE Advanced Foreign Nationals) ou programas de intercâmbio/pós-graduação com bolsas ICCR.",
        "admissionSteps": [
            "Para graduação como estrangeiro: verifique o canal JEE Advanced (Foreign Nationals) sem passar pelo JEE Main.",
            "Para mestrado/doutorado ou intercâmbio: candidate-se pelo portal internacional do IIT Bombay e bolsas ICCR (Governo da Índia).",
            "Exige comprovação de fluência em inglês e sólida formação em Matemática e Física."
        ],
        "highlights": ["Nanoeletrônica", "Fotônica", "Materiais Quânticos", "Simulação & IA"],
        "partnerLabs": ["TIFR Mumbai", "IITB Nanofabrication Facility", "ISRO / Indústria Tech"],
        "wiki": [("en", "IIT_Bombay")],
        "commonsQuery": "IIT Bombay Main Building",
    },
    # ===================== OCEANIA =====================
    {
        "id": "anu-au", "acronym": "ANU", "name": "Australian National University",
        "city": "Camberra", "country": "Austrália", "iso": "AUS", "flag": "🇦🇺", "continent": "Oceania",
        "lat": -35.277, "lon": 149.118, "accentColor": "#14b8a6",
        "matchType": "equivalent",
        "degreeName": "B.Eng. (Honours) Systems / B.Sc. Physics (Research School of Physics)",
        "duration": "4 anos (Eng.) / 3 anos (BSc)", "languages": "Inglês",
        "tuitionNote": "Pública (Bolsas ANU / Australia Awards)",
        "courseUrl": "https://physics.anu.edu.au/", "admissionUrl": "https://study.anu.edu.au/apply",
        "equivalenceNote": "Na Austrália não existe graduação isolada chamada 'Engineering Physics'; a ANU oferece equivalência direta combinando o Bachelor of Engineering (Honours) em sistemas/eletrônica/fotônica com a Research School of Physics (ou Double Degree B.Eng./B.Sc. Physics).",
        "courseDetails": "Sedia o acelerador de íons pesados da Austrália, pesquisa de ponta em células solares fotovoltaicas, fotônica quântica e instrumentação espacial (Mount Stromlo).",
        "admissionSummary": "Candidatura internacional direta online (study.anu.edu.au) com histórico escolar/ENEM ou graduação prévia + IELTS/TOEFL; há opção de duplo diploma Engenharia + Física.",
        "admissionSteps": [
            "Inscreva-se online pelo portal internacional da ANU (semestres em fev. e jul.).",
            "Apresente qualificação equivalente ao Year 12 australiano (ou 1 ano de graduação no Brasil) + IELTS 6.5 / TOEFL.",
            "Para pesquisa de pós-graduação, concorra às bolsas HDR / RTP (Research Training Program)."
        ],
        "highlights": ["Fotônica & Lasers", "Engenharia Espacial", "Física de Plasma", "Células Solares"],
        "partnerLabs": ["ANU Heavy Ion Accelerator", "Mount Stromlo Space Tech", "CSIRO"],
        "wiki": [("en", "Australian_National_University")],
        "commonsQuery": "Australian National University Canberra",
    },
    # ===================== ÁFRICA =====================
    {
        "id": "stellenbosch-za", "acronym": "Stellenbosch", "name": "Stellenbosch University",
        "city": "Stellenbosch", "country": "África do Sul", "iso": "ZAF", "flag": "🇿🇦", "continent": "África",
        "lat": -33.932, "lon": 18.864, "accentColor": "#22c55e",
        "matchType": "equivalent",
        "degreeName": "BSc Physics (Focal Areas: Laser Physics, Nuclear & Radiation Physics)",
        "duration": "3 anos + 1 ano Honours", "languages": "Inglês",
        "tuitionNote": "Pública (Bolsas NRF / BRICS)",
        "courseUrl": "https://www.sun.ac.za/english/faculty/science/physics", "admissionUrl": "https://www.sun.ac.za/english/maties/apply",
        "equivalenceNote": "Não utiliza o título 'Engineering Physics'; o BSc Physics com ênfase em Laser Physics (Instituto de Pesquisa em Lasers — LRI) e Nuclear/Applied Physics cumpre função tecnológica equivalente na África do Sul, integrado ao iThemba LABS e ao radiotelescópio SKA.",
        "courseDetails": "3 anos de BSc + 1 ano de BSc Honours (pesquisa aplicada em lasers, óptica, instrumentação nuclear ou astrofísica), com acesso ao acelerador cíclotron iThemba LABS.",
        "admissionSummary": "Candidatura online para estudantes internacionais em sun.ac.za/english/maties/apply (prazos entre abr. e jul.), além de programas de cooperação científica BRICS.",
        "admissionSteps": [
            "Aplique online pelo portal da Stellenbosch University enviando histórico escolar autenticado e proficiência em inglês.",
            "Solicite certificação de equivalência escolar (USAf — Matriculation Board) para ingresso na graduação.",
            "Para mestrado/doutorado ou intercâmbio, consulte editais de cooperação Brasil–África do Sul (BRICS / NRF)."
        ],
        "highlights": ["Lasers & Fotônica", "Radioastronomia (SKA)", "Física Nuclear", "Materiais"],
        "partnerLabs": ["Laser Research Institute (LRI)", "iThemba LABS", "SKA South Africa"],
        "wiki": [("en", "Stellenbosch_University")],
        "commonsQuery": "Stellenbosch University Ou Hoofgebou",
    },
]


def http_get(url: str, timeout: int = 16) -> bytes:
    proc = subprocess.run(
        ["curl", "-fsSL", "--max-time", str(timeout), "-A", USER_AGENT, url],
        capture_output=True,
        check=True,
    )
    return proc.stdout


def project_point(lon: float, lat: float) -> tuple[float, float]:
    p = PROJECTION
    usable_w = p["width"] - 2 * p["pad"]
    usable_h = p["height"] - 2 * p["pad"]
    clamped_lat = max(p["minLat"], min(p["maxLat"], lat))
    x = p["pad"] + ((lon - p["minLon"]) / (p["maxLon"] - p["minLon"])) * usable_w
    y = p["pad"] + ((p["maxLat"] - clamped_lat) / (p["maxLat"] - p["minLat"])) * usable_h
    return round(x, 1), round(y, 1)


def perp_dist(pt, a, b) -> float:
    x, y = pt
    x1, y1 = a
    x2, y2 = b
    dx, dy = x2 - x1, y2 - y1
    if dx == 0 and dy == 0:
        return math.hypot(x - x1, y - y1)
    t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy)))
    return math.hypot(x - (x1 + t * dx), y - (y1 + t * dy))


def simplify_ring(pts, tol: float = 0.45):
    if len(pts) <= 4:
        return pts

    def dp(arr):
        if len(arr) <= 2:
            return arr
        max_d = -1.0
        idx = 0
        for i in range(1, len(arr) - 1):
            d = perp_dist(arr[i], arr[0], arr[-1])
            if d > max_d:
                max_d = d
                idx = i
        if max_d > tol:
            left = dp(arr[: idx + 1])
            right = dp(arr[idx:])
            return left[:-1] + right
        return [arr[0], arr[-1]]

    out = dp(pts)
    return out if len(out) >= 4 else pts


def polygon_area_and_centroid(ring_xy):
    area = 0.0
    cx = 0.0
    cy = 0.0
    for i in range(len(ring_xy) - 1):
        x0, y0 = ring_xy[i]
        x1, y1 = ring_xy[i + 1]
        cross = x0 * y1 - x1 * y0
        area += cross
        cx += (x0 + x1) * cross
        cy += (y0 + y1) * cross
    area *= 0.5
    if abs(area) < 1e-3:
        xs = [p[0] for p in ring_xy]
        ys = [p[1] for p in ring_xy]
        return 0.0, round(sum(xs) / max(len(xs), 1), 1), round(sum(ys) / max(len(ys), 1), 1)
    return abs(area), round(cx / (6.0 * area), 1), round(cy / (6.0 * area), 1)


def ensure_world_map():
    if MAP_OUT.exists():
        existing = json.loads(MAP_OUT.read_text(encoding="utf-8"))
        if len(existing.get("countries", [])) >= 150:
            print(f"Reusing existing {MAP_OUT} ({len(existing['countries'])} countries)")
            return len(existing["countries"])

    raw_geo = None
    for url in GEOJSON_URLS:
        try:
            raw_geo = json.loads(http_get(url).decode("utf-8"))
            print(f"Downloaded World GeoJSON from {url}")
            break
        except Exception as err:
            print(f"World GeoJSON source failed ({url}): {err}")
    if not raw_geo:
        raise RuntimeError("Could not download World GeoJSON from any source.")

    countries = []
    for feat in raw_geo.get("features", []):
        props = feat.get("properties") or {}
        iso = (feat.get("id") or props.get("ISO_A3") or props.get("iso_a3") or "").strip().upper()
        name = (props.get("name") or props.get("ADMIN") or iso).strip()
        if iso == "ATA" or name.lower() == "antarctica":
            continue

        geom = feat.get("geometry") or {}
        gtype = geom.get("type")
        coords = geom.get("coordinates") or []
        polygons = [coords] if gtype == "Polygon" else coords if gtype == "MultiPolygon" else []

        path_parts = []
        best_area = -1.0
        best_centroid = (550.0, 280.0)

        for poly in polygons:
            if not poly:
                continue
            outer = poly[0]
            simp = simplify_ring([(pt[0], pt[1]) for pt in outer], tol=0.45)
            ring_xy = [project_point(lon, lat) for lon, lat in simp]
            if len(ring_xy) < 3:
                continue
            area, cx, cy = polygon_area_and_centroid(ring_xy)
            if area < 4.0 and len(polygons) > 1:
                continue
            if area > best_area:
                best_area = area
                best_centroid = (cx, cy)
            cmds = [f"M{ring_xy[0][0]},{ring_xy[0][1]}"] + [f"L{x},{y}" for x, y in ring_xy[1:]] + ["Z"]
            path_parts.append("".join(cmds))

        if path_parts:
            countries.append(
                {
                    "iso": iso,
                    "name": name,
                    "lx": best_centroid[0],
                    "ly": best_centroid[1],
                    "path": " ".join(path_parts),
                }
            )

    payload = {"projection": PROJECTION, "countries": countries}
    MAP_OUT.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Wrote {MAP_OUT} ({len(countries)} countries, {MAP_OUT.stat().st_size // 1024} KB)")
    return len(countries)


def is_good_photo_url(url_str: str) -> bool:
    low = (url_str or "").lower()
    if any(bad in low for bad in (".svg", "logo", "seal", "coat_of_arms", "arms", "emblem", "crest", "flag", "map", "bras", "wordmark", "icon", "shield")):
        return False
    return True


def fetch_real_photo(u: dict) -> dict | None:
    uid = u["id"]
    for existing_ext in ("jpg", "png"):
        existing = WORLD_ASSETS / f"{uid}-photo.{existing_ext}"
        if existing.exists() and existing.stat().st_size > 3000:
            return {
                "src": f"./assets/world/{existing.name}",
                "caption": f"Foto do campus — {u['name']} ({u['city']})",
                "credit": "Wikipédia / Wikimedia Commons (cópia offline)",
            }

    # 1) Try Wikipedia REST API lead thumbnail (fast, clean, high-relevance campus photo)
    for lang, article in u.get("wiki", []):
        api_url = f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(article)}"
        try:
            summary = json.loads(http_get(api_url, timeout=12).decode("utf-8"))
            thumb = (summary.get("thumbnail") or {}).get("source")
            if not thumb or not is_good_photo_url(thumb):
                continue
            img = http_get(thumb, timeout=12)
            is_jpg = img.startswith(b"\xff\xd8\xff")
            is_png = img.startswith(b"\x89PNG\r\n\x1a\n")
            if (is_jpg or is_png) and 3000 < len(img) < 450000:
                ext = "jpg" if is_jpg else "png"
                out = WORLD_ASSETS / f"{uid}-photo.{ext}"
                out.write_bytes(img)
                print(f"  [WIKI] {uid}: {out.name} ({len(img) // 1024} KB)")
                return {
                    "src": f"./assets/world/{out.name}",
                    "caption": f"Foto do campus — {u['name']} ({u['city']})",
                    "credit": "Wikipédia / Wikimedia Commons (cópia offline)",
                }
        except Exception:
            pass

    # 2) Fallback: Wikimedia Commons image search API (with polite pacing + fallback query)
    queries = []
    if u.get("commonsQuery"):
        queries.append(u["commonsQuery"])
    queries.append(f"{u['name']} {u['city']}")
    queries.append(u["name"])

    for query in queries:
        time.sleep(0.4)
        params = urllib.parse.urlencode(
            {
                "action": "query",
                "generator": "search",
                "gsrsearch": query,
                "gsrnamespace": "6",
                "gsrlimit": "8",
                "prop": "imageinfo",
                "iiprop": "url|mime",
                "iiurlwidth": "480",
                "format": "json",
            }
        )
        try:
            data = json.loads(http_get(f"https://commons.wikimedia.org/w/api.php?{params}", timeout=16).decode("utf-8"))
            for page in (data.get("query") or {}).get("pages", {}).values():
                title = page.get("title") or ""
                if not is_good_photo_url(title):
                    continue
                ii = (page.get("imageinfo") or [{}])[0]
                if ii.get("mime") not in ("image/jpeg", "image/png"):
                    continue
                thumb = ii.get("thumburl") or ii.get("url")
                if not thumb:
                    continue
                time.sleep(0.3)
                try:
                    img = http_get(thumb, timeout=16)
                except Exception:
                    continue
                is_jpg = img.startswith(b"\xff\xd8\xff")
                is_png = img.startswith(b"\x89PNG\r\n\x1a\n")
                if (is_jpg or is_png) and 3000 < len(img) < 450000:
                    ext = "jpg" if is_jpg else "png"
                    out = WORLD_ASSETS / f"{uid}-photo.{ext}"
                    out.write_bytes(img)
                    print(f"  [COMMONS] {uid}: {out.name} ({len(img) // 1024} KB)")
                    return {
                        "src": f"./assets/world/{out.name}",
                        "caption": f"Foto do campus — {u['name']} ({u['city']})",
                        "credit": "Wikimedia Commons (cópia offline)",
                    }
        except Exception:
            pass

    print(f"  [NO-PHOTO] {uid}: no campus photo found, will try official logo")
    return None


def fetch_university_logo(u: dict) -> dict | None:
    uid = u["id"]
    for existing_ext in ("png", "jpg", "svg"):
        existing = WORLD_ASSETS / f"{uid}-logo.{existing_ext}"
        if existing.exists() and existing.stat().st_size > 400:
            return {
                "src": f"./assets/world/{existing.name}",
                "caption": f"Logo oficial — {u['name']} ({u['city']})",
                "credit": "Wikipédia / Wikimedia Commons (logo offline)",
                "isLogo": True,
            }

    # 1) Try Wikipedia REST summary lead image (often official university seal/logo)
    for lang, article in u.get("wiki", []):
        api_url = f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(article)}"
        try:
            summary = json.loads(http_get(api_url, timeout=12).decode("utf-8"))
            for key in ("thumbnail", "originalimage"):
                src = (summary.get(key) or {}).get("source")
                if not src:
                    continue
                img = http_get(src, timeout=12)
                is_jpg = img.startswith(b"\xff\xd8\xff")
                is_png = img.startswith(b"\x89PNG\r\n\x1a\n")
                is_svg = b"<svg" in img[:500].lower()
                if (is_jpg or is_png or is_svg) and 400 < len(img) < 450000:
                    ext = "jpg" if is_jpg else "png" if is_png else "svg"
                    out = WORLD_ASSETS / f"{uid}-logo.{ext}"
                    out.write_bytes(img)
                    print(f"  [LOGO-WIKI] {uid}: {out.name} ({len(img) // 1024} KB)")
                    return {
                        "src": f"./assets/world/{out.name}",
                        "caption": f"Logo oficial — {u['name']} ({u['city']})",
                        "credit": "Wikipédia / Wikimedia Commons (logo offline)",
                        "isLogo": True,
                    }
        except Exception:
            pass

    # 2) Fallback: Wikimedia Commons logo/seal search
    for query in (f"{u['name']} logo", f"{u['acronym']} logo", f"{u['name']} seal"):
        time.sleep(0.35)
        params = urllib.parse.urlencode(
            {
                "action": "query",
                "generator": "search",
                "gsrsearch": query,
                "gsrnamespace": "6",
                "gsrlimit": "8",
                "prop": "imageinfo",
                "iiprop": "url|mime",
                "iiurlwidth": "420",
                "format": "json",
            }
        )
        try:
            data = json.loads(http_get(f"https://commons.wikimedia.org/w/api.php?{params}", timeout=14).decode("utf-8"))
            for page in (data.get("query") or {}).get("pages", {}).values():
                ii = (page.get("imageinfo") or [{}])[0]
                mime = ii.get("mime", "")
                if mime not in ("image/png", "image/jpeg", "image/svg+xml"):
                    continue
                thumb = ii.get("thumburl") or ii.get("url")
                if not thumb:
                    continue
                time.sleep(0.25)
                try:
                    img = http_get(thumb, timeout=14)
                except Exception:
                    continue
                is_jpg = img.startswith(b"\xff\xd8\xff")
                is_png = img.startswith(b"\x89PNG\r\n\x1a\n")
                is_svg = b"<svg" in img[:500].lower()
                if (is_jpg or is_png or is_svg) and 400 < len(img) < 450000:
                    ext = "jpg" if is_jpg else "png" if is_png else "svg"
                    out = WORLD_ASSETS / f"{uid}-logo.{ext}"
                    out.write_bytes(img)
                    print(f"  [LOGO-COMMONS] {uid}: {out.name} ({len(img) // 1024} KB)")
                    return {
                        "src": f"./assets/world/{out.name}",
                        "caption": f"Logo oficial — {u['name']} ({u['city']})",
                        "credit": "Wikimedia Commons (logo offline)",
                        "isLogo": True,
                    }
        except Exception:
            pass

    print(f"  [SVG-ONLY] {uid}: no photo or logo found")
    return None


def write_world_card_svg(u: dict) -> dict:
    col = u["accentColor"]
    title_line = html.escape(u["name"][:44])
    deg_line = html.escape(u["degreeName"][:50])
    labs = html.escape(" · ".join(u["partnerLabs"][:3])[:56])
    city_line = html.escape(f"{u['city']}, {u['country']} ({u['continent']})")
    acro_line = html.escape(u["acronym"])
    badge_txt = "ENGENHARIA FÍSICA" if u["matchType"] == "exact" else "CURSO EQUIVALENTE"
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 320" width="640" height="320">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#070c1a"/>
      <stop offset="100%" stop-color="#132240"/>
    </linearGradient>
  </defs>
  <rect width="640" height="320" fill="url(#bg)"/>
  <g stroke="{col}" stroke-opacity="0.14" stroke-width="1">
    <path d="M0 80H640M0 160H640M0 240H640"/>
    <path d="M128 0V320M256 0V320M384 0V320M512 0V320"/>
  </g>
  <g transform="translate(530,110)" opacity="0.42">
    <circle r="68" fill="none" stroke="{col}" stroke-width="1.6"/>
    <ellipse rx="68" ry="26" fill="none" stroke="#818cf8" stroke-width="1.6"/>
    <ellipse rx="28" ry="68" fill="none" stroke="{col}" stroke-width="1.4"/>
    <circle r="5" fill="{col}"/>
  </g>
  <rect x="32" y="28" width="220" height="28" rx="14" fill="{col}" fill-opacity="0.22" stroke="{col}" stroke-opacity="0.7"/>
  <text x="142" y="47" text-anchor="middle" fill="#f8fafc" font-family="JetBrains Mono,monospace" font-size="11.5" font-weight="700">{acro_line} · {badge_txt}</text>
  <text x="32" y="96" fill="#f1f5f9" font-family="Inter,Segoe UI,sans-serif" font-weight="700" font-size="20">{title_line}</text>
  <text x="32" y="126" fill="#cbd5e1" font-family="Inter,Segoe UI,sans-serif" font-size="15">{city_line}</text>
  <text x="32" y="164" fill="{col}" font-family="JetBrains Mono,monospace" font-size="12.5" font-weight="600">{deg_line}</text>
  <rect x="32" y="198" width="576" height="62" rx="10" fill="rgba(8,13,26,0.72)" stroke="rgba(148,163,184,0.22)"/>
  <text x="48" y="222" fill="#94a3b8" font-family="JetBrains Mono,monospace" font-size="11">LABORATÓRIOS &amp; ECOSSISTEMA PARCEIRO</text>
  <text x="48" y="244" fill="#e2e8f0" font-family="Inter,Segoe UI,sans-serif" font-size="13" font-weight="600">{labs}</text>
  <text x="32" y="296" fill="#94a3b8" font-family="JetBrains Mono,monospace" font-size="11">ENGENHARIA FÍSICA NO MUNDO · ENGFÍSICA BRASIL (OFFLINE)</text>
</svg>
"""
    out = WORLD_ASSETS / f"{u['id']}.svg"
    out.write_text(svg, encoding="utf-8")
    return {
        "src": f"./assets/world/{out.name}",
        "caption": f"Ficha técnica — {u['acronym']} ({u['city']}, {u['country']})",
        "credit": "EngFísica Brasil (SVG offline)",
    }


def main():
    n_countries = ensure_world_map()
    assert n_countries >= 150

    out_unis = []
    real_photos_count = 0
    logos_count = 0
    for u in WORLD_UNIVERSITIES:
        photos = []
        real_ph = fetch_real_photo(u)
        if real_ph:
            photos.append(real_ph)
            real_photos_count += 1
        else:
            logo_ph = fetch_university_logo(u)
            if logo_ph:
                photos.append(logo_ph)
                logos_count += 1
        photos.append(write_world_card_svg(u))

        clean = {k: v for k, v in u.items() if k not in ("wiki", "commonsQuery")}
        clean["photos"] = photos
        clean["image"] = photos[0]["src"]
        out_unis.append(clean)

    payload = {
        "updatedAt": "2026-12-15",
        "count": len(out_unis),
        "exactCount": sum(1 for x in out_unis if x["matchType"] == "exact"),
        "equivalentCount": sum(1 for x in out_unis if x["matchType"] == "equivalent"),
        "realPhotosCount": real_photos_count,
        "logosCount": logos_count,
        "universities": out_unis,
    }
    UNI_OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {UNI_OUT}: {len(out_unis)} universities ({payload['exactCount']} exact, {payload['equivalentCount']} equivalent, {real_photos_count} real campus photos, {logos_count} official logos)")


if __name__ == "__main__":
    main()
