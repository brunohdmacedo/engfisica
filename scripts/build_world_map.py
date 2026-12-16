#!/usr/bin/env python3
"""
Generates:
1. web/data/world-map.json — simplified Natural Earth 110m vector paths for world countries
   (excluding Antarctica) projected onto an 1100x560 SVG viewBox.
2. web/data/world-universities.json — 26 renowned Engineering Physics universities across
   18 countries and all 6 inhabited continents.
3. web/assets/world/<id>.svg — bespoke offline campus/city SVG banners for all 26 universities.
Pure Python stdlib (uses curl -fsSL for macOS TLS trust).
"""

import json
import math
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAP_OUT = ROOT / "web" / "data" / "world-map.json"
UNI_OUT = ROOT / "web" / "data" / "world-universities.json"
WORLD_ASSETS = ROOT / "web" / "assets" / "world"
WORLD_ASSETS.mkdir(parents=True, exist_ok=True)

USER_AGENT = "EngFisicaBrasil/1.8 (https://brunohdmacedo.tech/)"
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

WORLD_UNIVERSITIES = [
    # América do Sul
    {
        "id": "brasil-rede", "acronym": "Brasil (11+)", "name": "Rede Pública Brasileira de Engenharia Física (UFSCar, USP·EEL, UNICAMP, UFRGS, UNILA e +)",
        "city": "São Carlos / Foz do Iguaçu", "country": "Brasil", "iso": "BRA", "flag": "🇧🇷", "continent": "América do Sul",
        "lat": -22.5, "lon": -49.5, "accentColor": "#10b981",
        "degreeName": "Bacharelado em Engenharia Física", "duration": "5 anos", "languages": "Português",
        "tuitionNote": "100% Gratuita (Pública)",
        "courseUrl": "https://www.df.ufscar.br/", "admissionUrl": "https://acessounico.mec.gov.br/sisu",
        "admissionSummary": "Ingresso via SiSU (ENEM), FUVEST, Vestibular UNICAMP, UFRGS e Seleção Internacional UNILA (América Latina).",
        "highlights": ["Materiais Avançados", "Fotônica & Óptica", "Instrumentação", "Energia & Nano"],
        "partnerLabs": ["CNPEM / Sirius", "Itaipu / PTI", "Embraer", "Petrobras CENPES", "INPE"],
    },
    {
        "id": "uc-chile", "acronym": "UC Chile", "name": "Pontificia Universidad Católica de Chile",
        "city": "Santiago", "country": "Chile", "iso": "CHL", "flag": "🇨🇱", "continent": "América do Sul",
        "lat": -33.498, "lon": -70.614, "accentColor": "#38bdf8",
        "degreeName": "Ingeniería Física / Física Aplicada", "duration": "5 anos", "languages": "Espanhol",
        "tuitionNote": "Bolsas ANID / Intercâmbio",
        "courseUrl": "https://fisica.uc.cl/", "admissionUrl": "https://admision.uc.cl/",
        "admissionSummary": "Ingresso por PAES (Chile) ou programas de mobilidade internacional / convênios latino-americanos (AUGM/CINDA).",
        "highlights": ["Astrofísica Instrumental", "Óptica Quântica", "Materiais", "Energia Solar"],
        "partnerLabs": ["Observatórios ESO / ALMA", "Instituto Milenio MIRO", "Codelco P&D"],
    },
    {
        "id": "unal-medellin", "acronym": "UNAL", "name": "Universidad Nacional de Colombia",
        "city": "Medellín", "country": "Colômbia", "iso": "COL", "flag": "🇨🇴", "continent": "América do Sul",
        "lat": 6.262, "lon": -75.577, "accentColor": "#f59e0b",
        "degreeName": "Ingeniería Física", "duration": "5 anos", "languages": "Espanhol",
        "tuitionNote": "Pública (taxas sociais)",
        "courseUrl": "https://ciencias.medellin.unal.edu.co/", "admissionUrl": "https://admisiones.unal.edu.co/",
        "admissionSummary": "Uma das mais tradicionais graduações em Ingeniería Física da América Latina, com ingresso via exame UNAL ou mobilidade acadêmica.",
        "highlights": ["Nanotecnologia", "Óptica & Processamento", "Instrumentação Biomédica", "Plasma"],
        "partnerLabs": ["Ruta N Medellín", "Centro de Excelencia en Nuevos Materiales", "EPM"],
    },
    {
        "id": "uni-lima", "acronym": "UNI Peru", "name": "Universidad Nacional de Ingeniería",
        "city": "Lima", "country": "Peru", "iso": "PER", "flag": "🇵🇪", "continent": "América do Sul",
        "lat": -12.019, "lon": -77.049, "accentColor": "#ef4444",
        "degreeName": "Ingeniería Física", "duration": "5 anos", "languages": "Espanhol",
        "tuitionNote": "Pública Gratuita",
        "courseUrl": "https://fc.uni.edu.pe/", "admissionUrl": "https://admision.uni.edu.pe/",
        "admissionSummary": "Forte tradição em ciências exatas e engenharia no Peru, com ingresso por exame nacional UNI e convênios sul-americanos.",
        "highlights": ["Energias Renováveis", "Física de Materiais", "Acústica & Sinais", "Modelagem"],
        "partnerLabs": ["IPEN Peru", "IGP (Instituto Geofísico)", "Centros de Energia Solar"],
    },
    {
        "id": "balseiro-ar", "acronym": "Balseiro", "name": "Instituto Balseiro (UNCUYO / CNEA)",
        "city": "Bariloche", "country": "Argentina", "iso": "ARG", "flag": "🇦🇷", "continent": "América do Sul",
        "lat": -41.122, "lon": -71.409, "accentColor": "#60a5fa",
        "degreeName": "Ingeniería Nuclear / Física Aplicada", "duration": "3,5 anos (pós-ciclo)", "languages": "Espanhol",
        "tuitionNote": "Gratuita com bolsa integral",
        "courseUrl": "https://www.ib.edu.ar/", "admissionUrl": "https://www.ib.edu.ar/ingreso/",
        "admissionSummary": "Ingresso após 2 anos de graduação em exatas/engenharia mediante exame de admissão; todos os admitidos recebem bolsa de estudos.",
        "highlights": ["Engenharia Nuclear", "Criogenia & Supercond.", "Telecom & Óptica", "Materiais"],
        "partnerLabs": ["Centro Atómico Bariloche (CNEA)", "INVAP (Satélites & Reatores)"],
    },
    # América do Norte
    {
        "id": "stanford-us", "acronym": "Stanford", "name": "Stanford University",
        "city": "Stanford, CA", "country": "Estados Unidos", "iso": "USA", "flag": "🇺🇸", "continent": "América do Norte",
        "lat": 37.427, "lon": -122.169, "accentColor": "#ef4444",
        "degreeName": "B.S. in Engineering Physics", "duration": "4 anos", "languages": "Inglês",
        "tuitionNote": "Privada (Financial Aid / Bolsas)",
        "courseUrl": "https://engineering.stanford.edu/", "admissionUrl": "https://admission.stanford.edu/",
        "admissionSummary": "Admissão holística internacional (Common App) com necessidade financeira avaliada; forte integração com o Vale do Silício e o laboratório SLAC.",
        "highlights": ["Física Quântica Aplicada", "Fotônica & Lasers", "Semicondutores", "Energia"],
        "partnerLabs": ["SLAC National Accelerator Lab", "Stanford Nano Shared Facilities", "Silicon Valley"],
    },
    {
        "id": "cornell-us", "acronym": "Cornell AEP", "name": "Cornell University — Applied & Engineering Physics",
        "city": "Ithaca, NY", "country": "Estados Unidos", "iso": "USA", "flag": "🇺🇸", "continent": "América do Norte",
        "lat": 42.453, "lon": -76.473, "accentColor": "#f97316",
        "degreeName": "B.S. in Engineering Physics (AEP)", "duration": "4 anos", "languages": "Inglês",
        "tuitionNote": "Privada (Financial Aid)",
        "courseUrl": "https://www.aep.cornell.edu/", "admissionUrl": "https://admissions.cornell.edu/",
        "admissionSummary": "Considerado um dos programas de Engineering Physics nº 1 dos EUA, com acesso direto à nanofabricação e síncrotron CHESS.",
        "highlights": ["Nanofabricação", "Biofísica & Microscopia", "Física de Plasma", "Aceleradores"],
        "partnerLabs": ["Cornell NanoScale Facility (CNF)", "CHESS Synchrotron", "IBM / Intel"],
    },
    {
        "id": "berkeley-us", "acronym": "UC Berkeley", "name": "University of California, Berkeley",
        "city": "Berkeley, CA", "country": "Estados Unidos", "iso": "USA", "flag": "🇺🇸", "continent": "América do Norte",
        "lat": 37.871, "lon": -122.259, "accentColor": "#3b82f6",
        "degreeName": "B.S. in Engineering Physics", "duration": "4 anos", "languages": "Inglês",
        "tuitionNote": "Pública Estadual (taxas int.)",
        "courseUrl": "https://engineeringscience.berkeley.edu/engineering-physics/", "admissionUrl": "https://admissions.berkeley.edu/",
        "admissionSummary": "Programa multidisciplinar do College of Engineering em parceria com o Departamento de Física e o Lawrence Berkeley National Lab.",
        "highlights": ["Materiais Quânticos", "Microeletrônica", "Fusão & Plasma", "Nanociência"],
        "partnerLabs": ["Lawrence Berkeley National Lab (LBNL)", "Molecular Foundry", "NVIDIA / Apple"],
    },
    {
        "id": "caltech-us", "acronym": "Caltech", "name": "California Institute of Technology",
        "city": "Pasadena, CA", "country": "Estados Unidos", "iso": "USA", "flag": "🇺🇸", "continent": "América do Norte",
        "lat": 34.137, "lon": -118.125, "accentColor": "#fb923c",
        "degreeName": "B.S. in Applied Physics", "duration": "4 anos", "languages": "Inglês",
        "tuitionNote": "Privada (Need-based Aid)",
        "courseUrl": "https://aphms.caltech.edu/", "admissionUrl": "https://www.admissions.caltech.edu/",
        "admissionSummary": "Formação intensiva em física aplicada e engenharia de dispositivos em turmas reduzidas, integrada ao NASA JPL.",
        "highlights": ["Óptica Quântica", "Nanofotônica", "Aeroespacial & Sensores", "Supercondutores"],
        "partnerLabs": ["NASA Jet Propulsion Laboratory (JPL)", "Kavli Nanoscience Institute", "LIGO"],
    },
    {
        "id": "ubc-ca", "acronym": "UBC", "name": "University of British Columbia",
        "city": "Vancouver", "country": "Canadá", "iso": "CAN", "flag": "🇨🇦", "continent": "América do Norte",
        "lat": 49.260, "lon": -123.246, "accentColor": "#06b6d4",
        "degreeName": "B.A.Sc. in Engineering Physics", "duration": "5 anos (com Co-op)", "languages": "Inglês",
        "tuitionNote": "Pública (Co-op remunerado)",
        "courseUrl": "https://www.engphys.ubc.ca/", "admissionUrl": "https://you.ubc.ca/",
        "admissionSummary": "Um dos programas de Engineering Physics mais celebrados do mundo, com 16 meses de estágio remunerado (Co-op) e projetos de robótica.",
        "highlights": ["Robótica & Controle", "Fotônica & Quântica", "Sistemas Embarcados", "Aceleradores"],
        "partnerLabs": ["TRIUMF (Física de Partículas)", "D-Wave Quantum", "Stewart Blusson QMI"],
    },
    {
        "id": "utoronto-ca", "acronym": "U of T", "name": "University of Toronto (EngSci — Physics)",
        "city": "Toronto", "country": "Canadá", "iso": "CAN", "flag": "🇨🇦", "continent": "América do Norte",
        "lat": 43.662, "lon": -79.395, "accentColor": "#818cf8",
        "degreeName": "B.A.Sc. Engineering Science (Physics)", "duration": "4–5 anos", "languages": "Inglês",
        "tuitionNote": "Pública (Bolsas Lester B. Pearson)",
        "courseUrl": "https://engsci.utoronto.ca/", "admissionUrl": "https://discover.engineering.utoronto.ca/",
        "admissionSummary": "Estrutura de 2 anos de núcleo científico rigoroso + 2 anos de especialização em Engineering Physics com opção de estágio PEY Co-op.",
        "highlights": ["Computação Quântica", "Física Médica", "Aeroespacial", "Fotônica"],
        "partnerLabs": ["Xanadu Quantum", "Perimeter Institute (parceria)", "Vector Institute"],
    },
    {
        "id": "tec-monterrey", "acronym": "Tec MTY", "name": "Tecnológico de Monterrey",
        "city": "Monterrey", "country": "México", "iso": "MEX", "flag": "🇲🇽", "continent": "América do Norte",
        "lat": 25.651, "lon": -100.289, "accentColor": "#22c55e",
        "degreeName": "Ingeniería Física Industrial (IFI)", "duration": "4 anos", "languages": "Espanhol / Inglês",
        "tuitionNote": "Privada (Bolsas de talento)",
        "courseUrl": "https://tec.mx/es/innovacion-y-transformacion/ingeniero-fisico-industrial", "admissionUrl": "https://tec.mx/es/admisiones",
        "admissionSummary": "Formação orientada a inovação industrial, fotônica e energias limpas com ampla rede de intercâmbio na América Latina.",
        "highlights": ["Fotônica Industrial", "Energia & Sustentabilidade", "Materiais", "Ciência de Dados"],
        "partnerLabs": ["Centro de Óptica Aplicada", "Indústria Automotiva & Aeroespacial MX"],
    },
    # Europa
    {
        "id": "ist-lisboa", "acronym": "IST Lisboa", "name": "Instituto Superior Técnico — Universidade de Lisboa",
        "city": "Lisboa", "country": "Portugal", "iso": "PRT", "flag": "🇵🇹", "continent": "Europa",
        "lat": 38.736, "lon": -9.139, "accentColor": "#14b8a6",
        "degreeName": "Engenharia Física Tecnológica (MEFT)", "duration": "3 + 2 anos (Bolonha)", "languages": "Português / Inglês",
        "tuitionNote": "Pública (aceita ENEM)",
        "courseUrl": "https://fenix.tecnico.ulisboa.pt/cursos/left", "admissionUrl": "https://tecnico.ulisboa.pt/pt/ensino/estudar-no-tecnico/concursos-de-acesso/",
        "admissionSummary": "Referência absoluta em língua portuguesa! Brasileiros podem ingressar pelo Estatuto do Estudante Internacional usando a nota do ENEM.",
        "highlights": ["Fusão Nuclear & Plasma", "Física de Partículas", "Fotônica & Lasers", "Quântica"],
        "partnerLabs": ["IPFN (Fusão / ITER)", "LIP / CERN", "INESC Microsistemas e Nanotecnologias"],
    },
    {
        "id": "ucoimbra-pt", "acronym": "U. Coimbra", "name": "Universidade de Coimbra (FCTUC)",
        "city": "Coimbra", "country": "Portugal", "iso": "PRT", "flag": "🇵🇹", "continent": "Europa",
        "lat": 40.207, "lon": -8.426, "accentColor": "#f59e0b",
        "degreeName": "Licenciatura / Mestrado em Engenharia Física", "duration": "3 + 2 anos", "languages": "Português / Inglês",
        "tuitionNote": "Pública (aceita ENEM)",
        "courseUrl": "https://www.uc.pt/fctuc/df/", "admissionUrl": "https://www.uc.pt/candidatos-internacionais/",
        "admissionSummary": "Uma das universidades mais antigas da Europa; aceita nota do ENEM para estudantes brasileiros e tem forte vínculo com o CERN.",
        "highlights": ["Instrumentação Nuclear", "Detectores de Radiação", "Materiais", "Física Médica"],
        "partnerLabs": ["LIP Coimbra / CERN", "CFisUC", "ESA (Agência Espacial Europeia)"],
    },
    {
        "id": "eth-zurich", "acronym": "ETH Zürich", "name": "ETH Zürich — Swiss Federal Institute of Technology",
        "city": "Zurique", "country": "Suíça", "iso": "CHE", "flag": "🇨🇭", "continent": "Europa",
        "lat": 47.376, "lon": 8.548, "accentColor": "#38bdf8",
        "degreeName": "Physics / Quantum & Engineering Physics", "duration": "3 + 2 anos", "languages": "Alemão / Inglês",
        "tuitionNote": "Pública (taxas ~CHF 1.500/ano)",
        "courseUrl": "https://www.phys.ethz.ch/", "admissionUrl": "https://ethz.ch/en/studies.html",
        "admissionSummary": "Instituição onde estudou e lecionou Albert Einstein; mestrados em Quantum Engineering e Applied Physics ministrados em inglês.",
        "highlights": ["Engenharia Quântica", "Nanofotônica", "Física de Materiais", "Aceleradores"],
        "partnerLabs": ["CERN (Genebra)", "Paul Scherrer Institut (PSI)", "IBM Research Zürich"],
    },
    {
        "id": "imperial-uk", "acronym": "Imperial", "name": "Imperial College London",
        "city": "Londres", "country": "Reino Unido", "iso": "GBR", "flag": "🇬🇧", "continent": "Europa",
        "lat": 51.498, "lon": -0.174, "accentColor": "#60a5fa",
        "degreeName": "MSci Physics / Applied & Engineering Physics", "duration": "4 anos", "languages": "Inglês",
        "tuitionNote": "Bolsas Chevening / President's",
        "courseUrl": "https://www.imperial.ac.uk/physics/", "admissionUrl": "https://www.imperial.ac.uk/study/apply/",
        "admissionSummary": "Forte tradição em óptica, plasma, fusão nuclear e tecnologia quântica em Londres, com ingresso via UCAS ou pós-graduação.",
        "highlights": ["Fusão & Plasma", "Fotônica", "Computação Quântica", "Finanças Quantitativas"],
        "partnerLabs": ["UKAEA / JET Fusion", "CERN", "Blackett Laboratory"],
    },
    {
        "id": "tum-munich", "acronym": "TU Munich", "name": "Technical University of Munich (TUM)",
        "city": "Munique", "country": "Alemanha", "iso": "DEU", "flag": "🇩🇪", "continent": "Europa",
        "lat": 48.262, "lon": 11.668, "accentColor": "#0ea5e9",
        "degreeName": "Engineering Physics / Technische Physik", "duration": "3 + 2 anos", "languages": "Alemão / Inglês",
        "tuitionNote": "Pública (Bolsas DAAD)",
        "courseUrl": "https://www.ph.nat.tum.de/", "admissionUrl": "https://www.tum.de/en/studies/application",
        "admissionSummary": "Polo científico de Garching (Munique) integrado a institutos Max Planck e indústria de semicondutores/automação da Baviera.",
        "highlights": ["Semicondutores", "Fusão Nuclear (IPP)", "Biofísica", "Nêutrons & Materiais"],
        "partnerLabs": ["Max Planck Institute (IPP/MPQ)", "FRM II Reactor", "Siemens / Infineon / BMW"],
    },
    {
        "id": "rwth-aachen", "acronym": "RWTH Aachen", "name": "RWTH Aachen University",
        "city": "Aachen", "country": "Alemanha", "iso": "DEU", "flag": "🇩🇪", "continent": "Europa",
        "lat": 50.778, "lon": 6.060, "accentColor": "#818cf8",
        "degreeName": "Technische Physik / Engineering Physics", "duration": "3 + 2 anos", "languages": "Alemão / Inglês",
        "tuitionNote": "Pública Gratuita (sem anuidade)",
        "courseUrl": "https://www.physik.rwth-aachen.de/", "admissionUrl": "https://www.rwth-aachen.de/cms/root/studium/Vor-dem-Studium/Bewerbung-um-einen-Studienplatz/",
        "admissionSummary": "Universidade técnica líder na Alemanha, sem mensalidade para estudantes internacionais e com forte ligação ao Forschungszentrum Jülich.",
        "highlights": ["Tecnologia Laser", "Física do Estado Sólido", "Supercomputação", "Nanoeletrônica"],
        "partnerLabs": ["Fraunhofer ILT (Lasers)", "Forschungszentrum Jülich", "CERN"],
    },
    {
        "id": "kth-sweden", "acronym": "KTH", "name": "KTH Royal Institute of Technology",
        "city": "Estocolmo", "country": "Suécia", "iso": "SWE", "flag": "🇸🇪", "continent": "Europa",
        "lat": 59.349, "lon": 18.070, "accentColor": "#2563eb",
        "degreeName": "Engineering Physics (Teknisk Fysik)", "duration": "5 anos (3 + 2)", "languages": "Sueco / Inglês (MSc)",
        "tuitionNote": "Bolsas Swedish Institute / KTH",
        "courseUrl": "https://www.kth.se/en/studies/master/engineering-physics", "admissionUrl": "https://www.kth.se/en/studies/master/how-to-apply",
        "admissionSummary": "Programa histórico de Teknisk Fysik na Escandinávia, com mestrado internacional em inglês em Fotônica, Teórica e Biomédica.",
        "highlights": ["Nanofísica", "Óptica & Fotônica", "Física Computacional", "Energia Nuclear"],
        "partnerLabs": ["AlbaNova University Center", "MAX IV / ESS", "Ericsson / ABB"],
    },
    {
        "id": "tudelft-nl", "acronym": "TU Delft", "name": "Delft University of Technology",
        "city": "Delft", "country": "Países Baixos", "iso": "NLD", "flag": "🇳🇱", "continent": "Europa",
        "lat": 52.002, "lon": 4.370, "accentColor": "#06b6d4",
        "degreeName": "Applied Physics (Technische Natuurkunde)", "duration": "3 + 2 anos", "languages": "Holandês / Inglês (MSc)",
        "tuitionNote": "Pública (Bolsas Justus & Louise)",
        "courseUrl": "https://www.tudelft.nl/en/education/programmes/masters/ap/msc-applied-physics", "admissionUrl": "https://www.tudelft.nl/en/education/admission-and-application",
        "admissionSummary": "Líder mundial em engenharia quântica (QuTech) e nanolitografia em parceria direta com a ASML.",
        "highlights": ["Computação Quântica (QuTech)", "Nanolitografia", "Óptica", "Física de Fluidos"],
        "partnerLabs": ["QuTech", "ASML", "Kavli Institute of Nanoscience Delft"],
    },
    {
        "id": "upc-barcelona", "acronym": "UPC", "name": "Universitat Politècnica de Catalunya",
        "city": "Barcelona", "country": "Espanha", "iso": "ESP", "flag": "🇪🇸", "continent": "Europa",
        "lat": 41.389, "lon": 2.113, "accentColor": "#a855f7",
        "degreeName": "Grau en Enginyeria Física", "duration": "4 anos", "languages": "Espanhol / Catalão / Inglês",
        "tuitionNote": "Pública (taxas UE acessíveis)",
        "courseUrl": "https://enginyeriafisica.etsetb.upc.edu/", "admissionUrl": "https://www.upc.edu/en/bachelors/access-and-admission",
        "admissionSummary": "Um dos melhores cursos específicos de Engenharia Física da Europa Mediterrânea, ao lado do ICFO e do Barcelona Supercomputing Center.",
        "highlights": ["Fotônica (ICFO)", "Nanotecnologia", "Supercomputação", "Biofísica"],
        "partnerLabs": ["ICFO (Institute of Photonic Sciences)", "ALBA Synchrotron", "BSC Supercomputing"],
    },
    # Ásia
    {
        "id": "utokyo-jp", "acronym": "UTokyo", "name": "The University of Tokyo",
        "city": "Tóquio", "country": "Japão", "iso": "JPN", "flag": "🇯🇵", "continent": "Ásia",
        "lat": 35.712, "lon": 139.762, "accentColor": "#ec4899",
        "degreeName": "Applied Physics (Faculty of Engineering)", "duration": "4 anos", "languages": "Japonês / Inglês",
        "tuitionNote": "Pública (Bolsas MEXT integrais)",
        "courseUrl": "https://www.ap.t.u-tokyo.ac.jp/en/", "admissionUrl": "https://www.u-tokyo.ac.jp/en/prospective-students/",
        "admissionSummary": "Departamento de Física Aplicada da Escola de Engenharia de Tóquio, referência mundial em spintrônica e materiais quânticos; bolsas MEXT para brasileiros.",
        "highlights": ["Spintrônica", "Semicondutores", "Óptica Quântica", "Supercondutividade"],
        "partnerLabs": ["RIKEN", "NIMS", "Sony / NTT Basic Research Labs"],
    },
    {
        "id": "nus-sg", "acronym": "NUS", "name": "National University of Singapore",
        "city": "Singapura", "country": "Singapura", "iso": "SGP", "flag": "🇸🇬", "continent": "Ásia",
        "lat": 1.296, "lon": 103.776, "accentColor": "#f59e0b",
        "degreeName": "B.Eng. Engineering Science / Applied Physics", "duration": "4 anos", "languages": "Inglês",
        "tuitionNote": "Bolsas ASEAN / SINGA (pós)",
        "courseUrl": "https://cde.nus.edu.sg/esp/", "admissionUrl": "https://www.nus.edu.sg/oam",
        "admissionSummary": "Formação interdisciplinar em nanotecnologia, energia solar e fotônica no principal polo tecnológico do Sudeste Asiático.",
        "highlights": ["Nanociência & 2D Materials", "Energia Solar", "Fotônica", "Sistemas Computacionais"],
        "partnerLabs": ["Centre for Quantum Technologies (CQT)", "A*STAR", "SERIS Solar Energy"],
    },
    {
        "id": "iit-bombay", "acronym": "IIT Bombay", "name": "Indian Institute of Technology Bombay",
        "city": "Mumbai", "country": "Índia", "iso": "IND", "flag": "🇮🇳", "continent": "Ásia",
        "lat": 19.133, "lon": 72.913, "accentColor": "#eab308",
        "degreeName": "B.Tech in Engineering Physics", "duration": "4 anos", "languages": "Inglês",
        "tuitionNote": "Pública Federal (Bolsas ICCR)",
        "courseUrl": "https://www.phy.iitb.ac.in/", "admissionUrl": "https://www.iitb.ac.in/newacadhome/toadmission.jsp",
        "admissionSummary": "Um dos programas de B.Tech em Engineering Physics mais concorridos da Ásia, com forte foco em microeletrônica e física computacional.",
        "highlights": ["Nanoeletrônica", "Fotônica", "Materiais Quânticos", "Simulação & IA"],
        "partnerLabs": ["TIFR Mumbai", "IITB Nanofabrication Facility", "ISRO / Indústria Tech"],
    },
    # Oceania
    {
        "id": "anu-au", "acronym": "ANU", "name": "Australian National University",
        "city": "Camberra", "country": "Austrália", "iso": "AUS", "flag": "🇦🇺", "continent": "Oceania",
        "lat": -35.277, "lon": 149.118, "accentColor": "#14b8a6",
        "degreeName": "Engineering & Applied Physics", "duration": "4 anos", "languages": "Inglês",
        "tuitionNote": "Pública (Bolsas Australia Awards)",
        "courseUrl": "https://physics.anu.edu.au/", "admissionUrl": "https://study.anu.edu.au/apply",
        "admissionSummary": "Principal escola de física aplicada da Austrália, com acelerador eletrostático próprio, pesquisa em fotônica, espaço e energia solar.",
        "highlights": ["Fotônica & Lasers", "Engenharia Espacial", "Física de Plasma", "Células Solares"],
        "partnerLabs": ["ANU Heavy Ion Accelerator", "Mount Stromlo Space Tech", "CSIRO"],
    },
    # África
    {
        "id": "stellenbosch-za", "acronym": "Stellenbosch", "name": "Stellenbosch University",
        "city": "Stellenbosch", "country": "África do Sul", "iso": "ZAF", "flag": "🇿🇦", "continent": "África",
        "lat": -33.932, "lon": 18.864, "accentColor": "#22c55e",
        "degreeName": "Applied & Laser Physics / Engineering", "duration": "4 anos", "languages": "Inglês",
        "tuitionNote": "Pública (Bolsas NRF / BRICS)",
        "courseUrl": "https://www.sun.ac.za/english/faculty/science/physics", "admissionUrl": "https://www.sun.ac.za/english/maties/apply",
        "admissionSummary": "Centro africano de referência em física de lasers, fotônica e radioastronomia (parceira do projeto SKA), com intercâmbios BRICS.",
        "highlights": ["Lasers & Fotônica", "Radioastronomia (SKA)", "Física Nuclear", "Materiais"],
        "partnerLabs": ["Laser Research Institute (LRI)", "iThemba LABS", "SKA South Africa"],
    },
]


def http_get(url: str, timeout: int = 20) -> bytes:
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


def build_world_map():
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


def write_world_card_svg(u: dict) -> str:
    col = u["accentColor"]
    title_line = u["name"][:46]
    deg_line = u["degreeName"][:52]
    labs = " · ".join(u["partnerLabs"][:3])[:62]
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
  <rect x="32" y="28" width="180" height="28" rx="14" fill="{col}" fill-opacity="0.22" stroke="{col}" stroke-opacity="0.7"/>
  <text x="122" y="47" text-anchor="middle" fill="#f8fafc" font-family="JetBrains Mono,monospace" font-size="12" font-weight="700">{u["acronym"]} · {u["iso"]}</text>
  <text x="32" y="96" fill="#f1f5f9" font-family="Inter,Segoe UI,sans-serif" font-weight="700" font-size="21">{title_line}</text>
  <text x="32" y="126" fill="#cbd5e1" font-family="Inter,Segoe UI,sans-serif" font-size="15">{u["city"]}, {u["country"]} ({u["continent"]})</text>
  <text x="32" y="164" fill="{col}" font-family="JetBrains Mono,monospace" font-size="13" font-weight="600">{deg_line}</text>
  <rect x="32" y="198" width="576" height="62" rx="10" fill="rgba(8,13,26,0.72)" stroke="rgba(148,163,184,0.22)"/>
  <text x="48" y="222" fill="#94a3b8" font-family="JetBrains Mono,monospace" font-size="11">LABORATÓRIOS &amp; ECOSSISTEMA PARCEIRO</text>
  <text x="48" y="244" fill="#e2e8f0" font-family="Inter,Segoe UI,sans-serif" font-size="13" font-weight="600">{labs}</text>
  <text x="32" y="296" fill="#94a3b8" font-family="JetBrains Mono,monospace" font-size="11">ENGENHARIA FÍSICA NO MUNDO · ENGFÍSICA BRASIL (OFFLINE)</text>
</svg>
"""
    out = WORLD_ASSETS / f"{u['id']}.svg"
    out.write_text(svg, encoding="utf-8")
    return f"./assets/world/{out.name}"


def main():
    n_countries = build_world_map()
    assert n_countries >= 150, f"Expected >= 150 countries, got {n_countries}"

    out_unis = []
    for u in WORLD_UNIVERSITIES:
        img_path = write_world_card_svg(u)
        out_unis.append({**u, "image": img_path})

    payload = {
        "updatedAt": "2026-12-15",
        "count": len(out_unis),
        "universities": out_unis,
    }
    UNI_OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {UNI_OUT} ({len(out_unis)} global universities, {UNI_OUT.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
