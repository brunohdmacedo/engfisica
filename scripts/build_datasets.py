#!/usr/bin/env python3
"""
Builds and validates web/data/catalog.json and web/data/universities.json
for EngFísica Brasil across all 11 public Brazilian Engenharia Física courses.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "web" / "data"


def book(title, author, edition, publisher, tag, tip):
    return {
        "title": title,
        "author": author,
        "edition": edition,
        "publisher": publisher,
        "tag": tag,
        "tip": tip,
    }


def make_phases(p1, p2, p3, p4):
    return [
        {"weeks": "Semanas 1–4", "title": p1[0], "focus": p1[1], "milestones": p1[2]},
        {"weeks": "Semanas 5–8", "title": p2[0], "focus": p2[1], "milestones": p2[2]},
        {"weeks": "Semanas 9–12", "title": p3[0], "focus": p3[1], "milestones": p3[2]},
        {"weeks": "Semanas 13–16", "title": p4[0], "focus": p4[1], "milestones": p4[2]},
    ]


def tpl(
    tid,
    name,
    axis,
    diff,
    hours_wk,
    summary,
    topics,
    basic_books,
    comp_books,
    dist,
    phases,
    tips,
    session_min=90,
):
    assert sum(dist.values()) == 100, f"Distribution must sum to 100 for {tid}"
    return {
        "id": tid,
        "defaultName": name,
        "axis": axis,
        "difficulty": diff,
        "recommendedStudyHoursPerWeek": hours_wk,
        "summary": summary,
        "topics": topics,
        "books": {
            "basic": basic_books,
            "complementary": comp_books,
        },
        "studyPlan": {
            "distribution": dist,
            "phases": phases,
            "tips": tips,
            "idealSessionMinutes": session_min,
        },
    }


AXES = {
    "matematica": {"label": "Matemática & Métodos", "color": "#818cf8"},
    "fisica_basica": {"label": "Física Básica & Experimental", "color": "#38bdf8"},
    "fisica_avancada": {"label": "Física Moderna & Avançada", "color": "#a855f7"},
    "computacao": {"label": "Computação & Simulação", "color": "#06b6d4"},
    "eletronica_controle": {"label": "Eletrônica, Circuitos & Controle", "color": "#f59e0b"},
    "materiais_optica": {"label": "Materiais, Óptica & Fotônica", "color": "#10b981"},
    "engenharia_gestao": {"label": "Engenharia, Química & Gestão", "color": "#ec4899"},
    "pratica_tcc": {"label": "Projetos, Estágio & TCC", "color": "#f97316"},
}


# Reusable classic textbooks
B_STEWART_1 = book("Cálculo - Vol. 1", "James Stewart", "8ª ed.", "Cengage Learning", "Referência Principal", "Excelente para visualização geométrica e listas progressivas de exercícios.")
B_STEWART_2 = book("Cálculo - Vol. 2", "James Stewart", "8ª ed.", "Cengage Learning", "Referência Principal", "Essencial para integrais múltiplas, curvas e campos vetoriais.")
B_GUIDORIZZI_1 = book("Um Curso de Cálculo - Vol. 1", "Hamilton Luiz Guidorizzi", "6ª ed.", "LTC", "Rigor Matemático", "Ideal para demonstrar teoremas e resolver exercícios clássicos das federais.")
B_GUIDORIZZI_2 = book("Um Curso de Cálculo - Vol. 2", "Hamilton Luiz Guidorizzi", "6ª ed.", "LTC", "Rigor Matemático", "Aprofunda funções de várias variáveis, derivadas parciais e máximos/mínimos.")
B_GUIDORIZZI_3 = book("Um Curso de Cálculo - Vol. 3", "Hamilton Luiz Guidorizzi", "6ª ed.", "LTC", "Rigor Matemático", "Indispensável para integrais de linha, superfície e Teoremas de Stokes/Gauss.")
B_ANTON_ALG = book("Álgebra Linear com Aplicações", "Howard Anton & Chris Rorres", "10ª ed.", "Bookman", "Didático & Aplicado", "Ótima ponte entre matrizes, transformações lineares e problemas de engenharia.")
B_BOLDRINI = book("Álgebra Linear", "José Luiz Boldrini et al.", "3ª ed.", "Harbra", "Clássico Nacional", "Muito adotado em USP, UNICAMP e UFSCar; excelente para espaços vetoriais e autovalores.")
B_WINTERLE = book("Vetores e Geometria Analítica", "Paulo Winterle", "2ª ed.", "Pearson", "Base Vetorial", "Didática direta para produto escalar, vetorial, retas, planos e cônicas.")
B_BOYCE = book("Equações Diferenciais Elementares e Problemas de Valores de Contorno", "William E. Boyce & Richard C. DiPrima", "11ª ed.", "LTC", "Referência Principal", "Padrão-ouro para EDOs lineares, Laplace e séries de Fourier.")
B_ZILL = book("Equações Diferenciais com Aplicações em Modelagem", "Dennis G. Zill", "10ª ed.", "Cengage", "Modelagem Física", "Bons exemplos de circuitos RLC, oscilações acopladas e resfriamento.")
B_ARFKEN = book("Mathematical Methods for Physicists", "George B. Arfken, Hans J. Weber & Frank E. Harris", "7ª ed.", "Academic Press", "Bíblia da Física Matemática", "Referência completa de análise vetorial, funções especiais, Sturm-Liouville e Green.")
B_BUTKOV = book("Física Matemática", "Eugene Butkov", "1ª ed.", "LTC", "Clássico em Português", "Explicações muito claras sobre análise complexa, Fourier e funções de Bessel/Legendre.")
B_BROWN_CHURCHILL = book("Variáveis Complexas e Aplicações", "James Ward Brown & Ruel V. Churchill", "9ª ed.", "AMGH", "Análise Complexa", "Excelente para resíduos, mapeamento conforme e integrais de contorno.")

B_MOYSES_1 = book("Curso de Física Básica: Mecânica (Vol. 1)", "H. Moysés Nussenzveig", "5ª ed.", "Blucher", "Rigor Brasileiro", "Prepara o raciocínio físico profundo exigido em Engenharia Física.")
B_MOYSES_2 = book("Curso de Física Básica: Fluidos, Oscilações e Ondas, Calor (Vol. 2)", "H. Moysés Nussenzveig", "5ª ed.", "Blucher", "Rigor Brasileiro", "Capítulos de oscilações amortecidas/forçadas e termodinâmica são insubstituíveis.")
B_MOYSES_3 = book("Curso de Física Básica: Eletromagnetismo (Vol. 3)", "H. Moysés Nussenzveig", "2ª ed.", "Blucher", "Rigor Brasileiro", "Constrói o eletromagnetismo com cálculo vetorial rigoroso desde o início.")
B_MOYSES_4 = book("Curso de Física Básica: Ótica, Relatividade, Física Quântica (Vol. 4)", "H. Moysés Nussenzveig", "2ª ed.", "Blucher", "Rigor Brasileiro", "Excelente transição entre óptica física, relatividade e introdução à quântica.")
B_HALLIDAY_1 = book("Fundamentos de Física - Vol. 1: Mecânica", "David Halliday, Robert Resnick & Jearl Walker", "10ª ed.", "LTC", "Base & Problemas", "Use para ganhar fluência rápida em problemas antes de ir para o Moysés.")
B_HALLIDAY_2 = book("Fundamentos de Física - Vol. 2: Gravitação, Ondas e Termodinâmica", "David Halliday, Robert Resnick & Jearl Walker", "10ª ed.", "LTC", "Base & Problemas", "Bons exercícios conceituais de fluidos, ondas estacionárias e máquinas térmicas.")
B_HALLIDAY_3 = book("Fundamentos de Física - Vol. 3: Eletromagnetismo", "David Halliday, Robert Resnick & Jearl Walker", "10ª ed.", "LTC", "Base & Problemas", "Excelente para treinar Lei de Gauss, Ampère, Faraday e circuitos AC.")
B_HALLIDAY_4 = book("Fundamentos de Física - Vol. 4: Óptica e Física Moderna", "David Halliday, Robert Resnick & Jearl Walker", "10ª ed.", "LTC", "Base & Problemas", "Bom ponto de partida para interferência, difração, efeito fotoelétrico e Bohr.")
B_TIPLER = book("Física para Cientistas e Engenheiros (Vols. 1–3)", "Paul A. Tipler & Gene Mosca", "6ª ed.", "LTC", "Complementar", "Rico em aplicações tecnológicas e exemplos numéricos de engenharia.")
B_TAYLOR_ERR = book("Introdução à Análise de Erros", "John R. Taylor", "2ª ed.", "Bookman", "Bíblia do Laboratório", "Essencial para propagação de incertezas, regressão linear e tratamento de dados.")
B_VUOLO = book("Fundamentos da Teoria de Erros", "José Henrique Vuolo", "2ª ed.", "Blucher", "Clássico de Lab", "Muito usado nos laboratórios didáticos de Física da USP e federais.")

B_THORNTON = book("Dinâmica Clássica de Partículas e Sistemas", "Stephen T. Thornton & Jerry B. Marion", "5ª ed.", "Cengage", "Referência Principal", "Melhor texto didático de Lagrangiana, Hamiltoniana e oscilações acopladas.")
B_GOLDSTEIN = book("Classical Mechanics", "Herbert Goldstein, Charles Poole & John Safko", "3ª ed.", "Addison-Wesley", "Aprofundamento", "Referência avançada para transformações canônicas, Poisson e corpo rígido.")
B_GRIFFITHS_EM = book("Eletrodinâmica", "David J. Griffiths", "3ª ed.", "Pearson", "Referência Principal", "Texto mais amado de eletromagnetismo: claro, rigoroso e com problemas brilhantes.")
B_REITZ = book("Fundamentos da Teoria Eletromagnética", "John R. Reitz, Frederick J. Milford & Robert W. Christy", "3ª ed.", "Campus/Elsevier", "Complementar", "Ótimo para campos em meios materiais, multipolos e equações de Maxwell.")
B_EISBERG = book("Física Quântica: Átomos, Moléculas, Sólidos, Núcleos e Partículas", "Robert Eisberg & Robert Resnick", "1ª ed.", "Elsevier", "Ponte Moderna → Quântica", "Excelente para entender os experimentos históricos e Schrödinger 1D/3D.")
B_GRIFFITHS_QM = book("Mecânica Quântica", "David J. Griffiths", "2ª ed.", "Pearson", "Referência Principal", "Abordagem direta da equação de Schrödinger, formalismo de Dirac e spin.")
B_SAKURAI = book("Mecânica Quântica Moderna", "J. J. Sakurai & Jim Napolitano", "2ª ed.", "Bookman", "Nível Avançado", "Fundamental para formalismo de kets, momento angular e teoria de perturbação.")
B_CALLEN = book("Thermodynamics and an Introduction to Thermostatistics", "Herbert B. Callen", "2ª ed.", "Wiley", "Referência Teórica", "Formulação axiomática elegante via entropia e potenciais termodinâmicos.")
B_SALINAS = book("Introdução à Física Estatística", "Sílvio R. A. Salinas", "2ª ed.", "EdUSP", "Referência Nacional", "Texto claro e rigoroso sobre ensembles microcanônico, canônico, Fermi-Dirac e Bose-Einstein.")
B_REIF = book("Fundamentals of Statistical and Thermal Physics", "Frederick Reif", "1ª ed.", "Waveland Press", "Clássico Completo", "Ótima integração entre teoria cinética, transporte e mecânica estatística.")
B_KITTEL = book("Introdução à Física do Estado Sólido", "Charles Kittel", "8ª ed.", "LTC", "Referência Principal", "Padrão clássico para redes cristalinas, fônons, bandas de energia e semicondutores.")
B_ASHCROFT = book("Física do Estado Sólido", "Neil W. Ashcroft & N. David Mermin", "1ª ed.", "Cengage", "Aprofundamento Teórico", "Indispensável para teoria de Bloch, superfície de Fermi e propriedades eletrônicas.")

B_LUTZ = book("Aprendendo Python", "Mark Lutz", "5ª ed.", "Novatec", "Base Python", "Cobre fundamentos da linguagem para scripts científicos e automação.")
B_NEWMAN = book("Computational Physics", "Mark Newman", "1ª ed.", "CreateSpace", "Física Computacional", "Excelente para Python científico aplicado a EDOs, Monte Carlo e Fourier.")
B_RUGGIERO = book("Cálculo Numérico: Aspectos Teóricos e Computacionais", "Márcia A. G. Ruggiero & Vera L. R. Lopes", "2ª ed.", "Makron Books", "Clássico Nacional", "Muito usado no Brasil para raízes, interpolação, quadratura e sistemas lineares.")
B_CHAPRA = book("Métodos Numéricos para Engenharia", "Steven C. Chapra & Raymond P. Canale", "7ª ed.", "McGraw-Hill", "Aplicado à Engenharia", "Didático para algoritmos numéricos e análise de erro de truncamento.")
B_CORMEN = book("Algoritmos: Teoria e Prática", "Thomas H. Cormen et al.", "3ª ed.", "Elsevier", "Estruturas & Complexidade", "Referência definitiva para análise assintótica, grafos e algoritmos eficientes.")

B_SADIKU = book("Fundamentos de Circuitos Elétricos", "Charles K. Alexander & Matthew N. O. Sadiku", "5ª ed.", "AMGH", "Referência Principal", "Melhor livro de análise nodal/malhas, Thévenin, fasores e Laplace em circuitos.")
B_BOYLESTAD = book("Dispositivos Eletrônicos e Teoria de Circuitos", "Robert L. Boylestad & Louis Nashelsky", "11ª ed.", "Pearson", "Eletrônica Analógica", "Padrão para diodos, TBJ, MOSFET e análise em pequenos sinais.")
B_SEDRA = book("Microeletrônica", "Adel S. Sedra & Kenneth C. Smith", "5ª ed.", "Pearson", "Aprofundamento", "Essencial para amplificadores operacionais, resposta em frequência e CMOS.")
B_TOCCI = book("Sistemas Digitais: Princípios e Aplicações", "Ronald J. Tocci, Neal S. Widmer & Gregory L. Moss", "12ª ed.", "Pearson", "Eletrônica Digital", "Base completa de lógica booleana, flip-flops, contadores e microcontroladores.")
B_OGATA = book("Engenharia de Controle Moderno", "Katsuhiko Ogata", "5ª ed.", "Pearson", "Referência Principal", "Bíblia de modelagem de sistemas, lugar das raízes, Bode, Nyquist e PID.")
B_NISE = book("Engenharia de Sistemas de Controle", "Norman S. Nise", "7ª ed.", "LTC", "Didática Visual", "Ótimo complemento ao Ogata com diagramas de blocos e espaço de estados claros.")
B_BALBINOT = book("Instrumentação e Fundamentos de Medidas (Vols. 1 e 2)", "Alexandre Balbinot & Valner J. Brusamarello", "2ª ed.", "LTC", "Instrumentação Nacional", "Excelente para sensores, condicionamento de sinais, pontes e transdutores.")

B_CALLISTER = book("Ciência e Engenharia de Materiais: Uma Introdução", "William D. Callister Jr. & David G. Rethwisch", "10ª ed.", "LTC", "Referência Principal", "Base universal de estruturas cristalinas, diagramas de fases e propriedades mecânicas/elétricas.")
B_PADILHA = book("Materiais de Engenharia: Microestrutura e Propriedades", "Angelo Fernando Padilha", "1ª ed.", "Hemus", "Caracterização", "Muito bom para difração de raios X, microscopia eletrônica e técnicas térmicas.")
B_HECHT = book("Óptica", "Eugene Hecht", "4ª ed.", "Fundação Calouste Gulbenkian / Pearson", "Referência Principal", "Obra mais completa de óptica geométrica, polarização, interferometria e difração.")
B_SALEH = book("Fundamentals of Photonics", "Bahaa E. A. Saleh & Malvin Carl Teich", "3ª ed.", "Wiley", "Fotônica & Lasers", "Referência de ponta para óptica guiada, fibras ópticas, lasers e optoeletrônica.")
B_FOX = book("Introdução à Mecânica dos Fluidos", "Robert W. Fox, Alan T. McDonald & Philip J. Pritchard", "9ª ed.", "LTC", "Fluidos", "Excelente para volume de controle, Navier-Stokes, camada limite e escoamento em dutos.")
B_INCROPERA = book("Fundamentos de Transferência de Calor e de Massa", "Theodore L. Bergman, Adrienne S. Lavine, Frank P. Incropera", "8ª ed.", "LTC", "Fenômenos de Transporte", "Padrão mundial para condução, convecção, radiação e trocadores de calor.")
B_BEER = book("Mecânica dos Materiais", "Ferdinand P. Beer et al.", "7ª ed.", "AMGH", "Resistência dos Materiais", "Claro para tensão, deformação, torção, flexão e círculo de Mohr.")
B_ATKINS = book("Princípios de Química: Questionando a Vida Moderna e o Meio Ambiente", "Peter Atkins & Loretta Jones", "7ª ed.", "Bookman", "Química Base", "Liga estrutura atômica e termoquímica diretamente aos princípios físicos.")
B_BROWN_CHEM = book("Química: A Ciência Central", "Theodore L. Brown et al.", "13ª ed.", "Pearson", "Referência Geral", "Ótima cobertura de ligações químicas, equilíbrio e eletroquímica.")
B_MONTGOMERY = book("Estatística Aplicada e Probabilidade para Engenheiros", "Douglas C. Montgomery & George C. Runger", "6ª ed.", "LTC", "Estatística", "Referência em testes de hipótese, ANOVA e controle estatístico de processos.")
B_FRENCH = book("Desenho Técnico e Tecnologia Gráfica", "Thomas E. French & Charles J. Vierck", "8ª ed.", "Globo", "Desenho Técnico", "Clássico para projeções ortogonais, cortes e normas técnicas ABNT.")
B_ECO = book("Como se Faz uma Tese", "Umberto Eco", "24ª ed.", "Perspectiva", "Metodologia", "Ajuda a estruturar revisão bibliográfica, recorte e redação científica do TCC.")


def build_catalog():
    templates = [
        # --- MATEMÁTICA ---
        tpl(
            "calc_1", "Cálculo Diferencial e Integral I", "matematica", 4, 6,
            "Fundamentos de limites, continuidade, derivadas de funções de uma variável real, otimização, integrais definidas e indefinidas e o Teorema Fundamental do Cálculo.",
            ["Números reais, funções elementares e modelagem", "Limites laterais, limites no infinito e continuidade", "Definição de derivada e regras de derivação", "Taxas relacionadas e aproximação linear", "Otimização, máximos, mínimos e esboço de curvas", "Integral de Riemann e Teorema Fundamental do Cálculo", "Técnicas de integração: substituição e por partes", "Cálculo de áreas e volumes de sólidos de revolução"],
            [B_STEWART_1, B_GUIDORIZZI_1], [book("Cálculo A", "Diva Marília Flemming & Mirian Buss Gonçalves", "6ª ed.", "Pearson", "Apoio Inicial", "Excelente para revisar funções e ganhar ritmo nas primeiras listas.")],
            {"theoryPct": 30, "exercisesPct": 60, "labProjectPct": 10},
            make_phases(
                ("Domínio de Funções e Limites", "Revisar pré-cálculo e dominar limites indeterminados e continuidade.", "Resolver 40+ exercícios de limites sem consultar gabarito"),
                ("Derivação e Aplicações Físicas", "Interpretar derivada como taxa de variação e otimizar problemas reais.", "Dominar regra da cadeia e problemas de máximo/mínimo"),
                ("Integração e Teorema Fundamental", "Conectar antiderivadas com áreas e trabalho mecânico.", "Completar listas de substituição simples e por partes"),
                ("Revisão Integrada e Provas Antigas", "Simular provas cronometradas focando em técnicas mistas.", "Fazer 3 simulados completos de 2h"),
            ),
            ["Faça exercícios todos os dias em blocos curtos: cálculo se aprende na ponta do lápis.", "Não pule pré-cálculo (trigonometria e logaritmos) na semana 1 — ele volta em toda derivada.", "Entenda o significado geométrico de derivada e integral antes de decorar fórmulas."],
            90,
        ),
        tpl(
            "calc_2", "Cálculo Diferencial e Integral II", "matematica", 4, 6,
            "Técnicas avançadas de integração, integrais impróprias, sequências e séries numéricas/potências, funções vetoriais e introdução ao cálculo de várias variáveis.",
            ["Integração trigonométrica e frações parciais", "Integrais impróprias e critérios de convergência", "Sequências numéricas e séries infinitas", "Testes de convergência (razão, raiz, comparação)", "Séries de potências, Taylor e Maclaurin", "Curvas paramétricas e coordenadas polares", "Funções vetoriais, velocidade e curvatura", "Limites e derivadas parciais em R² e R³"],
            [B_STEWART_2, B_GUIDORIZZI_2], [B_STEWART_1],
            {"theoryPct": 30, "exercisesPct": 60, "labProjectPct": 10},
            make_phases(
                ("Técnicas Avançadas e Impróprias", "Consolidar substituição trigonométrica, frações parciais e limites impróprios.", "Lista completa de técnicas mistas de integração"),
                ("Séries Numéricas e Convergência", "Construir fluxograma mental para escolher o teste de convergência certo.", "Classificar 30 séries diferentes em sequência"),
                ("Séries de Taylor e Aplicações em Física", "Expandir sin(x), cos(x), exp(x) e (1+x)^n para aproximações físicas.", "Derivar expansões de Taylor até ordem 4"),
                ("Funções de Várias Variáveis", "Visualizar superfícies de nível, derivadas parciais e plano tangente.", "Simulado geral P2/P3 com foco em séries e parciais"),
            ),
            ["Séries de Taylor são a ferramenta mais usada em toda a Física — domine as expansões padrão.", "Monte uma tabela-resumo dos 7 testes de convergência de séries."],
            90,
        ),
        tpl(
            "calc_3", "Cálculo Vetorial e Integrais Múltiplas", "matematica", 5, 6,
            "Diferenciabilidade em R^n, gradiente, regra da cadeia, máximos e mínimos com multiplicadores de Lagrange, integrais duplas e triplas, campos vetoriais e Teoremas de Green, Stokes e Gauss.",
            ["Derivada direcional, vetor gradiente e plano tangente", "Regra da cadeia multivariável e Jacobiano", "Multiplicadores de Lagrange e extremos condicionados", "Integrais duplas e triplas em coordenadas cartesianas", "Mudança de variáveis: polares, cilíndricas e esféricas", "Campos vetoriais, divergente e rotacional", "Integrais de linha e campos conservativos", "Integrais de superfície e Teoremas de Green, Stokes e Gauss"],
            [B_STEWART_2, B_GUIDORIZZI_3], [book("Div, Grad, Curl, and All That", "H. M. Schey", "4ª ed.", "W. W. Norton", "Intuição Vetorial", "Leitura rápida que faz divergente e rotacional clicarem para o Eletromagnetismo.")],
            {"theoryPct": 30, "exercisesPct": 60, "labProjectPct": 10},
            make_phases(
                ("Gradiente e Otimização", "Interpretar geometricamente gradiente e aplicar multiplicadores de Lagrange.", "Resolver 15 problemas de otimização com restrição"),
                ("Integrais Múltiplas e Coordenadas", "Treinar esboço de regiões 3D e troca para cilíndricas e esféricas.", "Dominar Jacobianos r, ρ²sin(φ)"),
                ("Campos Vetoriais e Integrais de Linha", "Parametrizar curvas e testar campos conservativos via rotacional.", "Lista de integrais de linha e trabalho"),
                ("Green, Stokes e Divergência de Gauss", "Conectar os três grandes teoremas integrais para preparar Física III/EM.", "Mapear quando usar cada teorema em provas"),
            ),
            ["Desenhe SEMPRE a região de integração antes de escrever os limites.", "Cálculo III é a base direta do Eletromagnetismo (Maxwell): não apenas decore, visualize fluxos e circulações."],
            90,
        ),
        tpl(
            "gaal", "Geometria Analítica e Álgebra Linear", "matematica", 3, 5,
            "Álgebra vetorial em R² e R³, retas, planos, cônicas, sistemas lineares, matrizes, espaços vetoriais, transformações lineares, autovalores, autovetores e diagonalização.",
            ["Vetores, produto escalar, vetorial e misto", "Equações da reta e do plano no espaço", "Matrizes, determinantes e escalonamento de Gauss", "Espaços vetoriais, subespaços, base e dimensão", "Transformações lineares e matriz de mudança de base", "Produto interno e ortogonalização de Gram-Schmidt", "Autovalores, autovetores e polinômio característico", "Diagonalização de operadores simétricos e formas quadráticas"],
            [B_ANTON_ALG, B_BOLDRINI], [B_WINTERLE],
            {"theoryPct": 35, "exercisesPct": 55, "labProjectPct": 10},
            make_phases(
                ("Vetores, Retas e Planos", "Visualizar operações vetoriais e resolver sistemas lineares por escalonamento.", "Lista de geometria espacial"),
                ("Espaços Vetoriais e Bases", "Provar subespaços e testar independência linear.", "10 demonstrações curtas de base e dimensão"),
                ("Transformações Lineares", "Relacionar núcleo, imagem e representação matricial.", "Teorema do Núcleo e da Imagem em exercícios"),
                ("Autovalores e Diagonalização", "Calcular autovetores e diagonalizar matrizes simétricas (base da Quântica!).", "Diagonalizar 10 matrizes 2x2 e 3x3"),
            ),
            ["Autovalores e autovetores voltarão em Mecânica Clássica (modos normais) e Mecânica Quântica (observáveis).", "Pratique escalonamento com cuidado: erros de sinal são o maior vilão."],
            90,
        ),
        tpl(
            "edo", "Equações Diferenciais Ordinárias", "matematica", 4, 5,
            "EDOs de 1ª e 2ª ordens, equações lineares com coeficientes constantes, variação dos parâmetros, transformada de Laplace, soluções por séries de potências e sistemas lineares de EDOs.",
            ["EDOs de 1ª ordem: separáveis, lineares e exatas", "Modelagem física: decaimento, circuitos RC/RL e arrasto", "EDOs lineares de 2ª ordem homogêneas", "Coeficientes a determinar e variação de parâmetros", "Oscilações livres, amortecidas, forçadas e ressonância", "Transformada de Laplace e função degrau/delta de Dirac", "Soluções em séries de potências (Frobenius)", "Sistemas de EDOs lineares e plano de fase"],
            [B_BOYCE, B_ZILL], [B_GUIDORIZZI_2],
            {"theoryPct": 30, "exercisesPct": 60, "labProjectPct": 10},
            make_phases(
                ("EDOs de 1ª Ordem e Modelos", "Identificar o tipo da EDO rapidamente e aplicar fator integrante.", "Fluxograma de classificação de EDOs 1ª ordem"),
                ("EDOs de 2ª Ordem e Ressonância", "Dominar equação característica, Wronskiano e oscilações forçadas.", "Analisar regimes subcrítico, crítico e supercrítico"),
                ("Transformada de Laplace", "Resolver problemas de valor inicial com funções descontínuas e impulsos.", "Tabela de transformadas e frações parciais"),
                ("Séries e Sistemas Lineares", "Conectar autovalores da Álgebra Linear com sistemas de EDOs.", "Resolver 6 sistemas 2x2 e esboçar retratos de fase"),
            ),
            ["Sempre derive sua solução e substitua de volta na EDO para conferir.", "A conexão entre Laplace e função de transferência será usada diretamente em Controle."],
            90,
        ),
        tpl(
            "fis_mat", "Física Matemática e Métodos Avançados", "matematica", 5, 6,
            "Análise complexa (funções analíticas, resíduos), séries e transformadas de Fourier, equações diferenciais parciais clássicas (onda, calor, Laplace), funções especiais (Legendre, Bessel, Hermite) e funções de Green.",
            ["Funções de variável complexa e condições de Cauchy-Riemann", "Teorema de Cauchy, séries de Laurent e cálculo de resíduos", "Séries de Fourier e problemas de Sturm-Liouville", "Transformada de Fourier e aplicações em sinais/ondas", "Separação de variáveis em EDPs (Laplace, Calor, Onda)", "Polinômios de Legendre e harmônicos esféricos", "Funções de Bessel e aplicações cilíndricas", "Introdução às funções de Green e deltas de Dirac"],
            [B_ARFKEN, B_BUTKOV], [B_BROWN_CHURCHILL],
            {"theoryPct": 40, "exercisesPct": 50, "labProjectPct": 10},
            make_phases(
                ("Análise Complexa e Resíduos", "Dominar analiticidade, polos e cálculo de integrais reais por contorno.", "Resolver 12 integrais por resíduos"),
                ("Séries e Transformadas de Fourier", "Decompor funções periódicas e não-periódicas no espaço de frequências.", "Calcular espectros de pulso retangular e gaussiana"),
                ("Separação de Variáveis em EDPs", "Resolver equação de Laplace e do calor em retângulos, discos e esferas.", "Deduzir soluções em coordenadas cartesianas e polares"),
                ("Funções Especiais e Green", "Trabalhar com Legendre, Bessel e ortogonalidade em problemas de contorno.", "Lista integrada estilo prova de Física Matemática"),
            ),
            ["Entenda que Legendre/Bessel/Hermite são apenas 'senos e cossenos' adaptados à simetria esférica, cilíndrica e quântica.", "Use Python/SymPy apenas para conferir suas contas manuais."],
            120,
        ),
        tpl(
            "prob_est", "Probabilidade e Estatística Aplicada", "matematica", 3, 4,
            "Análise exploratória de dados, teoria da probabilidade, variáveis aleatórias discretas e contínuas, distribuições clássicas, intervalos de confiança, testes de hipótese, regressão linear e controle estatístico.",
            ["Estatística descritiva e visualização de dados experimentais", "Axiomas de probabilidade, Teorema de Bayes e independência", "Variáveis aleatórias discretas (Binomial, Poisson)", "Variáveis contínuas (Normal, Exponencial, Qui-quadrado, t-Student)", "Teorema Central do Limite e distribuição amostral", "Estimação pontual e intervalos de confiança", "Testes de hipótese (paramétricos e aderência)", "Regressão linear simples, correlação e análise de variância (ANOVA)"],
            [B_MONTGOMERY, B_TAYLOR_ERR], [book("Probabilidade e Estatística para Engenharia e Ciências", "Jay L. Devore", "9ª ed.", "Cengage", "Exemplos Práticos", "Muitos conjuntos de dados industriais e laboratoriais.")],
            {"theoryPct": 30, "exercisesPct": 50, "labProjectPct": 20},
            make_phases(
                ("Probabilidade e Bayes", "Consolidar probabilidade condicional e árvore de eventos.", "15 problemas de Bayes aplicados a sensores/testes"),
                ("Distribuições Discretas e Contínuas", "Saber modelar contagens (Poisson) e ruído de medição (Gaussiana).", "Usar tabelas Z/t ou Python scipy.stats"),
                ("Inferência e Testes de Hipótese", "Formular H0/H1, calcular p-valor e evitar erros tipo I e II.", "Estudo de caso com dados experimentais reais"),
                ("Regressão e ANOVA", "Ajustar modelos lineares e avaliar R² e resíduos.", "Mini-projeto de análise estatística em Python/R"),
            ),
            ["Poisson e Gaussiana aparecem diretamente em física nuclear, fotônica e ruído eletrônico.", "Pratique regressão linear ponderada para seus relatórios de Física Experimental."],
            90,
        ),
        tpl(
            "calc_num", "Cálculo Numérico e Métodos Computacionais", "matematica", 3, 5,
            "Erros numéricos e aritmética de ponto flutuante, raízes de equações, resolução de sistemas lineares e autovalores, interpolação polinomial, ajuste por mínimos quadrados, integração numérica e EDOs numéricas.",
            ["Representação de ponto flutuante, arredondamento e truncamento", "Zeros de funções: Bisseção, Newton-Raphson e Secante", "Sistemas lineares: Eliminação de Gauss, LU, Jacobi e Gauss-Seidel", "Interpolação de Lagrange e Newton; Splines cúbicas", "Ajuste de curvas por Mínimos Quadrados linear e não-linear", "Integração numérica: Trapézios, Simpson e Quadratura Gaussiana", "Diferenciação numérica e análise de estabilidade", "Métodos de Euler e Runge-Kutta (RK4) para EDOs"],
            [B_RUGGIERO, B_CHAPRA], [B_NEWMAN],
            {"theoryPct": 25, "exercisesPct": 35, "labProjectPct": 40},
            make_phases(
                ("Erros e Raízes de Equações", "Implementar Bisseção e Newton-Raphson e comparar taxas de convergência.", "Código Python comparando iterações"),
                ("Álgebra Linear Numérica", "Resolver sistemas mal condicionados via fatoração LU e métodos iterativos.", "Implementar Gauss-Seidel com critério de parada"),
                ("Interpolação, Ajuste e Quadratura", "Implementar Simpson composto e ajuste por mínimos quadrados.", "Ajustar dados experimentais com gráficos"),
                ("Runge-Kutta para Sistemas Físicos", "Simular pêndulo não-linear ou oscilador acoplado via RK4.", "Projeto computacional final documentado"),
            ),
            ["Sempre teste seu algoritmo numérico contra um caso com solução analítica conhecida.", "Aprenda a estimar a ordem do erro O(h^p) variando o passo h."],
            90,
        ),

        # --- FÍSICA BÁSICA & EXPERIMENTAL ---
        tpl(
            "fis_1", "Física I — Mecânica Clássica Básica", "fisica_basica", 4, 6,
            "Cinemática vetorial, Leis de Newton, trabalho e energia, conservação do momento linear e colisões, dinâmica do corpo rígido, torque, momento angular, estática e gravitação universal.",
            ["Grandezas físicas, análise dimensional e vetores", "Cinemática 1D, 2D (projéteis) e movimento circular", "Leis de Newton e forças de atrito", "Trabalho, energia cinética, potencial e conservação", "Centro de massa, impulso e colisões elásticas/inelásticas", "Cinemática e dinâmica rotacional; momento de inércia", "Momento angular, conservação e rolamento sem deslizamento", "Equilíbrio estático e gravitação newtoniana"],
            [B_MOYSES_1, B_HALLIDAY_1], [B_TIPLER],
            {"theoryPct": 30, "exercisesPct": 60, "labProjectPct": 10},
            make_phases(
                ("Cinemática Vetorial e Dinâmica", "Desenhar diagramas de corpo livre impecáveis em qualquer referencial.", "Resolver 25 problemas de blocos, polias e planos"),
                ("Energia e Leis de Conservação", "Escolher entre abordagem Newtoniana e energética conforme o problema.", "Dominar colisões 2D e centro de massa"),
                ("Corpo Rígido e Momento Angular", "Calcular momentos de inércia por integração e aplicar τ = dL/dt.", "Lista completa de rolamento e precessão básica"),
                ("Gravitação e Revisão Geral", "Integrar leis de Kepler com conservação de energia e momento angular.", "Resolver 3 provas anteriores completas"),
            ),
            ["Comece entendendo o conceito no Halliday e consolide a maturidade matemática no Moysés.", "Diagrama de corpo livre completo resolve metade de qualquer questão de mecânica."],
            90,
        ),
        tpl(
            "fis_2", "Física II — Fluidos, Oscilações, Ondas e Termodinâmica", "fisica_basica", 4, 6,
            "Hidrostática e hidrodinâmica (Bernoulli), movimento harmônico simples, amortecido e forçado, ondas mecânicas e acústica, temperatura, teoria cinética dos gases, 1ª e 2ª Leis da Termodinâmica e entropia.",
            ["Estática dos fluidos, Pascal, Arquimedes e tensão superficial", "Dinâmica dos fluidos ideais e equação de Bernoulli", "Oscilador harmônico simples, pêndulo físico e energia", "Oscilações amortecidas, forçadas e ressonância", "Equação de onda, superposição, interferência e ondas estacionárias", "Acústica, intensidade sonora e efeito Doppler", "Leis da termodinâmica, calorimetria e máquinas térmicas", "Ciclo de Carnot, entropia e teoria cinética dos gases"],
            [B_MOYSES_2, B_HALLIDAY_2], [B_TIPLER],
            {"theoryPct": 30, "exercisesPct": 60, "labProjectPct": 10},
            make_phases(
                ("Mecânica dos Fluidos", "Aplicar princípio de Arquimedes e Bernoulli em escoamentos simples.", "15 exercícios de hidrostática e tubos de Venturi"),
                ("Oscilações e Ressonância", "Conectar a solução da EDO do oscilador ao comportamento físico.", "Analisar fator de qualidade Q e amplitude vs frequência"),
                ("Ondas Mecânicas e Acústica", "Trabalhar com função de onda y(x,t), harmônicos e batimentos.", "Lista de cordas vibrantes, tubos e Doppler"),
                ("Termodinâmica Básica", "Traçar ciclos no diagrama P-V e calcular variações de entropia ΔS.", "Resolver ciclos térmicos completos passo a passo"),
            ),
            ["Use o que aprendeu em EDOs para deduzir as fórmulas de oscilação em vez de decorá-las.", "Em Termodinâmica, sempre identifique o processo (isotérmico, adiabático, isocórico, isobárico) antes de calcular ΔU, Q e W."],
            90,
        ),
        tpl(
            "fis_3", "Física III — Eletromagnetismo Básico", "fisica_basica", 5, 6,
            "Carga elétrica, Lei de Coulomb, campo elétrico, Lei de Gauss, potencial elétrico, capacitância e dielétricos, corrente e circuitos DC, campo magnético, Leis de Biot-Savart e Ampère, indução de Faraday e introdução às equações de Maxwell.",
            ["Carga elétrica, Lei de Coulomb e campo elétrico contínuo", "Fluxo elétrico e Lei de Gauss em simetrias clássicas", "Potencial elétrico, energia eletrostática e condutores", "Capacitores, associação e meios dielétricos", "Corrente elétrica, resistência, Leis de Kirchhoff e circuitos RC", "Força magnética (Lorentz), ciclotron e torque em espiras", "Fontes de campo B: Biot-Savart e Lei de Ampère", "Lei de Faraday-Lenz, indutância, circuitos RL/RLC e corrente de deslocamento"],
            [B_MOYSES_3, B_HALLIDAY_3], [B_TIPLER],
            {"theoryPct": 35, "exercisesPct": 55, "labProjectPct": 10},
            make_phases(
                ("Eletrostática e Lei de Gauss", "Dominar distribuição contínua de cargas e escolha de superfícies gaussianas.", "Resolver cargas em fios, planos, cilindros e esferas"),
                ("Potencial, Capacitores e Circuitos DC", "Calcular V a partir de E (e vice-versa) e transientes RC.", "Lista completa de circuitos e dielétricos"),
                ("Magnetostática", "Aplicar regra da mão direita, Biot-Savart e curvas amperianas.", "Calcular B de solenoides, toroides e fios"),
                ("Indução de Faraday e Maxwell", "Dominar f.e.m. induzida, Lei de Lenz, circuitos AC e corrente de deslocamento.", "Simulado integrando todas as 4 equações de Maxwell"),
            ),
            ["Simetria é tudo em Gauss e Ampère: desenhe as linhas de campo antes de integrar.", "Preste muita atenção na orientação do vetor dA e da regra da mão direita em Faraday-Lenz."],
            120,
        ),
        tpl(
            "fis_4", "Física IV — Óptica e Física Moderna Introdutória", "fisica_basica", 4, 6,
            "Equação de onda eletromagnética, reflexão e refração, óptica geométrica, interferência e difração, relatividade restrita de Einstein, radiação de corpo negro, efeito fotoelétrico, modelo de Bohr e dualidade onda-partícula.",
            ["Ondas eletromagnéticas, vetor de Poynting e polarização", "Óptica geométrica: espelhos, lentes delgadas e instrumentos", "Interferência de fenda dupla (Young) e filmes finos", "Difração de Fraunhofer (fenda simples, redes) e resolução", "Postulados de Einstein, transformação de Lorentz e dilatação temporal", "Dinâmica relativística: energia e momento relativístico", "Quantização da luz: corpo negro, efeito fotoelétrico e Compton", "Dualidade de de Broglie, princípio da incerteza e átomo de Bohr"],
            [B_MOYSES_4, B_HALLIDAY_4], [B_HECHT],
            {"theoryPct": 35, "exercisesPct": 55, "labProjectPct": 10},
            make_phases(
                ("Óptica Geométrica e Ondas EM", "Dominar convenção de sinais de lentes/espelhos e polarização (Malus).", "Traçar diagramas de raios e resolver polarizadores"),
                ("Interferência e Difração", "Calcular diferenças de caminho óptico e máximos/mínimos em redes.", "15 problemas de interferômetro de Michelson e difração"),
                ("Relatividade Restrita", "Aplicar fator γ de Lorentz e invariante E² = (pc)² + (m₀c²)².", "Resolver paradoxos clássicos com diagramas espaço-tempo"),
                ("Origens da Física Quântica", "Integrar Planck, Einstein, Compton, Bohr e de Broglie.", "Simulado de revisão de Óptica + Moderna"),
            ),
            ["Em interferência de filmes finos, nunca esqueça de checar inversão de fase (π) na reflexão.", "Na relatividade, sempre use o invariante energia-momento para colisões de partículas."],
            90,
        ),
        tpl(
            "fis_exp_1", "Física Experimental I — Medidas e Mecânica", "fisica_basica", 2, 3,
            "Metodologia experimental, uso de paquímetro e micrômetro, teoria de erros e incertezas estatísticas, propagação de erros, linearização de gráficos, regressão linear e experimentos de cinemática, dinâmica e conservação.",
            ["Algarismos significativos e instrumentos de medição", "Incerteza tipo A (estatística) e tipo B (instrumental)", "Propagação de incertezas por derivadas parciais", "Construção de gráficos em escala linear, mono-log e log-log", "Ajuste de curvas por mínimos quadrados e χ²", "Experimentos: queda livre, pêndulo simples e atrito", "Experimentos: conservação de energia e colisões em trilho de ar", "Estrutura de artigo/relatório científico experimental"],
            [B_TAYLOR_ERR, B_VUOLO], [B_HALLIDAY_1],
            {"theoryPct": 20, "exercisesPct": 20, "labProjectPct": 60},
            make_phases(
                ("Teoria de Erros e Instrumentos", "Dominar leitura de nônio e cálculo de desvio padrão da média.", "Planilha/script Python pronto para propagação de erros"),
                ("Gráficos e Regressão Linear", "Automatizar gráficos com barras de erro em Python/Matplotlib.", "Template LaTeX ou Markdown para relatórios"),
                ("Práticas de Dinâmica e Energia", "Coletar dados em bancada com precisão e identificar erros sistemáticos.", "Entregar 3 relatórios completos revisados"),
                ("Análise Crítica e Relatório Final", "Comparar resultados experimentais com valores da literatura via teste Z.", "Relatório final sem falhas de unidade ou algarismos"),
            ),
            ["Monte um script reutilizável em Python para propagar erros e gerar gráficos com barras de erro — você vai usá-lo até o fim do curso.", "Nunca apresente um número experimental sem unidade e sem incerteza."],
            90,
        ),
        tpl(
            "fis_exp_2", "Física Experimental II — Fluidos, Ondas e Termodinâmica", "fisica_basica", 2, 3,
            "Práticas experimentais em hidrostática, viscosidade, oscilador harmônico amortecido, ondas estacionárias em cordas e tubos sonoros, calorimetria, dilatação térmica e razão Cp/Cv dos gases.",
            ["Determinação de densidade, empuxo e viscosidade (Stokes)", "Pêndulo físico e determinação experimental de g", "Estudo do movimento harmônico amortecido e ressonância", "Velocidade de ondas transversais e harmônicos em cordas", "Ressonância acústica em tubos de Kundt", "Capacidade térmica, calor específico e calor latente", "Dilatação térmica linear de metais", "Determinação da razão γ = Cp/Cv pelo método de Clément-Desormes"],
            [B_TAYLOR_ERR, B_MOYSES_2], [B_VUOLO],
            {"theoryPct": 20, "exercisesPct": 20, "labProjectPct": 60},
            make_phases(
                ("Fluidos e Viscosidade", "Medir tempo de queda de esferas e corrigir efeitos de parede.", "Relatório de viscosidade com análise de Reynolds"),
                ("Oscilações e Acústica", "Medir decremento logarítmico e frequência natural de ressonância.", "Gráfico de decaimento exponencial ajustado"),
                ("Termometria e Calorimetria", "Avaliar perdas térmicas para o ambiente no calorímetro.", "Correção de Newton no cálculo de calor específico"),
                ("Processos Termodinâmicos", "Executar experimento de gases com controle rigoroso de leitura manométrica.", "Síntese comparativa das fontes de erro sistemático"),
            ),
            ["Leia o roteiro antes da aula e monte a tabela de coleta de dados previamente.", "Em experimentos térmicos, isole bem o sistema e monitore a deriva de temperatura."],
            90,
        ),
        tpl(
            "fis_exp_3", "Física Experimental III — Eletricidade e Magnetismo", "fisica_basica", 3, 3,
            "Uso de multímetro, fonte DC, gerador de funções e osciloscópio; mapeamento de equipotenciais, Lei de Ohm, curvas I-V não-lineares, carga/descarga RC, ressonância RLC, campo magnético e indução eletromagnética.",
            ["Segurança em laboratório elétrico e uso de multímetros", "Operação de osciloscópio digital e gerador de funções", "Mapeamento de linhas equipotenciais e campo elétrico", "Curvas características de resistor, lâmpada e diodo", "Ponte de Wheatstone e medições de precisão", "Constante de tempo τ em circuitos RC e RL", "Circuito RLC série em corrente alternada e ressonância", "Lei de Faraday e transformadores"],
            [B_TAYLOR_ERR, B_MOYSES_3], [B_SADIKU],
            {"theoryPct": 20, "exercisesPct": 20, "labProjectPct": 60},
            make_phases(
                ("Instrumentação Básica de Bancada", "Aprender trigger, acoplamento AC/DC e pontas de prova do osciloscópio.", "Medir amplitude, período e defasagem no osciloscópio"),
                ("Circuitos DC e Pontes", "Medir resistências desconhecidas via Ponte de Wheatstone.", "Analisar resistência interna dos medidores"),
                ("Transientes RC e RL", "Capturar curvas exponenciais e linearizar ln(V) vs t.", "Determinar τ com erro < 3%"),
                ("Ressonância RLC e Indução", "Levantar curva de resposta em frequência e fator Q do circuito.", "Relatório completo com diagrama fasorial"),
            ),
            ["Sempre verifique a escala e o limite de corrente antes de ligar a fonte.", "No osciloscópio, atenção ao terra comum das pontas de prova para não fechar curto."],
            90,
        ),
        tpl(
            "fis_exp_4", "Física Experimental IV — Óptica e Física Moderna", "fisica_basica", 3, 4,
            "Bancada óptica com lasers, prismas e redes de difração; polarimetria; interferômetro de Michelson; efeito fotoelétrico (constante de Planck); espectroscopia atômica; experimento de Franck-Hertz e razão e/m do elétron.",
            ["Alinhamento de bancada óptica e segurança com lasers", "Espectrômetro de prisma e medição de índices de refração", "Difração de fenda simples, dupla e rede de difração", "Interferometria de Michelson-Morley", "Polarização por reflexão (ângulo de Brewster) e Lei de Malus", "Determinação de h/e pelo Efeito Fotoelétrico", "Razão carga-massa (e/m) do elétron em campo magnético", "Quantização de energia no experimento de Franck-Hertz"],
            [B_TAYLOR_ERR, B_MOYSES_4], [B_HECHT],
            {"theoryPct": 25, "exercisesPct": 20, "labProjectPct": 55},
            make_phases(
                ("Óptica Geométrica e Alinhamento", "Aprender alinhamento fino de espelhos e lentes em trilho óptico.", "Medir distância focal e índice de refração"),
                ("Difração e Interferometria", "Contar franjas no interferômetro de Michelson para medir λ.", "Determinar λ do laser He-Ne com precisão"),
                ("Física Atômica Experimental", "Medir potencial de frenagem no efeito fotoelétrico para obter h.", "Regressão linear de V_corte vs frequência"),
                ("Franck-Hertz e Relação e/m", "Identificar picos de excitação do mercúrio/neônio.", "Comparar constantes fundamentais obtidas com CODATA"),
            ),
            ["Nunca olhe diretamente para o feixe laser nem para reflexos especulares.", "No interferômetro de Michelson, evite vibrações na bancada durante a contagem de franjas."],
            90,
        ),

        # --- FÍSICA MODERNA & AVANÇADA ---
        tpl(
            "mec_classica", "Mecânica Clássica Avançada", "fisica_avancada", 5, 6,
            "Formalismo Lagrangiano e princípio de Hamilton, coordenadas generalizadas, forças centrais e espalhamento de Rutherford, referenciais não-inerciais, dinâmica de corpo rígido (tensor de inércia, Euler), pequenas oscilações e formalismo Hamiltoniano.",
            ["Revisão Newtoniana, vínculos e princípio dos trabalhos virtuais", "Equações de Euler-Lagrange e cálculo variacional", "Teorema de Noether, simetrias e leis de conservação", "Problema de dois corpos, forças centrais e espalhamento", "Referenciais acelerados, força de Coriolis e centrífuga", "Tensor de inércia, eixos principais e equações de Euler", "Pequenas oscilações acopladas e modos normais", "Equações canônicas de Hamilton e colchetes de Poisson"],
            [B_THORNTON, B_GOLDSTEIN], [book("Mecânica Analítica", "Nivaldo A. Lemos", "2ª ed.", "Livraria da Física", "Texto Brasileiro", "Excelente clareza nas deduções do formalismo Lagrangiano e Hamiltoniano.")],
            {"theoryPct": 40, "exercisesPct": 50, "labProjectPct": 10},
            make_phases(
                ("Cálculo Variacional e Lagrangiana", "Escrever L = T - V em qualquer sistema de coordenadas generalizadas.", "Resolver pêndulos duplos e contas em arames"),
                ("Forças Centrais e Referenciais", "Deduzir potencial efetivo, órbitas e deflexão por Coriolis.", "Lista de espalhamento e pêndulo de Foucault"),
                ("Dinâmica do Corpo Rígido", "Diagonalizar o tensor de inércia e analisar estabilidade de rotações.", "Calcular momentos principais e ângulos de Euler"),
                ("Modos Normais e Hamiltoniana", "Determinar frequências próprias de sistemas acoplados e H(q,p).", "Simulado integrando Lagrangiana e Hamiltoniana"),
            ),
            ["A escolha inteligente das coordenadas generalizadas reduz o problema à metade.", "Modos normais são idênticos ao problema de autovalores da Álgebra Linear — revise diagonalização!"],
            120,
        ),
        tpl(
            "eletromag", "Eletromagnetismo Avançado", "fisica_avancada", 5, 6,
            "Eletrostática com condições de contorno (Laplace, Poisson, imagens, multipolos), campos elétricos e magnéticos na matéria, eletrodinâmica completa, leis de conservação (Poynting), ondas EM em meios condutores/dielétricos, guias de onda e radiação.",
            ["Equação de Poisson/Laplace, unicidade e método das imagens", "Separação de variáveis em eletrostática e expansão multipolar", "Polarização, vetor D e condições de contorno em dielétricos", "Potencial vetor magnético A e magnetização na matéria (H)", "Equações de Maxwell, calibres de Coulomb e Lorenz", "Conservação de energia (Poynting) e momento EM", "Propagação de ondas EM em dielétricos, condutores e reflexão de Fresnel", "Guias de onda, cavidades ressonantes e radiação de dipolo"],
            [B_GRIFFITHS_EM, B_REITZ], [book("Classical Electrodynamics", "John David Jackson", "3ª ed.", "Wiley", "Referência Pós-Graduação", "Consulte quando quiser rigor extremo em funções de Green e radiação.")],
            {"theoryPct": 40, "exercisesPct": 50, "labProjectPct": 10},
            make_phases(
                ("Equação de Laplace e Imagens", "Resolver potenciais por imagens e separação de variáveis esféricas/cilíndricas.", "15 problemas de contorno com condutores"),
                ("Campos na Matéria (D e H)", "Calcular cargas ligadas, correntes ligadas e condições na interface.", "Problemas de esferas dielétricas e magnetizadas"),
                ("Eletrodinâmica e Ondas EM", "Dominar tensor de Maxwell, Poynting e coeficientes de Fresnel.", "Deduzir ângulo de Brewster e profundidade pelicular"),
                ("Guias de Onda e Radiação", "Analisar modos TE/TM em guias retangulares e potência irradiada (Larmor).", "Lista final de radiação de dipolo elétrico"),
            ),
            ["Faça todos os exemplos resolvidos do Griffiths — a didática deles ensina os truques essenciais.", "Sempre verifique condições de contorno nas interfaces entre meios distintos."],
            120,
        ),
        tpl(
            "fis_mod", "Física Moderna", "fisica_avancada", 4, 5,
            "Transição da física clássica à quântica: relatividade restrita, quantização da radiação, estrutura atômica, equação de Schrödinger em 1D, poços e barreiras de potencial, oscilador harmônico, átomo de hidrogênio, spin e introdução a sólidos e núcleos.",
            ["Relatividade restrita: intervalos, paradoxos e colisões", "Fótons, efeito fotoelétrico, Compton e produção de pares", "Pacotes de ondas, relação de incerteza e equação de Schrödinger", "Partícula na caixa, poço finito e efeito túnel", "Oscilador harmônico quântico e níveis vibracionais", "Átomo de hidrogênio: números quânticos e orbitais", "Spin do elétron, acoplamento spin-órbita e princípio de Pauli", "Introdução à física molecular, de sólidos (bandas) e nuclear"],
            [B_EISBERG, B_MOYSES_4], [book("Modern Physics", "Kenneth S. Krane", "4ª ed.", "Wiley", "Didático", "Excelentes gráficos de funções de onda e seções de física nuclear.")],
            {"theoryPct": 40, "exercisesPct": 50, "labProjectPct": 10},
            make_phases(
                ("Relatividade e Fótons", "Consolidar cinemática relativística e interação radiação-matéria.", "Resolver colisões relativísticas e Compton"),
                ("Schrödinger em 1D", "Aplicar continuidade de ψ e dψ/dx em degraus e barreiras (tunelamento).", "Calcular coeficientes de transmissão T e reflexão R"),
                ("Átomos Multieletrônicos e Spin", "Entender números quânticos (n, l, m_l, m_s) e tabela periódica quântica.", "Resolver energia e degenerescência do H"),
                ("Moléculas, Sólidos e Núcleos", "Conectar níveis discretos com formação de bandas em cristais.", "Revisão geral conectando experimentos com teoria"),
            ),
            ["Desenhe qualitativamente a função de onda ψ(x) antes de resolver a EDO: verifique nós e decaimento exponencial.", "Efeito túnel é a base do microscópio STM e de diodos túnel — entenda o significado físico da largura da barreira."],
            90,
        ),
        tpl(
            "mec_quantica", "Mecânica Quântica", "fisica_avancada", 5, 6,
            "Formalismo matemático de Dirac e espaços de Hilbert, postulados da Mecânica Quântica, oscilador harmônico via operadores escada, momento angular e spin, átomo de hidrogênio, teoria de perturbação independente e dependente do tempo e método variacional.",
            ["Espaços de Hilbert, notação bra-ket e operadores Hermitianos", "Postulados da Mecânica Quântica e princípio da incerteza generalizado", "Oscilador harmônico algébrico (operadores de criação/aniquilação)", "Momento angular orbital e algébrico; matrizes de Pauli", "Adição de momentos angulares e coeficientes de Clebsch-Gordan", "Partículas idênticas, bósons, férmions e determinantes de Slater", "Teoria de perturbação estacionária (não-degenerada e degenerada)", "Método variacional, aproximação WKB e Regra de Ouro de Fermi"],
            [B_GRIFFITHS_QM, B_SAKURAI], [book("Quantum Mechanics (Vols. 1 & 2)", "Claude Cohen-Tannoudji, Bernard Diu & Franck Laloë", "1ª ed.", "Wiley", "Enciclopédia Quântica", "Ótimo para consultar demonstrações completas e complementos de física atômica.")],
            {"theoryPct": 45, "exercisesPct": 50, "labProjectPct": 5},
            make_phases(
                ("Formalismo de Dirac e Operadores", "Dominar comutadores, autoestados, projetores e evolução temporal.", "Demonstrar relações de comutação e Heisenberg"),
                ("Oscilador e Momento Angular", "Trabalhar com operadores a, a†, J², Jz e matrizes de spin 1/2.", "Resolver sistemas de dois estados (precessão de Larmor)"),
                ("Sistemas Compostos e Simetrias", "Combinar dois spins 1/2 (singleto/tripleto) e aplicar simetrização.", "Calcular estados de Hélio básico e troca"),
                ("Métodos de Aproximação", "Aplicar perturbação (Stark/Zeeman), método variacional e transições.", "Simulado de nível avançado com cálculos de 1ª e 2ª ordem"),
            ),
            ["Trate a notação bra-ket como a Álgebra Linear que você já domina — |ψ⟩ é só um vetor.", "Treine comutadores exaustivamente: [A, BC] = [A, B]C + B[A, C] economiza horas."],
            120,
        ),
        tpl(
            "termodinamica", "Termodinâmica Avançada", "fisica_avancada", 4, 5,
            "Postulados da termodinâmica clássica, energia interna e entropia, relações de Euler e Gibbs-Duhem, potenciais termodinâmicos (Helmholtz, Gibbs, Entalpia), relações de Maxwell, estabilidade termodinâmica, transições de fase e equação de Clausius-Clapeyron.",
            ["Variáveis extensivas/intensivas e formulação postulacional de Callen", "Primeira e Segunda Leis; reversibilidade e princípio de máxima entropia", "Equação fundamental, relações de Euler e Gibbs-Duhem", "Transformadas de Legendre: F, H, G e grande potencial", "Relações de Maxwell e manipulação de derivadas termodinâmicas", "Critérios de estabilidade térmica, mecânica e química", "Transições de fase de 1ª e 2ª ordem; equação de Clausius-Clapeyron", "Termodinâmica de misturas, soluções e eletroquímica básica"],
            [B_CALLEN, B_MOYSES_2], [book("Termodinâmica", "Enrico Fermi", "1ª ed.", "Dover / Blucher", "Conciso & Brilhante", "Leitura curta para entender a essência lógica da termodinâmica clássica.")],
            {"theoryPct": 40, "exercisesPct": 50, "labProjectPct": 10},
            make_phases(
                ("Postulados e Equação Fundamental", "Entender S(U,V,N) e derivar equações de estado.", "Derivar temperatura, pressão e potencial químico de gases reais"),
                ("Potenciais e Transformadas de Legendre", "Construir o quadrado termodinâmico e deduzir todas as relações de Maxwell.", "Resolver 15 identidades de derivadas parciais"),
                ("Estabilidade e Gases Reais", "Analisar isoterma de van der Waals e construção de Maxwell.", "Calcular coeficientes críticos de van der Waals"),
                ("Transições de Fase e Diagramas", "Aplicar Clausius-Clapeyron e regra das fases de Gibbs.", "Estudo de caso de diagramas de fase de materiais"),
            ),
            ["Aprenda a construir e usar o quadrado termodinâmico de Born — elimina erros de sinal nas relações de Maxwell.", "Sempre especifique quais variáveis estão mantidas constantes em derivadas parciais."],
            90,
        ),
        tpl(
            "fis_est", "Física Estatística", "fisica_avancada", 5, 5,
            "Fundamentos probabilísticos da mecânica estatística, espaço de fase e teorema de Liouville, ensembles microcanônico, canônico e grande canônico, gás ideal clássico, paramagnetismo, gases quânticos de Fermi-Dirac e Bose-Einstein e transições de fase (modelo de Ising).",
            ["Revisão de probabilidade e multiplicidade de microestados", "Ensemble microcanônico, paradoxo de Gibbs e equipartição", "Ensemble canônico, função partição Z e energia livre de Helmholtz", "Aplicações: osciladores de Einstein/Debye e paramagnetismo", "Ensemble grande canônico e potencial químico", "Estatística de Fermi-Dirac: gás de elétrons degenerado e energia de Fermi", "Estatística de Bose-Einstein: fótons (Planck) e condensação de Bose-Einstein", "Interações, aproximação de campo médio e modelo de Ising"],
            [B_SALINAS, B_REIF], [book("Statistical Mechanics", "R. K. Pathria & Paul D. Beale", "3ª ed.", "Academic Press", "Pós-Graduação", "Referência completa para gases quânticos e fenômenos críticos.")],
            {"theoryPct": 45, "exercisesPct": 45, "labProjectPct": 10},
            make_phases(
                ("Microestados e Ensemble Microcanônico", "Contar microestados Ω(E,V,N) usando aproximação de Stirling.", "Deduzir gás ideal e sólidos de Einstein"),
                ("Ensemble Canônico", "Dominar o cálculo da função partição Z e obter ⟨E⟩, Cv e F = -kT ln Z.", "Resolver sistemas magnéticos de 2 níveis e rotores"),
                ("Grande Canônico e Estatísticas Quânticas", "Diferenciar indistinguibilidade clássica de bósons e férmions.", "Calcular temperatura de Fermi e densidade de estados"),
                ("Condensação de Bose e Ising", "Entender condensação BEC, corpo negro e campo médio em ferromagnetos.", "Simular ou resolver equação autoconsistente de Ising"),
            ),
            ["Quase tudo no ensemble canônico sai de calcular bem a função partição Z — concentre-se nela.", "Conecte a energia de Fermi diretamente com a disciplina de Estado Sólido e Semicondutores."],
            120,
        ),
        tpl(
            "estado_solido", "Física do Estado Sólido", "fisica_avancada", 5, 6,
            "Estrutura cristalina e rede recíproca, difração de raios X e condição de Bragg/Laue, ligações cristalinas, dinâmica de rede (fônons, calor específico de Debye), modelo de elétrons livres, teorema de Bloch, teoria de bandas, semicondutores, magnetismo e supercondutividade.",
            ["Redes de Bravais, índices de Miller e empacotamento atômico", "Rede recíproca, zonas de Brillouin e difração de raios X", "Vibrações da rede, dispersão de fônons acústicos/ópticos e Debye", "Gás de elétrons livres (Sommerfeld), condutividade e efeito Hall", "Teorema de Bloch, modelo de Kronig-Penney e origem dos gaps", "Metais, isolantes e semicondutores intrínsecos/extrínsecos", "Propriedades dielétricas, diamagnetismo, paramagnetismo e ferromagnetismo", "Introdução à supercondutividade: efeito Meissner e teoria BCS"],
            [B_KITTEL, B_ASHCROFT], [book("Física do Estado Sólido", "Sérgio Machado Rezende", "2ª ed.", "Livraria da Física", "Referência Brasileira", "Excelente para semicondutores, óptica de sólidos e magnetismo.")],
            {"theoryPct": 40, "exercisesPct": 45, "labProjectPct": 15},
            make_phases(
                ("Cristalografia e Rede Recíproca", "Construir vetores primitivos reais e recíprocos e indexar picos de DRX.", "Resolver estruturas FCC, BCC e diamante"),
                ("Fônons e Propriedades Térmicas", "Analisar relação de dispersão ω(k) em cadeias monoatômica e diatômica.", "Comparar modelos de Dulong-Petit, Einstein e Debye"),
                ("Elétrons em Cristais e Bandas", "Entender massa efetiva m*, buracos e zonas de Brillouin reduzidas.", "Calcular concentração de portadores em semicondutores"),
                ("Magnetismo e Supercondutividade", "Classificar materiais magnéticos e entender pares de Cooper.", "Projeto/seminário conectando estado sólido a dispositivos"),
            ),
            ["A rede recíproca é apenas a transformada de Fourier espacial do cristal — pense assim e tudo fica claro.", "Revise Mecânica Quântica (poços periódicos) e Física Estatística (Fermi-Dirac) antes da semana 7."],
            120,
        ),
        tpl(
            "fis_nuclear", "Física Nuclear e das Radiações", "fisica_avancada", 4, 4,
            "Propriedades nucleares, energia de ligação e fórmula semiempírica de massa, modelos nucleares (gota líquida e camadas), decaimentos alfa, beta e gama, interação da radiação com a matéria, detectores de radiação, fissão, fusão e dosimetria.",
            ["Massa, raio nuclear, spin e energia de ligação", "Modelos nucleares: gota líquida e modelo de camadas", "Cinética de decaimento radioativo e equilíbrio secular", "Decaimento alfa (tunelamento), beta (neutrinos) e gama", "Interação de fótons e partículas carregadas com a matéria", "Detectores: Geiger-Müller, cintiladores e semicondutores (HPGe)", "Reações nucleares, seções de choque, fissão e fusão", "Proteção radiológica, dosimetria e aplicações médicas/industriais"],
            [B_EISBERG, book("Introductory Nuclear Physics", "Kenneth S. Krane", "1ª ed.", "Wiley", "Referência Principal", "Texto clássico com capítulos excelentes sobre decaimento e detectores.")], [B_MOYSES_4],
            {"theoryPct": 40, "exercisesPct": 45, "labProjectPct": 15},
            make_phases(
                ("Estrutura e Estabilidade Nuclear", "Interpretar o vale de estabilidade (N vs Z) e calcular Q-valores.", "10 problemas de balanço energético nuclear"),
                ("Decaimentos Radioativos", "Resolver cadeias de decaimento e atividade em Bq/Ci.", "Calcular blindagem e meia-vida efetiva"),
                ("Interação Radiação-Matéria e Detectores", "Distinguir fotoelétrico, Compton e produção de pares em espectros γ.", "Analisar espectro simulado de detector cintilador"),
                ("Reatores, Fusão e Proteção", "Calcular criticidade básica e doses equivalentes (Sv).", "Seminário sobre aplicação tecnológica (PET-CT, datagem, energia)"),
            ),
            ["Memorize as escalas típicas: energia nuclear é da ordem de MeV, raios em femtômetros (fm).", "Excelente matéria para integrar conhecimentos de eletrônica (pulsos de detectores) e quântica."],
            90,
        ),

        # --- COMPUTAÇÃO & SIMULAÇÃO ---
        tpl(
            "prog_1", "Algoritmos e Programação Científica", "computacao", 3, 5,
            "Lógica de programação estruturada em Python/C, tipos de dados, controle de fluxo, funções, manipulação de vetores/matrizes, arquivos de dados, visualização científica (NumPy/Matplotlib) e boas práticas de versionamento (Git).",
            ["Algoritmos, fluxogramas e ambiente de desenvolvimento", "Variáveis, tipos numéricos, strings e expressões lógicas", "Estruturas condicionais e laços de repetição", "Modularização com funções, escopo e recursão", "Listas, dicionários, arrays e álgebra linear com NumPy", "Leitura e escrita de arquivos CSV/JSON de experimentos", "Plotagem de gráficos científicos com Matplotlib", "Depuração, testes simples e controle de versão com Git"],
            [B_LUTZ, B_NEWMAN], [book("Python Para Análise de Dados", "Wes McKinney", "3ª ed.", "Novatec", "Dados & NumPy", "Ótima referência prática para arrays e tabelas experimentais.")],
            {"theoryPct": 20, "exercisesPct": 30, "labProjectPct": 50},
            make_phases(
                ("Lógica, Variáveis e Controle de Fluxo", "Escrever scripts limpos resolvendo problemas matemáticos simples.", "20 pequenos exercícios de lógica em Python"),
                ("Funções, Listas e Arquivos", "Processar tabelas reais de dados sem usar Excel manual.", "Script que lê CSV e calcula médias/desvios"),
                ("NumPy e Visualização Científica", "Substituir laços lentos por operações vetorizadas.", "Gerar 3 gráficos de publicação com barras de erro"),
                ("Mini-Projeto Científico", "Integrar leitura de dados, simulação e gráfico final versionado no Git.", "Repositório organizado com README e testes"),
            ),
            ["Não apenas leia código: digite, quebre e depure todos os dias.", "Domine NumPy e Matplotlib agora — eles serão seus melhores amigos em todos os laboratórios."],
            90,
        ),
        tpl(
            "ed_alg", "Estruturas de Dados e Algoritmos", "computacao", 4, 5,
            "Complexidade computacional (notação Big-O), listas encadeadas, pilhas, filas, árvores binárias e balanceadas, tabelas hash, grafos (busca em largura/profundidade, caminhos mínimos) e algoritmos de ordenação.",
            ["Análise assintótica de algoritmos (O, Ω, Θ) e recorrências", "Alocação dinâmica, ponteiros e listas ligadas", "Pilhas, filas e filas de prioridade (heaps)", "Algoritmos de ordenação: MergeSort, QuickSort e HeapSort", "Árvores binárias de busca e noções de balanceamento (AVL)", "Tabelas de dispersão (Hashing) e tratamento de colisões", "Representação de grafos, BFS, DFS e ordenação topológica", "Caminhos mínimos (Dijkstra) e árvores geradoras mínimas"],
            [B_CORMEN, book("Estruturas de Dados e Algoritmos em C++", "Adam Drozdek", "4ª ed.", "Cengage", "Implementação Prática", "Explica ponteiros, árvores e grafos de forma direta.")], [B_LUTZ],
            {"theoryPct": 30, "exercisesPct": 30, "labProjectPct": 40},
            make_phases(
                ("Complexidade e Estruturas Lineares", "Implementar listas, pilhas e filas do zero e calcular Big-O.", "Implementar avaliador de expressões com pilha"),
                ("Ordenação e Busca", "Comparar experimentalmente O(n²) vs O(n log n) em tempos reais.", "Benchmark gráfico de QuickSort vs BubbleSort"),
                ("Árvores e Tabelas Hash", "Dominar percursos pré-ordem, em-ordem, pós-ordem e colisões.", "Implementar índice rápido com tabela hash"),
                ("Grafos e Caminhos Mínimos", "Aplicar BFS, DFS e Dijkstra em redes e dependências.", "Projeto resolvendo fluxo ou roteamento em grafos"),
            ),
            ["Desenhe os ponteiros no papel antes de codificar inserções e remoções.", "Grafos aparecem em redes elétricas, moléculas e pré-requisitos — entenda BFS/DFS profundamente."],
            90,
        ),
        tpl(
            "fis_comp", "Física Computacional e Simulação", "computacao", 4, 5,
            "Simulação numérica de sistemas físicos: dinâmica molecular e problema de N-corpos (Verlet), método de elementos/diferenças finitas para EDPs (Laplace, Schrödinger, onda), métodos estocásticos de Monte Carlo, algoritmo de Metropolis-Hastings e FFT.",
            ["Integração simplética (Velocity-Verlet) e conservação de energia", "Caos determinístico: pêndulo duplo e atrator de Lorenz", "Diferenças finitas para equação do calor e de Laplace 2D", "Equação de Schrödinger dependente e independente do tempo em grade", "Números pseudoaleatórios e integração por Monte Carlo", "Cadeias de Markov e algoritmo de Metropolis (Modelo de Ising)", "Dinâmica Molecular básica com potencial de Lennard-Jones", "Transformada Rápida de Fourier (FFT) para espectros e filtros"],
            [B_NEWMAN, book("Computational Physics", "Nicholas J. Giordano & Hisao Nakanishi", "2ª ed.", "Pearson", "Projetos de Física", "Rico em projetos práticos de caos, percolação e dinâmica molecular.")], [B_RUGGIERO],
            {"theoryPct": 20, "exercisesPct": 20, "labProjectPct": 60},
            make_phases(
                ("EDOs Simpléticas e Caos", "Implementar Verlet e verificar conservação de energia em órbitas.", "Animação de sistema gravitacional ou pêndulo caótico"),
                ("EDPs em Malhas 2D", "Resolver potencial eletrostático em capacitor 2D por relaxação.", "Mapa de calor e linhas equipotenciais no Python"),
                ("Monte Carlo e Ising", "Simular transição de fase ferromagnética e medir magnetização.", "Curva de magnetização vs temperatura (Tc)"),
                ("Projeto Livre de Simulação", "Simular um fenômeno da sua ênfase (óptica, materiais ou controle).", "Relatório técnico + código reproduzível"),
            ),
            ["Verifique sempre grandezas conservadas (energia, momento, norma de ψ) para validar sua simulação.", "Vetorize loops internos com NumPy ou Numba para simular redes maiores."],
            120,
        ),
        tpl(
            "cad_tec", "Desenho Técnico e CAD", "computacao", 2, 3,
            "Normas técnicas ABNT, projeções ortogonais (1º e 3º diedros), perspectiva isométrica, cortes e seções, cotagem e tolerâncias dimensionais/geométricas, modelagem paramétrica 3D (CAD) e leitura de plantas mecânicas/instrumentais.",
            ["Instrumentação de desenho e normas ABNT (formatos, linhas, escalas)", "Projeções ortográficas no 1º diedro (vistas principais)", "Cortes totais, parciais e seções", "Perspectivas isométrica e cavaleira", "Cotagem funcional, tolerâncias e ajustes mecânicos", "Modelagem sólida paramétrica em software CAD (FreeCAD/SolidWorks)", "Montagem de conjuntos mecânicos e vista explodida", "Geração de folhas de fabricação (2D a partir de 3D)"],
            [B_FRENCH, book("Desenho Técnico Moderno", "Arlindo Silva et al.", "4ª ed.", "LTC", "Normas & CAD", "Excelente ponte entre geometria descritiva e modelagem 3D.")], [book("Proteção e Segurança: Normas ABNT de Desenho", "ABNT", "NBR 10067/10126", "ABNT", "Norma Oficial", "Consulte para cotagem e convenções brasileiras.")],
            {"theoryPct": 20, "exercisesPct": 30, "labProjectPct": 50},
            make_phases(
                ("Projeções Ortogonais à Mão", "Treinar leitura espacial convertendo vistas 2D ↔ peça 3D.", "Pranchas de vistas ortográficas corretas"),
                ("Cortes, Cotagem e Tolerâncias", "Aplicar regras de hachuras e cotagem sem redundância.", "Detalhamento de peça cilíndrica com furo"),
                ("Modelagem CAD 3D", "Dominar esboços restringidos, extrusão, revolução e furos.", "Modelar 4 peças mecânicas paramétricas"),
                ("Conjunto Montado de Instrumentação", "Projetar um suporte óptico ou gabinete de sensor em CAD.", "Conjunto montado + prancha 2D com lista de materiais"),
            ),
            ["Treine imaginar a peça girando no espaço na sua cabeça antes de clicar no CAD.", "Na Engenharia Física, você vai usar CAD para projetar câmaras de vácuo, suportes ópticos e carcaças de protótipos."],
            90,
        ),

        # --- ELETRÔNICA, CIRCUITOS & CONTROLE ---
        tpl(
            "circuitos", "Circuitos Elétricos", "eletronica_controle", 4, 5,
            "Elementos de circuitos, Leis de Kirchhoff, análise nodal e de malhas, teoremas de Thévenin, Norton e máxima transferência de potência, resposta transitória de 1ª e 2ª ordens (RC, RL, RLC), análise fasorial AC, potência elétrica, circuitos trifásicos e transformada de Laplace.",
            ["Tensão, corrente, potência e Leis de Kirchhoff", "Análise nodal, de malhas e superposição", "Teoremas de Thévenin, Norton e transformação de fontes", "Circuitos com amplificadores operacionais ideais", "Capacitores, indutores e resposta completa RC/RL", "Circuitos de 2ª ordem (RLC série e paralelo)", "Análise senoidal permanente: fasores e impedância complexa", "Potência ativa/reativa/aparente, correção de FP e Laplace em circuitos"],
            [B_SADIKU, book("Circuitos Elétricos", "James W. Nilsson & Susan A. Riedel", "10ª ed.", "Pearson", "Complementar", "Ótima abordagem para resposta natural/forçada e transformada de Laplace.")], [B_MOYSES_3],
            {"theoryPct": 30, "exercisesPct": 60, "labProjectPct": 10},
            make_phases(
                ("Análise DC e Teoremas", "Automatizar análise nodal/malhas e equivalentes de Thévenin.", "20 circuitos DC resolvidos sem erro de sinal"),
                ("Amp-Ops e Transientes RC/RL", "Analisar configurações inversora, não-inversora e somador.", "Resolver transientes com condições iniciais"),
                ("RLC e Regime Senoidal (Fasores)", "Converter circuitos no tempo para domínio fasorial ω.", "Calcular impedâncias e diagramas fasoriais"),
                ("Potência AC e Laplace", "Calcular fator de potência e usar Laplace para sinais arbitrários.", "Simular 3 circuitos no LTSpice/Falstad para validar"),
            ),
            ["Use simuladores gratuitos (LTspice ou Falstad) para checar seus resultados analíticos.", "Análise nodal com terra bem escolhido resolve 90% dos circuitos."],
            90,
        ),
        tpl(
            "eletronica_1", "Eletrônica Analógica e Dispositivos", "eletronica_controle", 4, 5,
            "Física básica de semicondutores e junção p-n, diodos (retificadores, Zener, LED), transistores bipolares (TBJ) e de efeito de campo (MOSFET), polarização DC, modelos de pequenos sinais, amplificadores multiestágio e amplificadores operacionais reais.",
            ["Materiais semicondutores, dopagem e junção p-n", "Diodos semicondutores: reta de carga e circuitos retificadores", "Diodo Zener, reguladores de tensão e ceifadores", "Transistor Bipolar de Junção (TBJ): curvas e polarização", "Análise de pequenos sinais (modelo re / híbrido-π) para TBJ", "Transistores MOSFET: regiões de corte, tríodo e saturação", "Amplificadores operacionais: ganho finito, slew rate e filtros ativos", "Introdução a fontes lineares e osciladores"],
            [B_BOYLESTAD, B_SEDRA], [B_SADIKU],
            {"theoryPct": 35, "exercisesPct": 45, "labProjectPct": 20},
            make_phases(
                ("Diodos e Fontes Retificadoras", "Projetar retificador em ponte com filtro capacitivo e Zener.", "Simular fonte regulada de 5V no LTspice"),
                ("TBJ Polarização DC e Ponto Q", "Garantir operação na região ativa com estabilidade térmica.", "Calcular ponto Q por divisor de tensão"),
                ("Amplificadores em Pequenos Sinais", "Separar análise DC (acoplamento) da análise AC.", "Calcular ganho Av, Zin e Zout de emissor comum"),
                ("MOSFET e Filtros com Amp-Op", "Projetar amplificador diferencial ou filtro ativo passa-baixa.", "Montar/simular circuito condicionador de sinal de sensor"),
            ),
            ["Sempre faça a análise DC primeiro para achar as correntes e só depois monte o circuito equivalente AC.", "Sedra & Smith é mais denso, mas indispensável se você quiser trabalhar com microeletrônica."],
            90,
        ),
        tpl(
            "eletronica_dig", "Eletrônica Digital e Microprocessadores", "eletronica_controle", 3, 5,
            "Sistemas numéricos, álgebra booleana, portas lógicas, mapas de Karnaugh, circuitos combinacionais, flip-flops, registradores, contadores, máquinas de estados finitos (FSM), conversores A/D e D/A, e arquitetura de microcontroladores/microprocessadores.",
            ["Sistemas binário, octal, hexadecimal e aritmética binária", "Álgebra booleana, teoremas de De Morgan e formas canônicas", "Minimização de circuitos com Mapas de Karnaugh", "Circuitos combinacionais: multiplexadores, somadores e decodificadores", "Lógica sequencial: latches e flip-flops (SR, JK, D)", "Contadores síncronos/assíncronos e registradores de deslocamento", "Máquinas de estados finitos (Mealy e Moore)", "Arquitetura de microcontroladores, interrupções, PWM e ADC/DAC"],
            [B_TOCCI, book("Sistemas Digitais", "Frank Vahid", "2ª ed.", "Bookman", "Projeto Moderno", "Ótima abordagem para máquinas de estado e descrição de hardware.")], [B_BOYLESTAD],
            {"theoryPct": 30, "exercisesPct": 35, "labProjectPct": 35},
            make_phases(
                ("Álgebra Booleana e Karnaugh", "Simplificar expressões lógicas para reduzir portas em hardware.", "Simplificar 15 tabelas-verdade de 4 variáveis"),
                ("Lógica Combinacional", "Construir somadores completos e seletores com MUX.", "Simular circuito combinacional no Logisim/Wokwi"),
                ("Flip-Flops e Máquinas de Estado", "Projetar contadores e diagramas de transição de estados.", "Implementar semáforo ou controlador simples em FSM"),
                ("Microcontroladores e Periféricos", "Programar leitura de sensor analógico via ADC e controle PWM.", "Protótipo funcional (ESP32/Arduino/STM32)"),
            ),
            ["Domine máquinas de estado antes de programar microcontroladores — seu firmware ficará muito mais limpo.", "Sempre verifique tempos de propagação e bouncing de botões mecânicos."],
            90,
        ),
        tpl(
            "instrumentacao", "Instrumentação Científica e Sensores", "eletronica_controle", 4, 5,
            "Arquitetura de cadeias de medição, características estáticas e dinâmicas de instrumentos, sensores de temperatura, pressão, deformação, ópticos e magnéticos, pontes de medição, amplificadores de instrumentação, filtragem de ruído (lock-in), aquisição de dados (DAQ) e automação de experimentos.",
            ["Estrutura geral de sistemas de medição e calibração", "Características dinâmicas: ordem zero, 1ª e 2ª ordens", "Sensores térmicos (termopar, RTD Pt100, termistor) e ópticos (fotodiodo)", "Extensômetros (strain gauges), células de carga e piezoeletricidade", "Pontes de Wheatstone e amplificadores de instrumentação (INA)", "Fontes de ruído (térmico, shot, 1/f), blindagem e aterramento", "Amostragem, teorema de Nyquist, aliasing e aquisição DAQ", "Comunicação serial/GPIB/USB e automação de bancada em Python"],
            [B_BALBINOT, book("Measurement Systems: Application and Design", "Ernest O. Doebelin", "6ª ed.", "McGraw-Hill", "Clássico Internacional", "Referência completa de modelagem dinâmica de transdutores.")], [B_SEDRA],
            {"theoryPct": 30, "exercisesPct": 30, "labProjectPct": 40},
            make_phases(
                ("Metrologia e Dinâmica de Sensores", "Modelar constante de tempo de termopares e resposta em frequência.", "Caracterizar sensor de 1ª ordem"),
                ("Transdutores e Pontes", "Projetar ponte de Wheatstone compensada por temperatura.", "Dimensionar amplificador de instrumentação para mV"),
                ("Ruído, Filtragem e DAQ", "Aplicar filtros anti-aliasing respeitando Nyquist > 2·f_max.", "Analisar SNR antes e depois de filtragem digital"),
                ("Projeto de Bancada Automatizada", "Ler sensor em tempo real via serial e plotar no Python.", "Relatório técnico completo de sistema de aquisição"),
            ),
            ["Instrumentação é a alma da Engenharia Física: une física do sensor + eletrônica + software.", "Cuide do aterramento em estrela e cabos blindados para não medir ruído de 60 Hz."],
            90,
        ),
        tpl(
            "controle", "Controle e Automação de Sistemas", "eletronica_controle", 5, 5,
            "Modelagem dinâmica de sistemas físicos (mecânicos, elétricos, térmicos, fluidos), função de transferência, diagramas de blocos, resposta transitória, estabilidade de Routh-Hurwitz, lugar das raízes (Root Locus), resposta em frequência (Bode e Nyquist), controladores PID e espaço de estados.",
            ["Sistemas em malha aberta e malha fechada; realimentação", "Modelagem de sistemas físicos por EDOs e transformada de Laplace", "Diagramas de blocos, grafos de fluxo e redução", "Resposta temporal de 1ª e 2ª ordens (overshoot, tempo de acomodação)", "Critério de estabilidade de Routh-Hurwitz e erro em regime permanente", "Método do Lugar das Raízes (Root Locus)", "Diagramas de Bode, critério de Nyquist e margens de ganho/fase", "Projeto de controladores PID, avanço-atraso e introdução ao espaço de estados"],
            [B_OGATA, B_NISE], [B_BOYCE],
            {"theoryPct": 35, "exercisesPct": 45, "labProjectPct": 20},
            make_phases(
                ("Modelagem e Função de Transferência", "Converter sistemas massa-mola, RLC e térmicos em G(s).", "Reduzir 10 diagramas de blocos complexos"),
                ("Desempenho Temporal e Estabilidade", "Relacionar posição dos polos no plano-s com overshoot e estabilidade.", "Aplicar Routh-Hurwitz e calcular erros estacionários"),
                ("Lugar das Raízes e Frequência (Bode)", "Esboçar Root Locus e Bode assintótico à mão e conferir no Python/Control.", "Determinar margens de fase e ganho"),
                ("Sintonia de PID e Projeto Final", "Projetar controlador PID/compensador atendendo especificações de tempo.", "Simular controle de temperatura ou pêndulo invertido"),
            ),
            ["Polos no semiplano esquerdo = estável; parte imaginária = oscilação. Nunca esqueça essa geometria do plano-s.", "Use Python (`python-control`) ou Scilab para testar suas sintonias de PID rapidamente."],
            120,
        ),
        tpl(
            "eletrotecnica", "Eletrotécnica e Máquinas Elétricas", "eletronica_controle", 3, 4,
            "Circuitos trifásicos equilibrados e desequilibrados, circuitos magnéticos e transformadores monofásicos/trifásicos, princípios de conversão eletromecânica de energia, motores de indução, máquinas síncronas e de corrente contínua, e instalações elétricas industriais.",
            ["Sistemas trifásicos estrela (Y) e triângulo (Δ)", "Potência trifásica e correção de fator de potência", "Circuitos magnéticos, histerese e perdas no ferro", "Transformador ideal, real e ensaios em vazio/curto-circuito", "Princípios de conversão eletromecânica de energia", "Motores de indução trifásicos e curvas torque-velocidade", "Geradores síncronos e motores CC/brushless", "Noções de acionamento, inversores de frequência e proteção"],
            [book("Máquinas Elétricas de Fitzgerald e Kingsley", "Stephen D. Umans", "7ª ed.", "AMGH", "Referência Principal", "Padrão absoluto para transformadores e máquinas rotativas."), B_SADIKU], [book("Instalações Elétricas", "Hélio Creder", "16ª ed.", "LTC", "Prática Brasileira", "Ótimo para dimensionamento conforme NBR 5410.")],
            {"theoryPct": 35, "exercisesPct": 45, "labProjectPct": 20},
            make_phases(
                ("Sistemas Trifásicos", "Converter cargas Δ ↔ Y e calcular potências ativa, reativa e aparente.", "Resolver 12 problemas de redes trifásicas"),
                ("Circuitos Magnéticos e Transformadores", "Determinar circuito equivalente referido ao primário/secundário.", "Calcular rendimento e regulação de tensão"),
                ("Motores de Indução", "Interpretar escorregamento s e curvas conjugado × velocidade.", "Dimensionar motor para carga mecânica"),
                ("Máquinas Síncronas/CC e Acionamentos", "Analisar partida, frenagem e inversores de frequência.", "Estudo de caso de eficiência energética industrial"),
            ),
            ["Sempre use circuito equivalente por fase (linha-neutro) em sistemas trifásicos equilibrados.", "Fique atento à diferença entre tensão de linha (√3 V_f) e tensão de fase."],
            90,
        ),

        # --- MATERIAIS, ÓPTICA & FOTÔNICA ---
        tpl(
            "ciencia_mat", "Ciência e Engenharia dos Materiais", "materiais_optica", 3, 5,
            "Estrutura atômica e ligações químicas nos sólidos, estruturas cristalinas e defeitos, difusão atômica (Leis de Fick), propriedades mecânicas e ensaio de tração, diagramas de fases binários (Fe-C), tratamentos térmicos e panorama de metais, cerâmicas, polímeros e compósitos.",
            ["Classificação dos materiais e ligações químicas interatômicas", "Estruturas cristalinas (CCC, CFC, HC) e polímeros/vítreos", "Defeitos pontuais, discordâncias e contornos de grão", "Difusão no estado sólido: 1ª e 2ª Leis de Fick", "Propriedades mecânicas: módulo de Young, escoamento e tenacidade", "Diagramas de fases binários e regra da alavanca", "Sistema Ferro-Carbono e transformações de fase (TTT)", "Visão geral de materiais funcionais: elétricos, magnéticos e ópticos"],
            [B_CALLISTER, B_PADILHA], [book("Princípios de Ciência e Tecnologia dos Materiais", "Lawrence H. Van Vlack", "4ª ed.", "Campus/Elsevier", "Complementar", "Texto clássico com excelentes analogias físicas.")],
            {"theoryPct": 40, "exercisesPct": 40, "labProjectPct": 20},
            make_phases(
                ("Cristalografia e Defeitos", "Calcular fator de empacotamento atômico e densidade teórica.", "Resolver índices de Miller de planos e direções"),
                ("Difusão e Propriedades Mecânicas", "Aplicar equação de Arrhenius na difusão e ler curvas tensão-deformação.", "Calcular tenacidade, resiliência e limite de escoamento"),
                ("Diagramas de Fases", "Aplicar regra da alavanca em ligas eutéticas e no diagrama Fe-Fe₃C.", "Determinar frações mássicas de fases em 3 temperaturas"),
                ("Seleção e Aplicações Tecnológicas", "Correlacionar processamento → microestrutura → propriedade.", "Relatório de seleção de materiais para dispositivo físico"),
            ),
            ["A tríade central é: Processamento → Estrutura → Propriedades → Desempenho.", "Domine a regra da alavanca cedo — ela cai em toda prova de Materiais."],
            90,
        ),
        tpl(
            "caract_mat", "Técnicas de Caracterização de Materiais", "materiais_optica", 4, 5,
            "Princípios físicos e instrumentação de caracterização estrutural, morfológica, térmica e espectroscópica: difração de raios X (DRX), microscopia óptica e eletrônica (MEV/MET), microscopia de força atômica (AFM), espectroscopia UV-Vis, FTIR, Raman, XPS e análises térmicas (DSC/TGA).",
            ["Princípios de interação feixe-matéria e profundidade de sondagem", "Difração de Raios X (DRX): Bragg, Scherrer e refinamento básico", "Microscopia Eletrônica de Varredura (MEV) e EDS", "Microscopia Eletrônica de Transmissão (MET) e difração de elétrons", "Microscopias de Varredura por Sonda (AFM e STM)", "Espectroscopias vibracionais (FTIR e Raman) e eletrônicas (UV-Vis)", "Análise de superfície: XPS e espalhamento Rutherford", "Análises térmicas: TGA, DTA e Calorimetria Exploratória (DSC)"],
            [B_PADILHA, book("Materials Characterization: Introduction to Microscopic and Spectroscopic Methods", "Yang Leng", "2ª ed.", "Wiley-VCH", "Referência Principal", "Cobre todos os princípios físicos por trás dos equipamentos modernos.")], [B_CALLISTER],
            {"theoryPct": 35, "exercisesPct": 25, "labProjectPct": 40},
            make_phases(
                ("Interação Feixe-Amostra e DRX", "Indexar difratogramas simples e estimar tamanho de cristalito (Scherrer).", "Analisar padrão de DRX real em Python"),
                ("Microscopias Eletrônicas e de Sonda", "Distinguir contraste topográfico (SE) vs composicional (BSE) no MEV.", "Interpretar espectros EDS e imagens AFM"),
                ("Espectroscopias Ópticas e de Superfície", "Identificar modos vibracionais no FTIR/Raman e band gap no UV-Vis (Tauc).", "Plotar gráfico de Tauc a partir de absorbância"),
                ("Análises Térmicas e Estudo Integrado", "Ler Tg, Tm e decomposição em curvas DSC/TGA.", "Dossiê de caracterização multi-técnica de um nanomaterial"),
            ),
            ["Saber qual técnica escolher para responder a uma pergunta específica vale ouro em pesquisa e P&D.", "Revise óptica e estado sólido para entender DRX e Raman com profundidade."],
            90,
        ),
        tpl(
            "nano_semi", "Física de Semicondutores e Nanotecnologia", "materiais_optica", 5, 5,
            "Estrutura de bandas de semicondutores (Si, GaAs, gaps diretos/indiretos), estatística de portadores e nível de Fermi, transporte (deriva e difusão), junção p-n, diodos, transistores MOSFET, células solares, LEDs, poços quânticos, pontos quânticos e nanomateriais.",
            ["Gaps diretos e indiretos, massa efetiva e densidade de estados", "Semicondutores intrínsecos, dopados (n/p) e posição do nível de Fermi", "Transporte: mobilidade, deriva, difusão e relação de Einstein", "Geração, recombinação e equações de continuidade", "Física da junção p-n, região de depleção e equação do diodo", "Capacitor MOS e física do transistor MOSFET", "Dispositivos optoeletrônicos: LEDs, lasers semicondutores e células fotovoltaicas", "Confinamento quântico: poços 2D, nanofios 1D, quantum dots 0D e grafeno"],
            [book("Physics of Semiconductor Devices", "Simon M. Sze & Kwok K. Ng", "4ª ed.", "Wiley", "Bíblia dos Semicondutores", "Referência definitiva para dispositivos eletrônicos e optoeletrônicos."), B_KITTEL], [book("Semiconductor Physics and Devices", "Donald A. Neamen", "4ª ed.", "McGraw-Hill", "Didático", "Passos matemáticos muito claros para junção p-n e MOSFET.")],
            {"theoryPct": 40, "exercisesPct": 45, "labProjectPct": 15},
            make_phases(
                ("Portadores e Estatística em Semicondutores", "Calcular n, p e E_F variando temperatura e dopagem.", "Gráfico de n(T) identificando regimes extrínseco e intrínseco"),
                ("Transporte e Junção p-n", "Desenhar diagramas de bandas em equilíbrio e sob polarização.", "Calcular largura da zona de depleção e barreira de potencial"),
                ("MOSFET e Optoeletrônica", "Analisar eficiência quântica de células solares e emissão de LEDs.", "Simular curva I-V de célula fotovoltaica"),
                ("Nanoestruturas e Confinamento Quântico", "Relacionar tamanho de quantum dot com deslocamento do gap (blue shift).", "Seminário de artigo recente em nanotecnologia"),
            ),
            ["Desenhar diagramas de bandas de energia alinhando o nível de Fermi no equilíbrio resolve quase tudo.", "Conecte esta matéria com Mecânica Quântica (poço finito) e Física Estatística (Fermi-Dirac)."],
            120,
        ),
        tpl(
            "optica_av", "Óptica Avançada, Lasers e Fotônica", "materiais_optica", 5, 5,
            "Propagação matricial (ABCD) e óptica de Fourier, coerência espacial e temporal, interferometria avançada, óptica cristalina e birrefringência, princípios de funcionamento de lasers (cavidades, bombeio, feixes Gaussianos), fibras ópticas e óptica não-linear introdutória.",
            ["Óptica matricial ABCD e estabilidade de cavidades ópticas", "Óptica de Fourier: transformada espacial e filtragem óptica", "Teoria da coerência parcial, visibilidade de franjas e Michelson", "Propagação em meios anisotrópicos, birrefringência e placas de onda", "Efeito eletro-óptico (Pockels/Kerr) e acusto-óptico", "Equações de taxa de lasers, inversão de população e modos longitudinais", "Feixes Gaussianos: cintura w₀, parâmetro confocal e propagação", "Guias de onda planos, fibras ópticas e dispersão cromática"],
            [B_HECHT, B_SALEH], [book("Lasers", "Anthony E. Siegman", "1ª ed.", "University Science Books", "Aprofundamento em Lasers", "Referência completa de cavidades ressonantes e feixes Gaussianos.")],
            {"theoryPct": 40, "exercisesPct": 45, "labProjectPct": 15},
            make_phases(
                ("Óptica Matricial e Feixes Gaussianos", "Calcular cintura do feixe após passar por sistema de lentes via matriz ABCD.", "Script Python simulando propagação de feixe Gaussiano"),
                ("Coerência e Óptica de Fourier", "Relacionar difração de Fraunhofer com transformada 2D do objeto.", "Simular padrões de difração via FFT 2D"),
                ("Anisotropia e Polarização Avançada", "Usar cálculo de Jones para placas λ/4 e λ/2.", "Resolver sistema modulador eletro-óptico"),
                ("Física do Laser e Fibras Ópticas", "Calcular ganho limiar de cavidade Fabry-Perot e abertura numérica.", "Estudo de caso de sistema fotônico ou laser industrial"),
            ),
            ["O cálculo de Jones (matrizes 2x2) torna problemas de polarizadores e placas de onda imediatos.", "Revisar transformada de Fourier e equações de Maxwell potencializa muito seu aproveitamento."],
            120,
        ),
        tpl(
            "vacuo_crio", "Tecnologia de Vácuo e Criogenia", "materiais_optica", 4, 4,
            "Teoria cinética dos gases em baixa pressão, regimes de escoamento (viscoso, transição, molecular), condutância de tubulações, bombas de vácuo (mecânica, turbomolecular, difusora, iônica), medidores de vácuo, detecção de vazamentos (He), criogênicos (N₂, He líquidos) e isolamento térmico.",
            ["Regimes de pressão e número de Knudsen (viscoso vs molecular)", "Condutância, velocidade efetiva de bombeamento e tempo de evacuação", "Desgaseificação (outgassing), permeação e materiais compatíveis com UHV", "Bombas primárias (palhetas, scroll) e de alto/ultra-alto vácuo (turbo, iônica)", "Medidores: Pirani, capacitância, Penning e Bayard-Alpert", "Selos, flanges (KF, ISO, CF) e detecção de vazamentos com hélio", "Propriedades de fluidos criogênicos e liquefação (Joule-Thomson)", "Criostatos, termometria criogênica e blindagem térmica"],
            [book("A User's Guide to Vacuum Technology", "John F. O'Hanlon", "3ª ed.", "Wiley", "Referência Industrial", "Guia prático e teórico definitivo para projetar câmaras de vácuo."), book("Experimental Techniques in Low-Temperature Physics", "Guy K. White & Philip J. Meeson", "4ª ed.", "Oxford", "Criogenia", "Clássico para projeto de criostatos e termometria em baixa temperatura.")], [B_MOYSES_2],
            {"theoryPct": 35, "exercisesPct": 35, "labProjectPct": 30},
            make_phases(
                ("Cinética e Condutância em Vácuo", "Calcular condutância em série/paralelo no regime molecular.", "Dimensionar tubulação para evitar estrangulamento de bombeamento"),
                ("Bombas e Medidores", "Selecionar faixa de pressão correta para cada bomba e sensor.", "Montar diagrama P&ID de sistema de alto vácuo"),
                ("Materiais UHV e Vazamentos", "Comparar taxas de desgaseificação (inox, viton, cobre OFHC).", "Estudo de caso de detecção de microvazamentos"),
                ("Criogenia e Criostatos", "Calcular carga térmica por condução, radiação e gás residual.", "Projeto conceitual de câmara criogênica de caracterização"),
            ),
            ["Uma tubulação estreita e longa destrói a velocidade de uma bomba turbomolecular — calcule a condutância antes de tudo!", "Conhecimento raríssimo e muito valorizado em laboratórios de semicondutores, síncrotron e física experimental."],
            90,
        ),

        # --- ENGENHARIA, QUÍMICA & GESTÃO ---
        tpl(
            "quimica", "Química Geral e Tecnológica", "engenharia_gestao", 2, 4,
            "Estrutura atômica, ligações químicas, forças intermoleculares, estequiometria, termoquímica, cinética química, equilíbrio químico, eletroquímica (pilhas, eletrólise, corrosão) e aplicações tecnológicas em engenharia.",
            ["Teoria atômica, periodicidade e ligações químicas", "Geometria molecular, hibridização e forças intermoleculares", "Estequiometria, soluções e concentrações", "Termoquímica, entalpia e espontaneidade (ΔG)", "Cinética química, ordem de reação e catálise", "Equilíbrio químico, pH e soluções tampão", "Eletroquímica: potenciais padrão, Nernst e baterias", "Corrosão metálica, proteção catódica e materiais poliméricos"],
            [B_ATKINS, B_BROWN_CHEM], [B_CALLISTER],
            {"theoryPct": 35, "exercisesPct": 45, "labProjectPct": 20},
            make_phases(
                ("Estrutura e Ligações", "Correlacionar eletronegatividade e ligações com propriedades dos sólidos.", "Lista de geometria e forças intermoleculares"),
                ("Estequiometria e Termoquímica", "Equilibrar reações redox e aplicar Lei de Hess.", "15 problemas de balanço material e térmico"),
                ("Cinética e Equilíbrio", "Calcular constantes de equilíbrio Kp/Kc e deslocamentos.", "Análise de velocidades de reação e energia de ativação"),
                ("Eletroquímica e Corrosão", "Aplicar equação de Nernst em células galvânicas e sensores.", "Estudo de caso de bateria de íons de lítio ou corrosão"),
            ),
            ["A eletroquímica e o ΔG voltam fortemente em materiais, células a combustível e caracterização.", "Use os conceitos quânticos iniciais de orbitais como prévia leve da Física Moderna."],
            90,
        ),
        tpl(
            "mec_solidos", "Mecânica dos Sólidos e Resistência dos Materiais", "engenharia_gestao", 4, 5,
            "Estática de estruturas, esforços internos (normal, cortante, momento fletor e torçor), tensão e deformação axial, lei de Hooke generalizada, torção de eixos circulares, flexão pura e composta, transformações de tensão (Círculo de Mohr) e flambagem de colunas.",
            ["Equilíbrio de corpos rígidos, apoios e reações", "Esforços solicitantes internos e diagramas V e M", "Tensão normal, cisalhamento e fator de segurança", "Deformação axial, coeficiente de Poisson e tensões térmicas", "Torção em eixos circulares maciços e vazados", "Flexão pura em vigas: fórmula da flexão e momento de inércia", "Estado plano de tensões e Círculo de Mohr", "Critérios de falha (Tresca/von Mises) e flambagem de Euler"],
            [B_BEER, book("Resistência dos Materiais", "Russell C. Hibbeler", "10ª ed.", "Pearson", "Exercícios Variados", "Muito didático para diagramas de esforço cortante e momento fletor.")], [B_CALLISTER],
            {"theoryPct": 30, "exercisesPct": 60, "labProjectPct": 10},
            make_phases(
                ("Estática e Diagramas V/M", "Traçar diagramas de cortante e fletor sem errar sinais.", "15 vigas isostáticas resolvidas"),
                ("Carga Axial e Torção", "Calcular deslocamentos em barras compostas e ângulo de torção.", "Resolver sistemas hiperestáticos simples"),
                ("Flexão em Vigas", "Calcular centroide, momento de inércia I e tensão máxima σ = My/I.", "Dimensionar perfil de viga sujeita à flexão"),
                ("Círculo de Mohr e Falha", "Determinar tensões principais σ₁, σ₂ e aplicar critério de von Mises.", "Simulado de dimensionamento estrutural completo"),
            ),
            ["Faça cortes imaginários em cada trecho da viga para escrever V(x) e M(x) sem decorar regras frágeis.", "O tensor de tensões é análogo ao tensor de inércia — um excelente treino tensorial."],
            90,
        ),
        tpl(
            "fen_transp", "Fenômenos de Transporte e Mecânica dos Fluidos", "engenharia_gestao", 4, 5,
            "Propriedades dos fluidos, viscosidade e tensão de cisalhamento, balanços integrais e diferenciais de massa, momento (Navier-Stokes), análise dimensional (Pi de Buckingham), escoamentos laminares/turbulentos em dutos, transferência de calor (condução, convecção, radiação) e transferência de massa.",
            ["Viscosidade, fluidos newtonianos e não-newtonianos", "Balanços em volume de controle (Reynolds) e Bernoulli estendido", "Equações diferenciais da continuidade e Navier-Stokes", "Escoamento laminar exato (Couette e Poiseuille)", "Análise dimensional (Reynolds, Prandtl, Nusselt) e perda de carga", "Condução térmica estacionária e transiente (Biot)", "Convecção forçada e natural; trocadores de calor", "Radiação térmica (Stefan-Boltzmann) e difusão mássica (Fick)"],
            [B_FOX, B_INCROPERA], [book("Fenômenos de Transporte", "R. Byron Bird, Warren E. Stewart & Edwin N. Lightfoot", "2ª ed.", "LTC", "Visão Unificada", "Conecta magistralmente momento, energia e massa com rigor tensorial.")],
            {"theoryPct": 35, "exercisesPct": 50, "labProjectPct": 15},
            make_phases(
                ("Conservação em Volume de Controle", "Aplicar teorema de transporte de Reynolds em jatos e bombas.", "12 problemas de forças em curvas e bocais"),
                ("Navier-Stokes e Dutos", "Simplificar Navier-Stokes para geometrias simples e usar Moody.", "Dimensionar sistema de bombeamento com perda de carga"),
                ("Condução e Convecção Térmica", "Montar circuitos de resistências térmicas e estimar h convectivo.", "Calcular dissipador de calor para componente eletrônico"),
                ("Radiação e Analogia de Massa", "Calcular fatores de forma em radiação e fluxo difusivo.", "Projeto térmico integrado de dispositivo físico"),
            ),
            ["Reconheça a analogia matemática entre Fourier (calor), Fick (massa) e Newton (viscosidade).", "Sempre calcule o número de Reynolds primeiro para saber se o escoamento é laminar ou turbulento."],
            90,
        ),
        tpl(
            "intro_engfis", "Introdução à Engenharia Física", "engenharia_gestao", 1, 2,
            "História e identidade da Engenharia Física no Brasil e no mundo, áreas de atuação (P&D, fotônica, materiais, instrumentação, ciência de dados), metodologia científica e de projeto de engenharia, ética profissional e planejamento de carreira.",
            ["Origem da Engenharia Física e comparação com Física e outras engenharias", "Eixos temáticos do curso e interpretação da matriz curricular", "Atuação profissional: indústria de alta tecnologia, pesquisa e startups", "Leitura crítica de artigos científicos e patentes", "Método científico vs método de projeto em engenharia (CDIO)", "Segurança laboratorial e boas práticas experimentais", "Ética científica, propriedade intelectual e impacto socioambiental", "Planejamento de trajetória acadêmica (IC, estágio, intercâmbio)"],
            [book("Introdução à Engenharia", "Walter Antonio Bazzo & Luiz Teixeira do Vale Pereira", "4ª ed.", "UFSC", "Identidade Profissional", "Ótima visão crítica do papel social e tecnológico do engenheiro."), book("A Ciência e os Desafios do Novo Século", "José Goldemberg (org.)", "1ª ed.", "EdUSP", "Contexto Brasileiro", "Contextualiza C&T e inovação no Brasil.")], [B_ECO],
            {"theoryPct": 40, "exercisesPct": 10, "labProjectPct": 50},
            make_phases(
                ("Mapeando o Curso e Laboratórios", "Conhecer grupos de pesquisa do departamento e grade curricular.", "Entrevistar um veterano ou professor de laboratório"),
                ("Artigos, Patentes e Inovação", "Aprender a usar Google Scholar, Web of Science e busca de patentes.", "Fichar 2 artigos da área de interesse"),
                ("Mini-Projeto de Engenharia", "Identificar um problema real e propor solução conceitual.", "Apresentação pitch de 5 minutos"),
                ("Plano de Carreira e IC", "Estruturar metas para os próximos 4 anos (IC, linguagens, estágios).", "Relatório de planejamento individual"),
            ),
            ["Aproveite esta matéria para visitar todos os laboratórios do departamento e escolher cedo uma Iniciação Científica.", "Use a grade interativa deste app para visualizar onde cada matéria do 1º ano deságua!"],
            60,
        ),
        tpl(
            "metodologia", "Metodologia Científica e Expressão Técnica", "engenharia_gestao", 2, 3,
            "Normas de redação científica e técnica (ABNT/IEEE), busca e gestão de referências bibliográficas (BibTeX/Zotero), escrita em LaTeX, estrutura de artigos, relatórios e projetos de pesquisa, além de técnicas de apresentação oral científica.",
            ["Tipos de conhecimento e método científico hipotético-dedutivo", "Pesquisa em bases científicas (Scopus, SciELO, arXiv, IEEE)", "Fichamento, síntese crítica e combate ao plágio", "Formatação profissional de documentos técnicos em LaTeX", "Gerenciamento de citações e bibliografia (ABNT e IEEE)", "Estrutura IMRaD de artigos e relatórios experimentais", "Apresentação de dados, tabelas e figuras com clareza", "Comunicação oral e defesa de projetos técnicos"],
            [B_ECO, book("Metodologia do Trabalho Científico", "Antônio Joaquim Severino", "24ª ed.", "Cortez", "Referência Nacional", "Base sólida de estruturação acadêmica no Brasil.")], [B_TAYLOR_ERR],
            {"theoryPct": 30, "exercisesPct": 20, "labProjectPct": 50},
            make_phases(
                ("Busca Bibliográfica e Zotero", "Configurar gerenciador de referências e realizar busca booleana.", "Coletar 10 artigos relevantes sobre um tema"),
                ("Domínio de LaTeX", "Configurar documento com equações, figuras e referências cruzadas.", "Template próprio de relatório em LaTeX"),
                ("Redação de Revisão / Relatório", "Escrever texto técnico conciso, impessoal e bem referenciado.", "Rascunho revisado pelos pares"),
                ("Seminário Técnico", "Preparar slides visuais com menos texto e mais física/dados.", "Apresentação oral de 10 minutos"),
            ),
            ["Aprender LaTeX cedo poupa dezenas de horas no TCC e nos relatórios avançados.", "Em slides científicos, mostre gráficos grandes e legíveis — nunca parágrafos inteiros."],
            60,
        ),
        tpl(
            "humanidades", "Ciência, Tecnologia, Sociedade e Sustentabilidade", "engenharia_gestao", 1, 3,
            "Relações entre desenvolvimento científico-tecnológico, sociedade, economia e meio ambiente; avaliação de ciclo de vida, matriz energética brasileira, gestão ambiental, ética na tecnologia e responsabilidade socioambiental na engenharia.",
            ["História da ciência e revoluções industriais", "Construção social da tecnologia e impacto no trabalho", "Sustentabilidade, limites planetários e ODS da ONU", "Transição energética, renováveis e emissões de carbono", "Avaliação de ciclo de vida (ACV) de produtos tecnológicos", "Legislação ambiental básica e economia circular", "Ética em pesquisa, IA, dados e tecnologias duais", "Engenharia cidadã e extensão universitária"],
            [book("Ciência, Tecnologia e Sociedade", "Walter A. Bazzo et al.", "2ª ed.", "UFSC", "Referência CTS", "Base conceitual para pensar engenharia além do cálculo."), book("Meio Ambiente e Engenharia", "Braga et al.", "2ª ed.", "Pearson", "Sustentabilidade", "Cobre energia, resíduos e ciclo de vida.")], [book("Ética e Engenharia", "Mike W. Martin & Roland Schinzinger", "4ª ed.", "AMGH", "Ética Profissional", "Estudos de caso reais de decisões éticas na engenharia.")],
            {"theoryPct": 50, "exercisesPct": 10, "labProjectPct": 40},
            make_phases(
                ("Fundamentos CTS", "Analisar controvérsias tecnológicas históricas e atuais.", "Resenha crítica de estudo de caso"),
                ("Energia e Ciclo de Vida", "Comparar pegada de carbono de tecnologias (FV, baterias, hidrogênio).", "Análise simplificada de ciclo de vida"),
                ("Ética e Legislação", "Debater responsabilidade técnica do engenheiro (CREA/CONFEA).", "Debate estruturado sobre dilema ético"),
                ("Projeto Socioambiental", "Propor aplicação da Engenharia Física para desafio local/ODS.", "Relatório ou cartaz de extensão"),
            ),
            ["Ótima disciplina para desenvolver pensamento sistêmico e escrita argumentativa para editais de fomento.", "Relacione os temas às tecnologias da sua ênfase."],
            60,
        ),
        tpl(
            "gestao_empreend", "Gestão de Projetos, Economia e Empreendedorismo", "engenharia_gestao", 2, 4,
            "Engenharia econômica (VPL, TIR, payback), análise de custos e viabilidade de projetos tecnológicos, gestão ágil e tradicional (PMBOK/Scrum), propriedade intelectual (patentes), transferência tecnológica e modelagem de negócios de base científica (deep tech).",
            ["Matemática financeira e fluxo de caixa de projetos", "Indicadores de viabilidade: VPL, TIR, Payback e sensibilidade", "Estrutura analítica de projetos (EAP), cronograma e riscos", "Métodos ágeis (Scrum/Kanban) aplicados a P&D de hardware/software", "Propriedade intelectual: patentes, sigilo e licenciamento", "Ecossistema de inovação, editais (FAPESP/FINEP/CNPq) e spin-offs", "Proposta de valor, Canvas e validação com clientes", "Liderança de equipes multidisciplinares e tomada de decisão"],
            [book("Engenharia Econômica", "Carlos Patrício Samanez", "1ª ed.", "Pearson", "Viabilidade", "Direto para VPL, TIR e análise de investimentos."), book("Startup de Base Tecnológica", "Steve Blank & Bob Dorf", "1ª ed.", "Alta Books", "Deep Tech", "Excelente para validar tecnologias de laboratório no mercado.")], [book("Um Guia do Conhecimento em Gerenciamento de Projetos (PMBOK)", "PMI", "7ª ed.", "PMI", "Gestão", "Referência de escopo, prazo, custo e risco.")],
            {"theoryPct": 35, "exercisesPct": 25, "labProjectPct": 40},
            make_phases(
                ("Engenharia Econômica", "Dominar fluxos de caixa, juros compostos, VPL e TIR.", "Planilha de viabilidade de equipamento/planta"),
                ("Gestão de Escopo e Riscos", "Criar EAP, matriz de riscos e cronograma realista.", "Plano de projeto para protótipo de engenharia"),
                ("Patentes e Financiamento", "Buscar patentes no INPI/Espacenet e mapear editais de P&D.", "Análise de anterioridade de uma tecnologia"),
                ("Modelo de Negócio Deep Tech", "Estruturar Business Model Canvas e pitch para tecnologia física.", "Pitch final de 7 minutos com números"),
            ),
            ["Engenheiros físicos frequentemente lideram projetos de P&D e startups deep tech — saber calcular VPL e proteger patentes é um diferencial enorme.", "Use uma ferramenta real (Trello/Notion/Gantt) no projeto em grupo."],
            60,
        ),
        tpl(
            "integracao_latam", "Ciclo Comum Latino-Americano e Idiomas", "engenharia_gestao", 1, 3,
            "Formação interdisciplinar característica da UNILA voltada à integração cultural, científica e tecnológica da América Latina, epistemologia das ciências, políticas científicas regionais e competência comunicativa bilíngue (Português/Espanhol).",
            ["Fundamentos históricos e geopolíticos da América Latina", "Cooperação científica e tecnológica sul-americana", "Epistemologia e diálogos interdisciplinares em ciência", "Leitura e redação técnico-científica em Espanhol e Português", "Desafios regionais de energia, biodiversidade e infraestrutura", "Seminários integradores multiculturais"],
            [book("As Veias Abertas / Ensaios de Ciência na América Latina", "Eduardo Galeano & Hebe Vessuri", "Ed. variada", "L&PM / UNESCO", "Contexto Regional", "Ajuda a compreender a história da ciência e dependência tecnológica na região."), book("Gramática y Redacción Científica en Español", "Real Academia / UNILA", "1ª ed.", "EDUNILA", "Bilinguismo", "Apoio à produção de textos técnicos bilíngues.")], [B_ECO],
            {"theoryPct": 50, "exercisesPct": 10, "labProjectPct": 40},
            make_phases(
                ("Leitura Bilíngue e Contexto", "Praticar leitura fluida de textos científicos em espanhol e português.", "Fichamentos bilíngues semanais"),
                ("Política Científica Regional", "Mapear centros de referência em Física e Engenharia no Mercosul.", "Mapa comparativo de institutos (Balseiro, CNPEM, etc.)"),
                ("Diálogos Interdisciplinares", "Conectar formação física com demandas regionais (Itaipu, energias).", "Ensaio argumentativo em dupla multicultural"),
                ("Síntese Integradora", "Apresentar trabalho oral integrando ciência e sociedade latino-americana.", "Seminário final em português/espanhol"),
            ),
            ["Aproveite a convivência bilíngue para ler artigos e manuais em espanhol naturalmente.", "Conecte temas do ciclo comum com projetos de energia e instrumentação da região trinacional."],
            60,
        ),

        # --- PRÁTICA, PROJETOS, EXTENSÃO, ESTÁGIO & TCC ---
        tpl(
            "pief", "Projeto Integrador em Engenharia Física", "pratica_tcc", 3, 5,
            "Disciplina prática baseada em problemas (PBL) onde equipes especificam, projetam, simulam, constroem e testam protótipos físico-tecnológicos integrando sensores, eletrônica, mecânica, computação e análise de dados.",
            ["Identificação de problema tecnológico e requisitos de engenharia", "Geração de alternativas e estudo de viabilidade técnica", "Modelagem física e simulação prévia do sistema", "Projeto eletrônico, mecânico (CAD) e firmware", "Montagem de protótipo em laboratório ou oficina", "Testes de bancada, calibração e validação estatística", "Documentação técnica e análise de falhas", "Demonstração funcional e apresentação em banca"],
            [B_BALBINOT, B_TAYLOR_ERR], [book("Engenharia de Projeto", "Clive L. Dym & Patrick Little", "3ª ed.", "Bookman", "Metodologia de Projeto", "Estrutura o processo desde requisitos até protótipo validado.")],
            {"theoryPct": 10, "exercisesPct": 10, "labProjectPct": 80},
            make_phases(
                ("Especificação e Anteprojeto", "Definir requisitos mensuráveis, cronograma e lista de componentes.", "Revisão preliminar de projeto (PDR)"),
                ("Simulação e Compras", "Validar subsistemas no computador e garantir chegada de peças.", "Esquemáticos e modelos CAD congelados"),
                ("Integração e Bancada", "Montar hardware, escrever código e depurar módulo a módulo.", "Primeiro teste integrado em bancada"),
                ("Validação e Relatório Final", "Medir desempenho real vs requisito e documentar lições aprendidas.", "Demo ao vivo + relatório técnico final"),
            ),
            ["Comece comprando/solicitando os componentes críticos na semana 2 para não travar na reta final.", "Teste cada módulo isoladamente antes de ligar tudo junto."],
            120,
        ),
        tpl(
            "extensao", "Atividades Extensionistas em Física e Tecnologia", "pratica_tcc", 2, 3,
            "Ações acadêmicas de extensão universitária conectando a Engenharia Física à comunidade externa: oficinas de ciência e robótica em escolas públicas, divulgação científica, tecnologia assistiva, energia comunitária ou consultoria tecnológica social.",
            ["Conceito e diretrizes curriculares nacionais de extensão", "Mapeamento de demandas da comunidade externa", "Comunicação científica acessível para públicos não-especialistas", "Desenvolvimento de experimentos demonstrativos ou soluções sociais", "Execução em campo (escolas, museus, cooperativas, ONGs)", "Registro, indicadores de impacto e relatório reflexivo"],
            [book("Extensão Universitária: Diálogo com a Sociedade", "FORPROEX", "1ª ed.", "UFMG/MEC", "Diretrizes", "Orienta o protagonismo estudantil e a indissociabilidade ensino-pesquisa-extensão."), book("Física para Todos / Experimentos de Baixo Custo", "Alberto Gaspar", "2ª ed.", "Ática", "Divulgação & Bancada", "Excelente fonte de experimentos didáticos acessíveis.")], [B_ECO],
            {"theoryPct": 15, "exercisesPct": 5, "labProjectPct": 80},
            make_phases(
                ("Diagnóstico e Parceria", "Definir público-alvo e alinhar expectativas com a instituição parceira.", "Plano de ação extensionista aprovado"),
                ("Preparação de Materiais/Protótipos", "Construir kits experimentais seguros e roteiros claros.", "Teste piloto dos experimentos no campus"),
                ("Execução na Comunidade", "Realizar oficinas, visitas ou implantações com registro de feedback.", "Coleta de evidências e depoimentos"),
                ("Avaliação de Impacto", "Consolidar métricas de alcance e aprendizado mútuo.", "Relatório final de extensão"),
            ),
            ["Documente com fotos, listas de presença e termos desde o dia 1 para facilitar a validação das horas.", "Explicar física avançada para estudantes do ensino médio solidifica absurdamente sua própria base."],
            60,
        ),
        tpl(
            "estagio", "Estágio Curricular Supervisionado", "pratica_tcc", 3, 12,
            "Vivência profissional supervisionada em indústrias de base tecnológica, laboratórios de P&D, centros nacionais (CNPEM, INPE, Embraer, etc.), empresas de instrumentação, dados, energia ou tecnologia, aplicando competências da Engenharia Física.",
            ["Prospecção de vagas, currículo técnico e preparação para entrevistas", "Integração ao ambiente corporativo ou de P&D", "Plano de atividades alinhado entre empresa e orientador docente", "Execução de atividades técnicas com registro contínuo", "Segurança do trabalho, normas da qualidade e trabalho em equipe", "Elaboração e defesa do relatório final de estágio"],
            [book("Manual de Estágio e Carreira em Engenharia", "Coordenação de Curso", "Atualizada", "Universidade", "Regulamento", "Leia atentamente prazos, TCE e carga horária mínima exigida pela sua IES."), B_ECO], [book("Clean Code / O Programador Pragmático (para área tech)", "Robert C. Martin", "1ª ed.", "Alta Books", "Boas Práticas", "Útil caso o estágio envolva software, dados ou automação.")],
            {"theoryPct": 10, "exercisesPct": 10, "labProjectPct": 80},
            make_phases(
                ("Onboarding e Plano de Estágio", "Assinar Termo de Compromisso (TCE) antes de iniciar e entender processos internos.", "TCE homologado e metas do trimestre"),
                ("Execução Guiada", "Assumir primeiras entregas técnicas e pedir feedback semanal.", "Primeira entrega validada pelo supervisor"),
                ("Autonomia e Melhoria Contínua", "Propor otimização, script, experimento ou análise própria.", "Projeto de impacto documentado"),
                ("Relatório e Avaliação Final", "Redigir relatório técnico conectando a prática às disciplinas do curso.", "Assinaturas e aprovação do orientador"),
            ),
            ["Nunca comece um estágio sem o TCE devidamente assinado pela universidade — horas retroativas costumam ser rejeitadas.", "Mantenha um diário semanal do que você fez: na hora de escrever o relatório final, ele salva sua vida."],
            120,
        ),
        tpl(
            "tcc", "Trabalho de Conclusão de Curso (TCC)", "pratica_tcc", 5, 8,
            "Desenvolvimento individual de pesquisa científica ou projeto de engenharia de alta complexidade sob orientação docente, abrangendo revisão bibliográfica, metodologia experimental/computacional/teórica, análise crítica de resultados, redação de monografia e defesa pública em banca.",
            ["Definição de tema, orientador e pergunta de pesquisa/projeto", "Revisão sistemática do estado da arte", "Elaboração de projeto de TCC (introdução, objetivos, cronograma)", "Desenvolvimento experimental, simulação numérica ou dedução teórica", "Tratamento estatístico e discussão crítica dos resultados", "Redação da monografia final em LaTeX/ABNT", "Revisão com orientador e entrega à banca examinadora", "Preparação de slides e defesa oral perante banca"],
            [B_ECO, B_TAYLOR_ERR], [book("Guia de Normalização de Trabalhos Acadêmicos", "Biblioteca Universitária", "Vigente", "IES", "Normas de Entrega", "Siga o template LaTeX oficial da biblioteca da sua universidade.")],
            {"theoryPct": 25, "exercisesPct": 15, "labProjectPct": 60},
            make_phases(
                ("Recorte e Revisão Bibliográfica", "Fechar escopo realista (não tente resolver o mundo em 1 semestre!) e ler 15+ artigos.", "Capítulos de Introdução e Revisão rascunhados"),
                ("Execução Experimental / Simulação", "Coletar dados ou rodar simulações principais cedo para ter margem de erro.", "Primeiros resultados e gráficos preliminares"),
                ("Análise e Redação Completa", "Escrever Metodologia, Resultados, Discussão e Conclusões em ritmo constante.", "Versão completa enviada ao orientador"),
                ("Ajustes e Defesa em Banca", "Incorporar correções e ensaiar apresentação cronometrada (20 min).", "Defesa pública aprovada e depósito final"),
            ),
            ["Escopo realista > tema grandioso inacabado. Alinhe entregas quinzenais com seu orientador.", "Escreva enquanto desenvolve — deixar toda a redação para as últimas 2 semanas gera estresse desnecessário."],
            120,
        ),
        tpl(
            "optativa_av", "Tópicos Avançados / Optativa de Ênfase", "materiais_optica", 4, 4,
            "Disciplina optativa direcionada à ênfase escolhida pelo estudante (Fotônica, Nanomateriais, Controle Avançado, Energia Solar, Microeletrônica, Acústica, Geofísica ou Computação Quântica), aprofundando fronteiras tecnológicas contemporâneas.",
            ["Contextualização do estado da arte na subárea escolhida", "Modelos físicos avançados específicos da ênfase", "Ferramentas de projeto, simulação ou caracterização dedicada", "Análise de artigos recentes de alto impacto", "Desenvolvimento de estudo de caso ou projeto aplicado", "Seminário integrador de fronteira tecnológica"],
            [B_SALEH, B_SZE if False else B_KITTEL], [B_ASHCROFT],
            {"theoryPct": 40, "exercisesPct": 30, "labProjectPct": 30},
            make_phases(
                ("Fundamentos da Ênfase", "Revisar os pré-requisitos específicos aplicados ao tópico avançado.", "Resumo conceitual dos modelos principais"),
                ("Leitura de Artigos de Fronteira", "Analisar 3 publicações recentes identificando método e limitação.", "Apresentação crítica de artigo"),
                ("Modelagem ou Simulação", "Aplicar ferramenta computacional ou experimental ao tema.", "Resultados preliminares do estudo de caso"),
                ("Trabalho Final Aplicado", "Consolidar projeto ou monografia curta da optativa.", "Entrega e apresentação final"),
            ),
            ["Escolha suas optativas pensando no TCC e no mercado/pós-graduação que deseja seguir.", "Converse com professores e veteranos da ênfase antes de montar sua grade."],
            90,
        ),
        tpl(
            "energias_ren", "Energias Renováveis e Conversão de Energia", "materiais_optica", 3, 4,
            "Princípios físicos e tecnológicos de conversão de energia solar fotovoltaica e térmica, energia eólica, biomassa, hidrelétrica, células a combustível e armazenamento em baterias e hidrogênio verde.",
            ["Matriz energética global/brasileira e termodinâmica da conversão", "Radiação solar e física de células fotovoltaicas (limite Shockley-Queisser)", "Dimensionamento de sistemas fotovoltaicos on-grid e off-grid", "Aerodinâmica básica e limite de Betz em turbinas eólicas", "Energia hidráulica, biomassa e biogás", "Células a combustível (PEM/SOFC) e produção de hidrogênio verde", "Armazenamento eletroquímico: baterias de lítio e supercapacitores", "Integração à rede elétrica e smart grids"],
            [book("Energia Solar Fotovoltaica: Conceitos e Aplicações", "João Tavares Pinho & Marco Antonio Galdino", "1ª ed.", "CEPEL/CRESESB", "Referência Brasileira", "Manual técnico gratuito e completo usado em engenharia solar no Brasil."), B_CALLISTER], [B_INCROPERA],
            {"theoryPct": 35, "exercisesPct": 35, "labProjectPct": 30},
            make_phases(
                ("Recurso Energético e Limites Físicos", "Entender limites de Carnot, Betz e Shockley-Queisser.", "Comparar eficiências teóricas vs comerciais"),
                ("Sistemas Fotovoltaicos", "Interpretar curvas I-V e P-V e calcular sombreamento/inversores.", "Dimensionar sistema solar residencial/rural"),
                ("Eólica, Hidrogênio e Baterias", "Avaliar densidade energética e eficiência de ciclo completo.", "Cálculo de balanço energético de sistema híbrido"),
                ("Projeto Sustentável Regional", "Propor solução energética para comunidade ou planta industrial.", "Relatório técnico-econômico de viabilidade"),
            ),
            ["Área estratégica na UFOPA, USP e federais — conecta física de semicondutores, fluidos e eletroquímica.", "Consulte os dados solarimétricos do Atlas Brasileiro (INPE) em seus projetos."],
            90,
        ),
        tpl(
            "acustica_geofis", "Acústica Aplicada, Vibrações e Geofísica", "fisica_avancada", 4, 4,
            "Propagação de ondas elásticas e acústicas em fluidos e sólidos, impedância acústica, acústica de salas e controle de ruído, análise modal de vibrações, transdutores ultrassônicos e métodos físicos aplicados à geofísica e atmosfera.",
            ["Equação da onda acústica, pressão sonora e escala decibel (dB)", "Reflexão, transmissão e impedância acústica em interfaces", "Acústica arquitetônica: tempo de reverberação (Sabine) e absorção", "Vibrações mecânicas em múltiplos graus de liberdade e análise modal", "Ultrassom, ensaios não-destrutivos e efeito piezoelétrico", "Ondas sísmicas (P, S e superficiais) e métodos gravimétricos/magnéticos", "Física da atmosfera, balanço radiativo e sensoriamento remoto"],
            [book("Fundamentals of Acoustics", "Lawrence E. Kinsler et al.", "4ª ed.", "Wiley", "Bíblia da Acústica", "Referência clássica para propagação sonora, cavidades e transdutores."), B_MOYSES_2], [B_THORNTON],
            {"theoryPct": 40, "exercisesPct": 40, "labProjectPct": 20},
            make_phases(
                ("Ondas Sonoras e Decibéis", "Dominar soma logarítmica de níveis sonoros e impedância.", "10 problemas de transmissão sonora em paredes"),
                ("Vibrações e Isolamento", "Calcular transmissibilidade e dimensionar isoladores de vibração.", "Analisar espectro FFT de sinal vibracional"),
                ("Ultrassom e Ensaios Não-Destrutivos", "Medir espessuras ou defeitos via tempo de voo acústico.", "Estudo de caso de transdutor piezoelétrico"),
                ("Aplicações Geofísicas / Atmosféricas", "Interpretar perfis sísmicos ou dados de sensoriamento atmosférico.", "Mini-projeto de processamento de sinais físicos"),
            ),
            ["Treine usar FFT (Transformada Rápida de Fourier) para analisar sinais acústicos e sísmicos.", "Lembre que decibel é razão logarítmica de potência/intensidade (10 log vs 20 log em pressão)."],
            90,
        ),
        tpl(
            "microfab", "Microeletrônica e Microfabricação", "materiais_optica", 5, 5,
            "Processos físicos e químicos em sala limpa para fabricação de circuitos integrados e dispositivos MEMS: crescimento de cristais (Czochralski), oxidação térmica, fotolitografia, implantação iônica, deposição de filmes finos (PVD/CVD) e corrosão (etching).",
            ["Arquitetura de salas limpas e controle de contaminação", "Crescimento de monocristais de silício e preparo de wafers", "Oxidação térmica seca/úmida (modelo Deal-Grove)", "Difusão de dopantes e implantação iônica", "Fotolitografia óptica, fotorresistes e limites de resolução (Rayleigh)", "Deposição física (evaporação, sputtering) e química (CVD, ALD)", "Corrosão úmida isotrópica e seca anisotrópica por plasma (RIE)", "Integração CMOS básica e sensores MEMS"],
            [book("Silicon VLSI Technology: Fundamentals, Practice and Modeling", "James D. Plummer, Michael D. Deal & Peter B. Griffin", "1ª ed.", "Pearson", "Referência em Sala Limpa", "Cobre toda a física de processos de microfabricação em detalhes."), B_SEDRA], [B_CALLISTER],
            {"theoryPct": 40, "exercisesPct": 35, "labProjectPct": 25},
            make_phases(
                ("Wafers, Oxidação e Dopagem", "Calcular espessura de óxido (Deal-Grove) e perfis gaussianos de dopagem.", "Simular perfil de difusão em Python"),
                ("Litografia e Óptica de Resolução", "Relacionar NA e λ ao tamanho mínimo de característica (CD).", "Desenhar máscara simples de dispositivo"),
                ("Filmes Finos e Plasma (Etching)", "Comparar cobertura de degrau entre evaporação, sputtering e ALD.", "Fluxograma de processo para resistor/capacitor MOS"),
                ("Integração de Dispositivo MEMS/CMOS", "Sequenciar etapas de máscara sem conflitos térmicos.", "Projeto de fluxo completo de fabricação"),
            ),
            ["A ordem térmica das etapas é crítica: processos de alta temperatura devem vir antes da metalização!", "Excelente integração entre vácuo, óptica (litografia), química e semicondutores."],
            120,
        ),
        tpl(
            "idiomas_adicional", "Português / Espanhol Adicional", "engenharia_gestao", 2, 4,
            "Desenvolvimento de competência comunicativa intercultural em Português ou Espanhol como língua adicional, abrangendo leitura de textos científicos, produção escrita acadêmica e expressão oral no contexto latino-americano.",
            ["Compreensão oral e fonética contrastiva Português/Espanhol", "Vocabulário técnico-científico e cognatos falsos", "Leitura crítica de artigos e manuais de engenharia no idioma adicional", "Redação de resumos, relatórios e e-mails acadêmicos", "Argumentação e apresentação de seminários bilíngues", "Integração cultural e terminologia regional"],
            [book("Gramática y Redacción Científica en Español / Português", "UNILA / Real Academia", "1ª ed.", "EDUNILA", "Bilinguismo", "Base de apoio para o ciclo comum bilíngue da UNILA."), B_ECO], [B_ATKINS],
            {"theoryPct": 35, "exercisesPct": 35, "labProjectPct": 30},
            make_phases(
                ("Compreensão e Estruturas Base", "Fixar falsos cognatos e tempos verbais essenciais.", "Fichamento de 3 textos curtos no idioma adicional"),
                ("Leitura Técnico-Científica", "Extrair métodos e conclusões de artigos em espanhol/português.", "Resumo estruturado bilíngue"),
                ("Produção Escrita Acadêmica", "Escrever relatório técnico aplicando conectores formais.", "Revisão textual em pares"),
                ("Comunicação Oral", "Apresentar seminário técnico de 8 minutos no idioma adicional.", "Seminário oral avaliado"),
            ),
            ["Leia manuais técnicos e artigos no idioma adicional para ganhar vocabulário da sua área rapidamente.", "Pratique em grupos mistos com colegas hispanofalantes e lusófonos."],
            60,
        ),
        tpl(
            "etica_ciencia", "Ética e Ciência", "engenharia_gestao", 2, 3,
            "Reflexão filosófica e ética sobre a produção científica e tecnológica: integridade em pesquisa, responsabilidade social do engenheiro, dilemas contemporâneos em IA, energia, meio ambiente e uso dual da tecnologia.",
            ["Fundamentos de ética filosófica e bioética", "Integridade científica: plágio, fabricação de dados e autoria", "Responsabilidade profissional e códigos de ética (CONFEA/CREA)", "Tecnologias duais, vigilância, IA e privacidade", "Impactos socioambientais de grandes projetos tecnológicos", "Debates contemporâneos em política científica"],
            [book("Ética e Engenharia", "Mike W. Martin & Roland Schinzinger", "4ª ed.", "AMGH", "Referência Principal", "Estudos de caso clássicos de decisões éticas em engenharia."), book("Ciência, Tecnologia e Sociedade", "Walter A. Bazzo et al.", "2ª ed.", "UFSC", "Contexto CTS", "Conecta ciência, valores humanos e sociedade.")], [B_ECO],
            {"theoryPct": 50, "exercisesPct": 10, "labProjectPct": 40},
            make_phases(
                ("Teorias Éticas e Ciência", "Comparar deontologia, utilitarismo e ética da virtude aplicadas à pesquisa.", "Resenha crítica de caso histórico"),
                ("Integridade em Pesquisa", "Analisar boas práticas de coleta de dados e revisão por pares.", "Estudo de caso de retratação científica"),
                ("Responsabilidade Tecnológica", "Avaliar riscos, segurança e transparência em sistemas de engenharia.", "Debate em equipe sobre dilema ético"),
                ("Ensaio Final", "Propor diretrizes éticas para um tema de Engenharia Física.", "Ensaio argumentativo estruturado"),
            ),
            ["Conecte os casos éticos discutidos com situações reais de laboratório, patentes e dados experimentais.", "Argumentação clara e objetiva é essencial."],
            60,
        ),
        tpl(
            "eletroquimica", "Engenharia Eletroquímica", "engenharia_gestao", 4, 4,
            "Termodinâmica e cinética de processos eletroquímicos: potenciais de eletrodo, equação de Nernst, dupla camada elétrica, equação de Butler-Volmer, eletrólise industrial, corrosão e proteção, baterias, supercapacitores e células a combustível.",
            ["Condutividade iônica em eletrólitos e números de transporte", "Termodinâmica eletroquímica, ΔG e equação de Nernst", "Interface eletrodo-eletrólito e dupla camada elétrica", "Cinética de eletrodo: sobrepotencial, Tafel e Butler-Volmer", "Corrosão eletroquímica, diagramas de Pourbaix e proteção catódica", "Eletrodeposição, galvanoplastia e eletrólise industrial", "Baterias (íons de lítio, chumbo-ácido) e supercapacitores", "Células a combustível e geração de hidrogênio verde"],
            [book("Electrochemical Methods: Fundamentals and Applications", "Allen J. Bard & Larry R. Faulkner", "3ª ed.", "Wiley", "Bíblia da Eletroquímica", "Referência completa de termodinâmica, cinética e técnicas voltamétricas."), book("Eletroquímica: Princípios e Aplicações", "Edson A. Ticianelli & Ernesto R. Gonzalez", "2ª ed.", "EdUSP", "Referência Brasileira", "Texto claro em português muito adotado em engenharias.")], [B_ATKINS],
            {"theoryPct": 35, "exercisesPct": 40, "labProjectPct": 25},
            make_phases(
                ("Termodinâmica e Nernst", "Calcular potenciais de célula sob condições não-padrão.", "12 problemas de pilhas e concentração"),
                ("Cinética e Butler-Volmer", "Interpretar curvas de polarização e gráficos de Tafel.", "Ajustar parâmetro α e corrente de troca j₀"),
                ("Corrosão e Pourbaix", "Ler diagramas de Pourbaix para prever regiões de passivação/corrosão.", "Relatório prático de célula eletroquímica"),
                ("Dispositivos de Armazenamento", "Comparar eficiência e degradação em baterias e eletrolisadores.", "Seminário de aplicação em energia limpa"),
            ),
            ["Domine a diferença entre controle cinético (Butler-Volmer) e controle difusional.", "Excelente ponte entre Química Geral, Termodinâmica e Materiais para energia."],
            90,
        ),
        tpl(
            "eletronica_potencia", "Eletrônica de Potência", "eletronica_controle", 4, 5,
            "Chaves semicondutoras de potência (diodos rápidos, SCR, MOSFET, IGBT), retificadores controlados e não-controlados, conversores CC-CC (Buck, Boost, Buck-Boost), inversores CC-CA (PWM), acionamento de motores e filtragem harmônica.",
            ["Dispositivos semicondutores de potência e perdas de chaveamento", "Retificadores monofásicos e trifásicos a diodos e tiristores (SCR)", "Conversores CC-CC não isolados: Buck, Boost e Buck-Boost", "Conversores CC-CC isolados (Flyback, Forward) e transformadores de alta frequência", "Inversores de tensão monofásicos e trifásicos com modulação PWM", "Distorção harmônica total (THD) e filtros LC", "Dissipação térmica e dimensionamento de dissipadores", "Aplicações em fontes chaveadas, inversores solares e acionamentos"],
            [book("Eletrônica de Potência", "Muhammad H. Rashid", "4ª ed.", "Pearson", "Referência Principal", "Cobre retificadores, conversores CC-CC e inversores com muitos exemplos."), book("Power Electronics: Converters, Applications, and Design", "Ned Mohan, Tore M. Undeland & William P. Robbins", "3ª ed.", "Wiley", "Projeto & Controle", "Excelente clareza para análise de formas de onda em regime permanente.")], [B_BOYLESTAD],
            {"theoryPct": 35, "exercisesPct": 40, "labProjectPct": 25},
            make_phases(
                ("Chaves e Retificadores", "Traçar formas de onda de tensão/corrente no indutor e na carga.", "Simular retificador controlado no LTspice"),
                ("Conversores CC-CC (Buck/Boost)", "Aplicar balanço volt-segundo no indutor para obter razão cíclica D.", "Dimensionar L e C para ripple especificado"),
                ("Inversores e Modulação PWM", "Analisar espectro harmônico de onda quadrada vs SPWM.", "Simular inversor ponte completa PWM"),
                ("Projeto de Conversor Aplicado", "Dimensionar conversor para painel solar ou fonte regulada.", "Relatório com simulação e cálculo térmico"),
            ),
            ["O segredo dos conversores CC-CC é o balanço volt-segundo no indutor em regime permanente (⟨v_L⟩ = 0).", "Simule sempre no LTspice/PSIM antes de montar em bancada."],
            90,
        ),
        tpl(
            "pds", "Processamento Digital de Sinais", "eletronica_controle", 4, 5,
            "Sinais e sistemas em tempo discreto, amostragem e reconstrução (Nyquist-Shannon), Transformada Z, Transformada Discreta de Fourier (DFT/FFT), resposta em frequência de sistemas LTI discretos e projeto de filtros digitais FIR e IIR.",
            ["Sinais discretos, convolução linear/circular e sistemas LTI", "Teorema da amostragem de Nyquist, quantização e aliasing", "Transformada Z, região de convergência (ROC) e função de transferência H(z)", "Análise espectral com DFT e algoritmo FFT", "Janelamento espectral (Hamming, Hann, Blackman) e vazamento", "Projeto de filtros FIR por janelamento e método equiripple", "Projeto de filtros IIR (Butterworth, Chebyshev via transformada bilinear)", "Implementação em tempo real em Python/DSP e análise de sinais físicos"],
            [book("Processamento em Tempo Discreto de Sinais", "Alan V. Oppenheim & Ronald W. Schafer", "3ª ed.", "Pearson", "Bíblia de PDS", "Referência clássica e rigorosa para Transformada Z, DFT e filtros."), book("Digital Signal Processing", "John G. Proakis & Dimitris G. Manolakis", "4ª ed.", "Pearson", "Aplicações", "Ótima cobertura de projeto de filtros FIR/IIR e análise espectral.")], [B_ARFKEN],
            {"theoryPct": 35, "exercisesPct": 40, "labProjectPct": 25},
            make_phases(
                ("Sinais Discretos e Amostragem", "Dominar convolução discreta e evitar aliasing na aquisição.", "Script Python ilustrando subamostragem e aliasing"),
                ("Transformada Z e Polos/Zeros", "Relacionar polos dentro do círculo unitário com estabilidade.", "Plotar diagrama polo-zero e resposta em frequência"),
                ("DFT, FFT e Análise Espectral", "Usar FFT com janelamento para extrair frequências de sinais ruidosos.", "Analisar espectro de áudio ou vibração real"),
                ("Projeto de Filtros FIR/IIR", "Projetar filtro passa-faixa digital para limpar sinal de sensor.", "Projeto integrado com scipy.signal"),
            ),
            ["Visualize o plano-Z no círculo unitário |z|=1: é o equivalente do eixo jω do plano-s.", "Use scipy.signal e NumPy para validar cada filtro que você calcular à mão."],
            90,
        ),
        tpl(
            "processos_fab", "Processos de Fabricação e Manufatura", "engenharia_gestao", 3, 4,
            "Fundamentos dos processos industriais de fabricação mecânica e tecnológica: fundição, conformação plástica, usinagem convencional e CNC, soldagem e união de materiais, metalurgia do pó, manufatura aditiva (impressão 3D) e metrologia dimensional.",
            ["Classificação dos processos de fabricação e seleção de rota produtiva", "Fundição de metais e solidificação em moldes", "Conformação mecânica: laminação, forjamento, extrusão e estampagem", "Usinagem: torneamento, fresamento, furação e geometria de corte", "Comando Numérico Computadorizado (CNC) e integração CAD/CAM", "Processos de soldagem e brasagem; zona termicamente afetada", "Metalurgia do pó, sinterização e processamento de polímeros", "Manufatura aditiva (FDM, SLA, SLS) e controle dimensional"],
            [book("Fundamentos da Manufatura Moderna", "Mikell P. Groover", "5ª ed.", "LTC", "Referência Principal", "Cobre todos os processos de fabricação mecânica, polímeros e automação."), book("Tecnologia Mecânica (Vols. 1–3)", "Vicente Chiaverini", "2ª ed.", "McGraw-Hill", "Clássico Nacional", "Texto clássico brasileiro sobre metalurgia, usinagem e conformação.")], [B_CALLISTER],
            {"theoryPct": 35, "exercisesPct": 25, "labProjectPct": 40},
            make_phases(
                ("Fundição e Conformação", "Relacionar parâmetros de solidificação e deformação à microestrutura.", "Estudo comparativo de peças fundidas vs forjadas"),
                ("Usinagem e CNC", "Calcular velocidade de corte, avanço e tempo de usinagem.", "Roteiro de fabricação de peça em torno/fresa"),
                ("Soldagem e Polímeros", "Entender defeitos térmicos em juntas soldadas e injeção de plásticos.", "Relatório técnico de seleção de processo"),
                ("Manufatura Aditiva e Prototipagem", "Preparar arquivo STL/CAD e otimizar orientação de impressão 3D.", "Prototipar suporte ou peça instrumental"),
            ),
            ["Sempre projete suas peças no CAD já pensando em como elas serão fabricadas (DFM — Design for Manufacturing).", "Conecta Ciência dos Materiais diretamente com prototipagem real de equipamentos."],
            90,
        ),
        tpl(
            "info_quantica", "Tecnologias e Informação Quântica", "fisica_avancada", 5, 5,
            "Fundamentos da computação e informação quântica: qubits, esfera de Bloch, portas lógicas quânticas, emaranhamento e desigualdades de Bell, teletransporte, algoritmos quânticos (Deutsch-Jozsa, QFT, Shor, Grover), correção de erros e plataformas físicas (supercondutores, íons aprisionados, fotônica).",
            ["Qubits, superposição e visualização na esfera de Bloch", "Portas de 1 e 2 qubits (Pauli, Hadamard, CNOT) e universalidade", "Emaranhamento, estados de Bell e teorema da não-clonagem", "Teletransporte quântico e codificação superdensa", "Algoritmos de Deutsch-Jozsa, Bernstein-Vazirani e Simon", "Transformada Quântica de Fourier e algoritmo de fatoração de Shor", "Busca quântica de Grover e vantagem quadrática", "Noções de correção de erros quânticos e hardware físico (qubits)"],
            [book("Quantum Computation and Quantum Information", "Michael A. Nielsen & Isaac L. Chuang", "10th Anniv. Ed.", "Cambridge", "Bíblia da Computação Quântica", "Referência definitiva para circuitos, algoritmos e informação quântica."), B_SAKURAI], [B_GRIFFITHS_QM],
            {"theoryPct": 45, "exercisesPct": 35, "labProjectPct": 20},
            make_phases(
                ("Qubits, Esfera de Bloch e Portas", "Representar estados puros/mistos e multiplicar portas unitárias 2×2 e 4×4.", "Simular circuito de Bell no Qiskit/Python"),
                ("Emaranhamento e Protocolos", "Demonstrar teletransporte quântico passo a passo.", "Implementar protocolo de teletransporte em simulador"),
                ("Algoritmos Quânticos Clássicos", "Entender interferência construtiva em Deutsch-Jozsa e Grover.", "Simular busca de Grover para 3–4 qubits"),
                ("Hardware e Tecnologias Quânticas", "Comparar qubits supercondutores, íons e fotônicos (coerência T1/T2).", "Seminário de fronteira em tecnologia quântica"),
            ),
            ["Use Álgebra Linear (produto tensorial ⊗) com fluência — circuitos quânticos são matrizes unitárias!", "Teste seus circuitos gratuitamente no Qiskit (Python) para ver as probabilidades de medição."],
            120,
        ),
        tpl(
            "quimica_analitica_fq", "Físico-Química e Química Analítica", "engenharia_gestao", 4, 4,
            "Termodinâmica química avançada, equilíbrio de fases, soluções eletrolíticas e não-eletrolíticas, cinética química experimental, métodos analíticos clássicos (volumetria, gravimetria) e instrumentais (espectrofotometria, potenciometria, cromatografia).",
            ["Gases reais, fugacidade, potencial químico e soluções ideais/reais", "Equilíbrio de fases em sistemas multicomponentes e propriedades coligativas", "Cinética química: leis de velocidade, mecanismos e estado estacionário", "Amostragem, tratamento analítico de dados e calibração", "Equilíbrios ácido-base, precipitação e complexação em solução", "Titulometria volumétrica e análise gravimétrica", "Métodos eletroanalíticos (potenciometria, pHmetria, condutometria)", "Espectrofotometria UV-Vis (Lei de Beer-Lambert) e cromatografia"],
            [book("Físico-Química (Vols. 1 e 2)", "Peter Atkins & Julio de Paula", "10ª ed.", "LTC", "Referência Principal", "Padrão clássico para termodinâmica química, fases e cinética."), book("Fundamentos de Química Analítica", "Douglas A. Skoog et al.", "9ª ed.", "Cengage", "Química Analítica", "Excelente cobertura de erros analíticos, equilíbrios e instrumentação.")], [B_BROWN_CHEM],
            {"theoryPct": 35, "exercisesPct": 40, "labProjectPct": 25},
            make_phases(
                ("Equilíbrio Químico e Fases", "Aplicar potencial químico e atividade em misturas reais.", "Lista de pressão de vapor e diagramas T-x"),
                ("Cinética e Mecanismos", "Determinar ordem de reação e energia de ativação (Arrhenius).", "Ajustar dados cinéticos em Python"),
                ("Análise Clássica e Calibração", "Construir curvas de titulação e calcular desvios analíticos.", "Curva de calibração e limite de detecção (LOD)"),
                ("Instrumentação Analítica", "Aplicar Lei de Beer-Lambert e princípios eletroanalíticos.", "Relatório experimental de quantificação"),
            ),
            ["Preste atenção às unidades de atividade, molaridade e constantes dos gases.", "Curvas de calibração com análise de regressão são idênticas às de Física Experimental."],
            90,
        ),
        tpl(
            "libras", "LIBRAS — Língua Brasileira de Sinais", "engenharia_gestao", 1, 3,
            "Fundamentos históricos, culturais e linguísticos da Língua Brasileira de Sinais (LIBRAS), parâmetros fonológicos, vocabulário básico e acadêmico, expressão facial/corporal e comunicação inclusiva com a comunidade surda em ambientes educacionais e profissionais.",
            ["Cultura surda, identidade e legislação brasileira (Lei 10.436/2002)", "Parâmetros da LIBRAS: configuração de mão, ponto de articulação, movimento", "Datilologia (alfabeto manual) e números", "Vocabulário cotidiano, universitário e termos científicos/técnicos", "Estrutura gramatical espacial e expressões não-manuais", "Prática de diálogos, interpretação básica e acessibilidade em projetos"],
            [book("Língua Brasileira de Sinais: Estudos Linguísticos", "Ronice Müller de Quadros & Lodenir Becker Karnopp", "1ª ed.", "Artmed", "Linguística da LIBRAS", "Referência fundamental sobre gramática e estrutura espacial da LIBRAS."), book("Dicionário Enciclopédico Ilustrado Trilíngue da LIBRAS", "Fernando César Capovilla et al.", "3ª ed.", "EdUSP", "Dicionário", "Excelente consulta de sinais e configurações de mão.")], [B_ECO],
            {"theoryPct": 30, "exercisesPct": 30, "labProjectPct": 40},
            make_phases(
                ("Cultura Surda e Parâmetros", "Dominar datilologia e os 5 parâmetros básicos de sinalização.", "Praticar soletração e cumprimentos diariamente"),
                ("Vocabulário Acadêmico e Diálogos", "Construir frases simples respeitando a sintaxe espacial da LIBRAS.", "Diálogo curto gravado ou em dupla"),
                ("Expressões Não-Manuais", "Integrar expressão facial para perguntas, negação e intensidade.", "Leitura e sinalização de pequeno texto"),
                ("Acessibilidade em Engenharia", "Propor recursos inclusivos em projetos científicos e de extensão.", "Apresentação final sinalizada"),
            ),
            ["Pratique 15 minutos por dia diante do espelho ou com colegas — coordenação visual-espacial vem com prática frequente.", "Excelente complemento para projetos de extensão e tecnologia assistiva."],
            60,
        ),
        tpl(
            "quadro_optativa_slot", "Componente Optativo (Quadro de Optativas)", "materiais_optica", 4, 4,
            "Espaço reservado na matriz curricular para cursar disciplinas eletivas pertencentes ao Quadro de Optativas correspondente. Clique na aba 'Disciplinas do Quadro' para explorar todas as opções oficiais, verificar pré-requisitos e escolher sua trilha.",
            ["Consultar os Quadros de Optativas oficiais da matriz curricular", "Verificar pré-requisitos e correquisitos das opções disponíveis", "Alinhar a escolha da optativa à ênfase ou linha de pesquisa (IC/TCC)", "Conferir carga horária teórica e prática do componente", "Registrar a disciplina escolhida no seu horário semanal", "Acompanhar créditos optativos integralizados"],
            [book("Projeto Pedagógico do Curso (PPC) — Matriz Curricular", "Coordenação de Engenharia Física", "Vigente", "Universidade", "Documento Oficial", "Consulte a lista completa de disciplinas optativas ofertadas por semestre."), B_CALLISTER], [B_HECHT],
            {"theoryPct": 35, "exercisesPct": 35, "labProjectPct": 30},
            make_phases(
                ("Explorar Opções do Quadro", "Abrir o Quadro correspondente e filtrar as opções com pré-requisitos cumpridos.", "Listar 2 ou 3 opções favoritas"),
                ("Conferir Oferta e Horários", "Checar horários disponíveis no semestre e compatibilidade na agenda.", "Vincular disciplina escolhida ao horário"),
                ("Cursar e Acompanhar Ementa", "Seguir os tópicos e bibliografia específicos da optativa escolhida.", "Concluir avaliações intermediárias"),
                ("Integralizar Créditos do Quadro", "Registrar nota final e marcar o componente como concluído.", "Créditos optativos validados"),
            ),
            ["Clique na aba 'Disciplinas do Quadro' ao lado para ver todas as disciplinas oficiais disponíveis neste bloco.", "Use os Quadros III, IV e V para direcionar seu perfil para Materiais, Fotônica, Instrumentação ou Informação Quântica."],
            90,
        ),
    ]
    return {
        "version": "1.0.0",
        "axes": AXES,
        "templates": {t["id"]: t for t in templates},
    }


def sub(
    code,
    name,
    period,
    credits,
    hours,
    template_id,
    stype="Obrigatória",
    prereqs=None,
    coreqs=None,
    sid=None,
    custom_summary=None,
    elective_group_id=None,
    hours_theory=None,
    hours_practice=None,
    hours_internship=None,
    hours_extension=None,
):
    if sid is None:
        sid = code.lower().replace(" ", "_").replace("-", "_").replace(".", "_")
    item = {
        "id": sid,
        "code": code,
        "name": name,
        "period": period,
        "credits": credits,
        "hours": hours,
        "type": stype,
        "templateId": template_id,
        "prereqs": prereqs or [],
    }
    if coreqs:
        item["coreqs"] = coreqs
    if custom_summary:
        item["customSummary"] = custom_summary
    if elective_group_id:
        item["electiveGroupId"] = elective_group_id
    if hours_theory is not None:
        item["hoursTheory"] = hours_theory
    if hours_practice is not None:
        item["hoursPractice"] = hours_practice
    if hours_internship is not None:
        item["hoursInternship"] = hours_internship
    if hours_extension is not None:
        item["hoursExtension"] = hours_extension
    return item


def elec(
    sid,
    code,
    name,
    group_id,
    credits,
    hours,
    template_id,
    prereqs=None,
    coreqs=None,
    hours_theory=None,
    hours_practice=None,
    offered_by="Próprio Curso (Engenharia Física)",
    custom_summary=None,
):
    item = {
        "id": sid,
        "code": code,
        "name": name,
        "groupId": group_id,
        "credits": credits,
        "hours": hours,
        "hoursTheory": hours_theory if hours_theory is not None else hours,
        "hoursPractice": hours_practice if hours_practice is not None else 0,
        "offeredBy": offered_by,
        "type": f"Optativa ({group_id.replace('_', ' ').title()})",
        "templateId": template_id,
        "prereqs": prereqs or [],
        "coreqs": coreqs or [],
    }
    if custom_summary:
        item["customSummary"] = custom_summary
    return item


def build_standard_curriculum(prefix, custom_map=None, extra_emphasis=None):
    """
    Constructs a realistic 10-period (~46 subjects, ~3600-3900h) Engenharia Física
    curriculum tailored with university-specific codes, names, emphases and strict DAG prereqs.
    """
    cm = custom_map or {}

    def nm(key, default_name):
        return cm.get(key, {}).get("name", default_name)

    def cd(key, default_code):
        return cm.get(key, {}).get("code", f"{prefix}{default_code}")

    def sm(key):
        return cm.get(key, {}).get("summary")

    subjects = [
        # Periodo 1
        sub(cd("c1", "101"), nm("c1", "Cálculo Diferencial e Integral I"), 1, 6, 90, "calc_1", sid="c1", custom_summary=sm("c1")),
        sub(cd("gaal", "102"), nm("gaal", "Geometria Analítica e Álgebra Linear"), 1, 4, 60, "gaal", sid="gaal", custom_summary=sm("gaal")),
        sub(cd("f1", "103"), nm("f1", "Física I (Mecânica)"), 1, 4, 60, "fis_1", sid="f1", custom_summary=sm("f1")),
        sub(cd("fe1", "104"), nm("fe1", "Física Experimental I"), 1, 2, 30, "fis_exp_1", sid="fe1", custom_summary=sm("fe1")),
        sub(cd("qui", "105"), nm("qui", "Química Geral e Tecnológica"), 1, 4, 60, "quimica", sid="qui", custom_summary=sm("qui")),
        sub(cd("ief", "106"), nm("ief", "Introdução à Engenharia Física"), 1, 2, 30, "intro_engfis", sid="ief", custom_summary=sm("ief")),

        # Periodo 2
        sub(cd("c2", "201"), nm("c2", "Cálculo Diferencial e Integral II"), 2, 6, 90, "calc_2", prereqs=["c1"], sid="c2", custom_summary=sm("c2")),
        sub(cd("f2", "202"), nm("f2", "Física II (Fluidos, Oscilações e Termodinâmica)"), 2, 4, 60, "fis_2", prereqs=["c1", "f1"], sid="f2", custom_summary=sm("f2")),
        sub(cd("fe2", "203"), nm("fe2", "Física Experimental II"), 2, 2, 30, "fis_exp_2", prereqs=["fe1", "f1"], sid="fe2", custom_summary=sm("fe2")),
        sub(cd("prog", "204"), nm("prog", "Algoritmos e Programação Científica"), 2, 4, 60, "prog_1", sid="prog", custom_summary=sm("prog")),
        sub(cd("cad", "205"), nm("cad", "Desenho Técnico e CAD"), 2, 3, 45, "cad_tec", sid="cad", custom_summary=sm("cad")),
        sub(cd("met", "206"), nm("met", "Metodologia Científica e Expressão Técnica"), 2, 2, 30, "metodologia", sid="met", custom_summary=sm("met")),

        # Periodo 3
        sub(cd("c3", "301"), nm("c3", "Cálculo Vetorial e Integrais Múltiplas"), 3, 6, 90, "calc_3", prereqs=["c2", "gaal"], sid="c3", custom_summary=sm("c3")),
        sub(cd("edo", "302"), nm("edo", "Equações Diferenciais Ordinárias"), 3, 4, 60, "edo", prereqs=["c2", "gaal"], sid="edo", custom_summary=sm("edo")),
        sub(cd("f3", "303"), nm("f3", "Física III (Eletromagnetismo)"), 3, 4, 60, "fis_3", prereqs=["c2", "f1"], sid="f3", custom_summary=sm("f3")),
        sub(cd("fe3", "304"), nm("fe3", "Física Experimental III"), 3, 2, 30, "fis_exp_3", prereqs=["fe2", "f2"], sid="fe3", custom_summary=sm("fe3")),
        sub(cd("ed", "305"), nm("ed", "Estruturas de Dados e Algoritmos"), 3, 4, 60, "ed_alg", prereqs=["prog"], sid="ed", custom_summary=sm("ed")),
        sub(cd("cts", "306"), nm("cts", "Ciência, Tecnologia, Sociedade e Sustentabilidade"), 3, 2, 30, "humanidades", sid="cts", custom_summary=sm("cts")),

        # Periodo 4
        sub(cd("f4", "401"), nm("f4", "Física IV (Óptica e Física Moderna)"), 4, 4, 60, "fis_4", prereqs=["f2", "f3"], sid="f4", custom_summary=sm("f4")),
        sub(cd("fe4", "402"), nm("fe4", "Física Experimental IV"), 4, 2, 30, "fis_exp_4", prereqs=["fe3", "f3"], sid="fe4", custom_summary=sm("fe4")),
        sub(cd("prob", "403"), nm("prob", "Probabilidade e Estatística Aplicada"), 4, 4, 60, "prob_est", prereqs=["c2"], sid="prob", custom_summary=sm("prob")),
        sub(cd("cnum", "404"), nm("cnum", "Cálculo Numérico e Métodos Computacionais"), 4, 4, 60, "calc_num", prereqs=["c2", "prog"], sid="cnum", custom_summary=sm("cnum")),
        sub(cd("msol", "405"), nm("msol", "Mecânica dos Sólidos e Resistência dos Materiais"), 4, 4, 60, "mec_solidos", prereqs=["f1", "c2"], sid="msol", custom_summary=sm("msol")),
        sub(cd("cmat", "406"), nm("cmat", "Ciência e Engenharia dos Materiais"), 4, 4, 60, "ciencia_mat", prereqs=["qui", "f2"], sid="cmat", custom_summary=sm("cmat")),

        # Periodo 5
        sub(cd("fmat", "501"), nm("fmat", "Física Matemática"), 5, 6, 90, "fis_mat", prereqs=["c3", "edo"], sid="fmat", custom_summary=sm("fmat")),
        sub(cd("fmod", "502"), nm("fmod", "Física Moderna"), 5, 4, 60, "fis_mod", prereqs=["f4", "edo"], sid="fmod", custom_summary=sm("fmod")),
        sub(cd("circ", "503"), nm("circ", "Circuitos Elétricos"), 5, 4, 60, "circuitos", prereqs=["f3", "edo"], sid="circ", custom_summary=sm("circ")),
        sub(cd("ftrans", "504"), nm("ftrans", "Fenômenos de Transporte e Fluidos"), 5, 4, 60, "fen_transp", prereqs=["c3", "f2"], sid="ftrans", custom_summary=sm("ftrans")),
        sub(cd("fcomp", "505"), nm("fcomp", "Física Computacional e Simulação"), 5, 4, 60, "fis_comp", prereqs=["cnum", "edo"], sid="fcomp", custom_summary=sm("fcomp")),

        # Periodo 6
        sub(cd("mc", "601"), nm("mc", "Mecânica Clássica Avançada"), 6, 4, 60, "mec_classica", prereqs=["c3", "edo", "f1"], sid="mc", custom_summary=sm("mc")),
        sub(cd("termo", "602"), nm("termo", "Termodinâmica Avançada"), 6, 4, 60, "termodinamica", prereqs=["c3", "f2"], sid="termo", custom_summary=sm("termo")),
        sub(cd("em", "603"), nm("em", "Eletromagnetismo Avançado"), 6, 4, 60, "eletromag", prereqs=["f3", "fmat"], sid="em", custom_summary=sm("em")),
        sub(cd("ele1", "604"), nm("ele1", "Eletrônica Analógica e Dispositivos"), 6, 4, 60, "eletronica_1", prereqs=["circ", "fe3"], sid="ele1", custom_summary=sm("ele1")),
        sub(cd("edig", "605"), nm("edig", "Eletrônica Digital e Microprocessadores"), 6, 4, 60, "eletronica_dig", prereqs=["circ", "prog"], sid="edig", custom_summary=sm("edig")),
        sub(cd("pief1", "606"), nm("pief1", "Projeto Integrador em Engenharia Física I"), 6, 4, 60, "pief", prereqs=["fe4", "circ"], sid="pief1", custom_summary=sm("pief1")),

        # Periodo 7
        sub(cd("mq", "701"), nm("mq", "Mecânica Quântica"), 7, 6, 90, "mec_quantica", prereqs=["fmod", "fmat"], sid="mq", custom_summary=sm("mq")),
        sub(cd("fest", "702"), nm("fest", "Física Estatística"), 7, 4, 60, "fis_est", prereqs=["termo", "prob"], sid="fest", custom_summary=sm("fest")),
        sub(cd("ctrl", "703"), nm("ctrl", "Controle e Automação de Sistemas"), 7, 4, 60, "controle", prereqs=["edo", "circ"], sid="ctrl", custom_summary=sm("ctrl")),
        sub(cd("inst", "704"), nm("inst", "Instrumentação Científica e Sensores"), 7, 4, 60, "instrumentacao", prereqs=["ele1", "edig"], sid="inst", custom_summary=sm("inst")),
        sub(cd("caract", "705"), nm("caract", "Caracterização de Materiais"), 7, 4, 60, "caract_mat", prereqs=["cmat", "f4"], sid="caract", custom_summary=sm("caract")),

        # Periodo 8
        sub(cd("esol", "801"), nm("esol", "Física do Estado Sólido"), 8, 4, 60, "estado_solido", prereqs=["mq", "fest"], sid="esol", custom_summary=sm("esol")),
        sub(cd("optav", "802"), nm("optav", "Óptica Avançada, Lasers e Fotônica"), 8, 4, 60, "optica_av", prereqs=["em", "f4"], sid="optav", custom_summary=sm("optav")),
        sub(cd("etec", "803"), nm("etec", "Eletrotécnica e Máquinas Elétricas"), 8, 4, 60, "eletrotecnica", prereqs=["circ", "f3"], sid="etec", custom_summary=sm("etec")),
        sub(cd("pief2", "804"), nm("pief2", "Projeto Integrador em Engenharia Física II"), 8, 4, 60, "pief", prereqs=["pief1", "inst", "ctrl"], sid="pief2", custom_summary=sm("pief2")),
        sub(cd("gest", "805"), nm("gest", "Gestão de Projetos, Economia e Empreendedorismo"), 8, 4, 60, "gestao_empreend", prereqs=["prob"], sid="gest", custom_summary=sm("gest")),

        # Periodo 9
        sub(cd("semi", "901"), nm("semi", "Física de Semicondutores e Nanotecnologia"), 9, 4, 60, "nano_semi", prereqs=["esol", "ele1"], sid="semi", custom_summary=sm("semi")),
        sub(cd("nuc", "902"), nm("nuc", "Física Nuclear e das Radiações"), 9, 4, 60, "fis_nuclear", prereqs=["mq"], sid="nuc", custom_summary=sm("nuc")),
        sub(cd("ext", "903"), nm("ext", "Atividades Extensionistas em Engenharia Física"), 9, 6, 120, "extensao", prereqs=["pief1"], sid="ext", custom_summary=sm("ext")),
        sub(cd("opt1", "904"), nm("opt1", "Optativa de Ênfase I"), 9, 4, 60, "optativa_av", stype="Optativa", prereqs=["esol"], sid="opt1", custom_summary=sm("opt1")),
        sub(cd("tcc1", "905"), nm("tcc1", "Projeto de Trabalho de Conclusão de Curso (TCC I)"), 9, 4, 60, "tcc", prereqs=["pief2", "met"], sid="tcc1", custom_summary=sm("tcc1")),

        # Periodo 10
        sub(cd("est", "1001"), nm("est", "Estágio Curricular Supervisionado"), 10, 12, 240, "estagio", prereqs=["pief2"], sid="est", custom_summary=sm("est")),
        sub(cd("opt2", "1002"), nm("opt2", "Optativa de Ênfase II"), 10, 4, 60, "optativa_av", stype="Optativa", prereqs=["optav"], sid="opt2", custom_summary=sm("opt2")),
        sub(cd("tcc2", "1003"), nm("tcc2", "Trabalho de Conclusão de Curso (TCC II)"), 10, 8, 120, "tcc", prereqs=["tcc1"], sid="tcc2", custom_summary=sm("tcc2")),
    ]

    if extra_emphasis:
        subjects.extend(extra_emphasis)

    return subjects


def build_unila_curriculum():
    """Matriz curricular oficial completa da Engenharia Física — UNILA (ILACVN)."""
    return [
        # 1º Semestre (28 créditos / 476 h-a)
        sub("EFS-101", "Fundamentos de América Latina I", 1, 4, 68, "integracao_latam", sid="fal1", hours_theory=68, hours_practice=0),
        sub("EFS-102", "Português/Espanhol Adicional Básico", 1, 6, 102, "idiomas_adicional", sid="pe_bas", hours_theory=102, hours_practice=0),
        sub("EFS-103", "Introdução à Engenharia Física", 1, 2, 34, "intro_engfis", sid="ief", hours_theory=34, hours_practice=0),
        sub("EFS-104", "Geometria Analítica e Álgebra Linear", 1, 4, 68, "gaal", sid="gaal", hours_theory=68, hours_practice=0),
        sub("EFS-105", "Cálculo I", 1, 6, 102, "calc_1", sid="c1", hours_theory=102, hours_practice=0),
        sub("EFS-106", "Física Geral I", 1, 4, 68, "fis_1", sid="fg1", hours_theory=68, hours_practice=0),
        sub("EFS-107", "Laboratório de Física Geral I", 1, 2, 34, "fis_exp_1", coreqs=["fg1"], sid="lfg1", hours_theory=0, hours_practice=34),

        # 2º Semestre (28 créditos / 476 h-a)
        sub("EFS-201", "Fundamentos de América Latina II", 2, 4, 68, "integracao_latam", sid="fal2", hours_theory=68, hours_practice=0),
        sub("EFS-202", "Introdução ao Pensamento Científico", 2, 4, 68, "metodologia", sid="ipc", hours_theory=68, hours_practice=0),
        sub("EFS-203", "Português/Espanhol Adicional Intermediário I", 2, 6, 102, "idiomas_adicional", prereqs=["pe_bas"], sid="pe_int1", hours_theory=102, hours_practice=0),
        sub("EFS-204", "Empreendedorismo", 2, 2, 34, "gestao_empreend", sid="emp", hours_theory=34, hours_practice=0),
        sub("EFS-205", "Cálculo II", 2, 6, 102, "calc_2", prereqs=["c1"], sid="c2", hours_theory=102, hours_practice=0),
        sub("EFS-206", "Física Geral II", 2, 4, 68, "fis_2", prereqs=["fg1", "c1"], sid="fg2", hours_theory=68, hours_practice=0),
        sub("EFS-207", "Laboratório de Física Geral II", 2, 2, 34, "fis_exp_2", coreqs=["fg2"], sid="lfg2", hours_theory=0, hours_practice=34),

        # 3º Semestre (28 créditos / 476 h-a)
        sub("EFS-301", "Fundamentos de América Latina III", 3, 2, 34, "integracao_latam", prereqs=["fal1", "fal2"], sid="fal3", hours_theory=34, hours_practice=0),
        sub("EFS-302", "Ética e Ciência", 3, 4, 68, "etica_ciencia", sid="etica", hours_theory=68, hours_practice=0),
        sub("EFS-303", "Probabilidade e Estatística", 3, 4, 68, "prob_est", prereqs=["c1"], sid="prob", hours_theory=68, hours_practice=0),
        sub("EFS-304", "Cálculo III", 3, 6, 102, "calc_3", prereqs=["c2", "gaal"], sid="c3", hours_theory=102, hours_practice=0),
        sub("EFS-305", "Física Geral III", 3, 4, 68, "fis_3", prereqs=["fg2", "c2"], sid="fg3", hours_theory=68, hours_practice=0),
        sub("EFS-306", "Laboratório de Física Geral III", 3, 2, 34, "fis_exp_3", coreqs=["fg3"], sid="lfg3", hours_theory=0, hours_practice=34),
        sub("EFS-307", "Química Geral", 3, 4, 68, "quimica", sid="qg", hours_theory=68, hours_practice=0),
        sub("EFS-308", "Química Geral Experimental", 3, 2, 34, "quimica", coreqs=["qg"], sid="qge", hours_theory=0, hours_practice=34),

        # 4º Semestre (28 créditos / 476 h-a)
        sub("EFS-401", "Programação de Computadores", 4, 4, 68, "prog_1", sid="prog", hours_theory=17, hours_practice=51),
        sub("EFS-402", "Cálculo Numérico", 4, 4, 68, "calc_num", prereqs=["c3"], sid="cnum", hours_theory=34, hours_practice=34),
        sub("EFS-403", "Física Geral IV", 4, 4, 68, "fis_4", prereqs=["fg3"], sid="fg4", hours_theory=68, hours_practice=0),
        sub("EFS-404", "Laboratório de Física Geral IV", 4, 2, 34, "fis_exp_4", coreqs=["fg4"], sid="lfg4", hours_theory=0, hours_practice=34),
        sub("EFS-405", "Desenho Técnico", 4, 4, 68, "cad_tec", sid="des", hours_theory=0, hours_practice=68),
        sub("EFS-406", "Ciência do Ambiente", 4, 2, 34, "humanidades", prereqs=["qg"], sid="camb", hours_theory=34, hours_practice=0),
        sub("EFS-407", "Mecânica Clássica I", 4, 4, 68, "mec_classica", prereqs=["fg2", "c2"], sid="mc1", hours_theory=68, hours_practice=0),
        sub("EFS-408", "Física Matemática I", 4, 4, 68, "fis_mat", prereqs=["c3"], sid="fmat1", hours_theory=68, hours_practice=0),

        # 5º Semestre (28 créditos / 476 h-a)
        sub("EFS-501", "Fundamentos de Termodinâmica", 5, 4, 68, "termodinamica", prereqs=["fg2"], sid="termo", hours_theory=68, hours_practice=0),
        sub("EFS-502", "Métodos Numéricos e Computacionais em Engenharia Física I", 5, 4, 68, "fis_comp", prereqs=["prog", "cnum"], sid="mnc1", hours_theory=34, hours_practice=34),
        sub("EFS-503", "Circuitos Elétricos", 5, 4, 68, "circuitos", prereqs=["fg3"], sid="circ", hours_theory=68, hours_practice=0),
        sub("EFS-504", "Física Moderna", 5, 4, 68, "fis_mod", prereqs=["fg4", "mc1", "fmat1"], sid="fmod", hours_theory=68, hours_practice=0),
        sub("EFS-505", "Laboratório de Física Moderna", 5, 2, 34, "fis_exp_4", coreqs=["fmod"], sid="lfmod", hours_theory=0, hours_practice=34),
        sub("EFS-506", "Eletromagnetismo", 5, 6, 102, "eletromag", prereqs=["fg3", "fmat1"], sid="em", hours_theory=102, hours_practice=0),
        sub("EFS-507", "Mecânica dos Fluídos", 5, 4, 68, "fen_transp", prereqs=["fg2", "c2"], sid="mflu", hours_theory=68, hours_practice=0),

        # 6º Semestre (28 créditos / 476 h-a)
        sub("EFS-601", "Eletrônica Aplicada", 6, 4, 68, "eletronica_1", prereqs=["circ"], sid="ele_ap", hours_theory=34, hours_practice=34),
        sub("EFS-602", "Fenômenos de Transporte", 6, 4, 68, "fen_transp", prereqs=["termo"], sid="ftrans", hours_theory=68, hours_practice=0),
        sub("EFS-603", "Sistemas de Controle", 6, 4, 68, "controle", prereqs=["circ"], sid="ctrl", hours_theory=51, hours_practice=17),
        sub("EFS-604", "Engenharia Eletroquímica", 6, 4, 68, "eletroquimica", prereqs=["qg", "qge"], sid="eletroq", hours_theory=34, hours_practice=34),
        sub("EFS-605", "Mecânica Quântica I", 6, 6, 102, "mec_quantica", prereqs=["fmod", "fmat1"], sid="mq1", hours_theory=102, hours_practice=0),
        sub("EFS-606", "Estado Sólido I", 6, 4, 68, "estado_solido", prereqs=["fmod", "termo"], sid="es1", hours_theory=68, hours_practice=0),
        sub("EFS-607", "Optativa Quadro 1", 6, 2, 34, "quadro_optativa_slot", stype="Optativa (Quadro 1)", sid="opt_q1", elective_group_id="quadro_1", custom_summary="Componente optativo selecionado dentre as disciplinas do Quadro 1 (Gestão, Economia, Engenharia Industrial ou LIBRAS).", hours_theory=34, hours_practice=0),

        # 7º Semestre (28 créditos / 476 h-a)
        sub("EFS-701", "Lógica Digital", 7, 4, 68, "eletronica_dig", prereqs=["circ"], sid="ldig", hours_theory=34, hours_practice=34),
        sub("EFS-702", "Eletrônica de Potência", 7, 4, 68, "eletronica_potencia", prereqs=["ele_ap"], sid="epot", hours_theory=34, hours_practice=34),
        sub("EFS-703", "Mecânica Técnica e Resistência de Materiais", 7, 4, 68, "mec_solidos", prereqs=["fg1", "c2"], sid="mtres", hours_theory=68, hours_practice=0),
        sub("EFS-704", "Desenvolvimento de Projeto", 7, 4, 68, "pief", prereqs=["ctrl"], sid="dev_proj", hours_theory=68, hours_practice=0),
        sub("EFS-705", "Física Estatística", 7, 4, 68, "fis_est", prereqs=["termo", "fmod"], sid="fest", hours_theory=68, hours_practice=0),
        sub("EFS-706", "Processamento Digital de Sinais", 7, 4, 68, "pds", prereqs=["ele_ap"], sid="pds", hours_theory=34, hours_practice=34),
        sub("EFS-707", "Optativa Quadro 2", 7, 4, 68, "quadro_optativa_slot", stype="Optativa (Quadro 2)", sid="opt_q2", elective_group_id="quadro_2", custom_summary="Componente optativo selecionado dentre as disciplinas do Quadro 2 (Instrumentação Computadorizada, Métodos Numéricos II, EDPs, Variáveis Complexas e Química).", hours_theory=68, hours_practice=0),

        # 8º Semestre (28 créditos / 476 h-a)
        sub("EFS-801", "Técnicas Avançadas em Instrumentação", 8, 6, 102, "instrumentacao", prereqs=["ele_ap", "ctrl"], sid="inst_av", hours_theory=34, hours_practice=68),
        sub("EFS-802", "Processos de Fabricação", 8, 4, 68, "processos_fab", prereqs=["dev_proj"], sid="pfab", hours_theory=34, hours_practice=34),
        sub("EFS-803", "Microestágio I", 8, 2, 34, "estagio", prereqs=["dev_proj"], sid="microest1", hours_theory=0, hours_practice=34),
        sub("EFS-804", "Optativa Quadro 3", 8, 4, 68, "quadro_optativa_slot", stype="Optativa (Quadro 3)", sid="opt_q3", elective_group_id="quadro_3", custom_summary="Componente optativo selecionado dentre as disciplinas do Quadro 3 (Física Avançada, Materiais Magnéticos/Semicondutores/Supercondutores e Ótica Moderna).", hours_theory=68, hours_practice=0),
        sub("EFS-805", "Optativa Quadro 4", 8, 8, 136, "quadro_optativa_slot", stype="Optativa (Quadro 4)", sid="opt_q4", elective_group_id="quadro_4", custom_summary="Bloco de 8 créditos (136 h-a) dentre as disciplinas aplicadas do Quadro 4 (Caracterização, Optoeletrônica, Lasers, Sensores, Automação e Microestágio II).", hours_theory=136, hours_practice=0),
        sub("EFS-806", "Optativa Quadro 5", 8, 4, 68, "quadro_optativa_slot", stype="Optativa (Quadro 5)", sid="opt_q5", elective_group_id="quadro_5", custom_summary="Componente optativo selecionado dentre as disciplinas do Quadro 5 (Informação Quântica, PBL, Otimização, Micro/Nanoeletrônica e Ciência dos Materiais).", hours_theory=68, hours_practice=0),

        # 9º Semestre (16 créditos / 272 h-a)
        sub("EFS-901", "Estágio Curricular em Engenharia Física", 9, 16, 272, "estagio", prereqs=["microest1"], sid="estagio", hours_theory=0, hours_practice=0, hours_internship=272),

        # 10º Semestre (49 créditos / 833 h-a)
        sub("EFS-1001", "Trabalho de Conclusão de Curso", 10, 8, 136, "tcc", prereqs=["estagio"], sid="tcc", hours_theory=136, hours_practice=0),
        sub("EFS-1002", "Optativa Qualquer Quadro", 10, 8, 136, "quadro_optativa_slot", stype="Optativa (Qualquer Quadro)", sid="opt_qualquer", elective_group_id="qualquer_quadro", custom_summary="8 créditos (136 h-a) em disciplinas optativas escolhidas livremente de qualquer um dos Quadros I a V.", hours_theory=136, hours_practice=0),
        sub("EFS-1003", "Atividades Acadêmicas Complementares", 10, 4, 68, "extensao", stype="Atividade Complementar", sid="aac", hours_theory=0, hours_practice=0),
        sub("EFS-1004", "Atividades Curriculares de Extensão", 10, 29, 493, "extensao", stype="Extensão Obrigatória", sid="ace", hours_theory=0, hours_practice=0, hours_extension=493),
    ]


def build_unila_elective_groups():
    """Os 5 Quadros Oficiais de Disciplinas Optativas da Engenharia Física — UNILA."""
    return [
        {
            "id": "quadro_1",
            "title": "Quadro 1",
            "subtitle": "Gestão, Economia, Engenharia Industrial e LIBRAS (inclui oferta de outros cursos)",
            "minCredits": 2,
            "subjects": [
                elec("q1_adm", "Q1-01", "Administração em Engenharia", "quadro_1", 2, 34, "gestao_empreend", hours_theory=34, hours_practice=0),
                elec("q1_engprod", "Q1-02", "Engenharia do Produto", "quadro_1", 2, 34, "gestao_empreend", hours_theory=34, hours_practice=0),
                elec("q1_contab", "Q1-03", "Contabilidade e Finanças", "quadro_1", 2, 34, "gestao_empreend", hours_theory=34, hours_practice=0),
                elec("q1_estind", "Q1-04", "Estatística Industrial e Controle de Qualidade", "quadro_1", 4, 68, "prob_est", prereqs=["prob"], hours_theory=68, hours_practice=0),
                elec("q1_engecon", "Q1-05", "Engenharia Econômica", "quadro_1", 4, 68, "gestao_empreend", prereqs=["cnum", "prob"], hours_theory=68, hours_practice=0),
                elec("q1_segtrab", "Q1-06", "Engenharia de Segurança do Trabalho", "quadro_1", 2, 34, "humanidades", hours_theory=34, hours_practice=0),
                elec("q1_orgind", "Q1-07", "Organização Industrial", "quadro_1", 2, 34, "gestao_empreend", hours_theory=34, hours_practice=0),
                elec("q1_econind", "Q1-08", "Economia Industrial", "quadro_1", 4, 68, "gestao_empreend", hours_theory=68, hours_practice=0),
                elec("q1_libras", "Q1-09", "LIBRAS", "quadro_1", 4, 68, "libras", hours_theory=68, hours_practice=0, offered_by="Outros Cursos"),
            ],
        },
        {
            "id": "quadro_2",
            "title": "Quadro 2",
            "subtitle": "Instrumentação Computadorizada, Métodos Matemáticos/Computacionais e Química",
            "minCredits": 4,
            "subjects": [
                elec("q2_dci1", "Q2-01", "Design Computadorizado de Instrumentação I", "quadro_2", 4, 68, "cad_tec", prereqs=["des"], hours_theory=68, hours_practice=0),
                elec("q2_mnc2", "Q2-02", "Métodos Numéricos e Computacionais em Engenharia Física II", "quadro_2", 4, 68, "fis_comp", prereqs=["mnc1"], hours_theory=34, hours_practice=34),
                elec("q2_edp", "Q2-03", "Introdução à Equações Diferenciais Parciais", "quadro_2", 4, 68, "fis_mat", prereqs=["c3"], hours_theory=68, hours_practice=0),
                elec("q2_varcomp", "Q2-04", "Variáveis Complexas", "quadro_2", 4, 68, "fis_mat", prereqs=["c3"], hours_theory=68, hours_practice=0),
                elec("q2_fisqui", "Q2-05", "Físico-Química", "quadro_2", 4, 68, "quimica_analitica_fq", prereqs=["qg"], hours_theory=68, hours_practice=0),
                elec("q2_quiana", "Q2-06", "Química Analítica", "quadro_2", 2, 34, "quimica_analitica_fq", prereqs=["qg"], hours_theory=34, hours_practice=0),
                elec("q2_quiana_exp", "Q2-07", "Química Analítica Experimental", "quadro_2", 2, 34, "quimica_analitica_fq", prereqs=["qg", "qge"], coreqs=["q2_quiana"], hours_theory=0, hours_practice=34),
            ],
        },
        {
            "id": "quadro_3",
            "title": "Quadro 3",
            "subtitle": "Física Avançada, Materiais Funcionais (Magnéticos, Ferroelétricos, Semicondutores, Supercondutores) e Ótica",
            "minCredits": 4,
            "subjects": [
                elec("q3_fmat2", "Q3-01", "Física Matemática II", "quadro_3", 4, 68, "fis_mat", prereqs=["q2_edp", "fmat1"], hours_theory=68, hours_practice=0),
                elec("q3_mq2", "Q3-02", "Mecânica Quântica II", "quadro_3", 4, 68, "mec_quantica", prereqs=["mq1"], hours_theory=68, hours_practice=0),
                elec("q3_mc2", "Q3-03", "Mecânica Clássica II", "quadro_3", 4, 68, "mec_classica", prereqs=["mc1"], hours_theory=68, hours_practice=0),
                elec("q3_es2", "Q3-04", "Estado Sólido II", "quadro_3", 4, 68, "estado_solido", prereqs=["es1"], hours_theory=68, hours_practice=0),
                elec("q3_tace", "Q3-05", "Tópicos Adicionais de Circuitos Elétricos", "quadro_3", 4, 68, "circuitos", prereqs=["circ"], hours_theory=34, hours_practice=34),
                elec("q3_diagfases", "Q3-06", "Diagrama de Fases", "quadro_3", 4, 68, "termodinamica", prereqs=["termo"], hours_theory=51, hours_practice=17),
                elec("q3_matmag", "Q3-07", "Tecnologia e Aplicações de Materiais Magnéticos", "quadro_3", 4, 68, "estado_solido", prereqs=["es1"], hours_theory=34, hours_practice=34),
                elec("q3_matferro", "Q3-08", "Tecnologia e Aplicações de Materiais Ferroelétricos", "quadro_3", 4, 68, "estado_solido", prereqs=["es1"], hours_theory=34, hours_practice=34),
                elec("q3_matsemi", "Q3-09", "Tecnologia e Aplicações de Materiais Semicondutores", "quadro_3", 4, 68, "nano_semi", prereqs=["es1"], hours_theory=34, hours_practice=34),
                elec("q3_matsup", "Q3-10", "Tecnologia e Aplicações de Materiais Supercondutores", "quadro_3", 4, 68, "estado_solido", prereqs=["es1"], hours_theory=34, hours_practice=34),
                elec("q3_otmod", "Q3-11", "Ótica Moderna", "quadro_3", 4, 68, "optica_av", prereqs=["fmod"], hours_theory=68, hours_practice=0),
            ],
        },
        {
            "id": "quadro_4",
            "title": "Quadro 4",
            "subtitle": "Caracterização, Optoeletrônica, Lasers, Sensores, Máquinas Elétricas, Automação e Microestágio II",
            "minCredits": 8,
            "subjects": [
                elec("q4_mcar1", "Q4-01", "Métodos de Caracterização I", "quadro_4", 4, 68, "caract_mat", prereqs=["ele_ap"], hours_theory=34, hours_practice=34),
                elec("q4_mcar2", "Q4-02", "Métodos de Caracterização II", "quadro_4", 4, 68, "caract_mat", prereqs=["q4_mcar1"], hours_theory=34, hours_practice=34),
                elec("q4_dci2", "Q4-03", "Design Computadorizado de Instrumentação II", "quadro_4", 4, 68, "instrumentacao", prereqs=["q2_dci1"], hours_theory=34, hours_practice=34),
                elec("q4_opto", "Q4-04", "Optoeletrônica", "quadro_4", 4, 68, "optica_av", prereqs=["ele_ap"], hours_theory=34, hours_practice=34),
                elec("q4_ensaios", "Q4-05", "Ensaios em Engenharia Física", "quadro_4", 2, 34, "caract_mat", prereqs=["es1"], hours_theory=0, hours_practice=34),
                elec("q4_maqel", "Q4-06", "Máquinas Elétricas", "quadro_4", 4, 68, "eletrotecnica", prereqs=["circ"], hours_theory=68, hours_practice=0),
                elec("q4_autexp", "Q4-07", "Automação e Controle de Experimentos", "quadro_4", 4, 68, "controle", prereqs=["ctrl"], hours_theory=34, hours_practice=34),
                elec("q4_laser", "Q4-08", "Laser e Aplicações", "quadro_4", 4, 68, "optica_av", prereqs=["q3_otmod"], hours_theory=68, hours_practice=0),
                elec("q4_sensores", "Q4-09", "Sensores e Transdutores", "quadro_4", 4, 68, "instrumentacao", prereqs=["ele_ap"], hours_theory=51, hours_practice=17),
                elec("q4_microest2", "Q4-10", "Microestágio II", "quadro_4", 2, 34, "estagio", prereqs=["microest1"], hours_theory=0, hours_practice=34),
            ],
        },
        {
            "id": "quadro_5",
            "title": "Quadro 5",
            "subtitle": "Informação Quântica, PBL, Otimização, Dispositivos Micro/Nanoeletrônicos e Ciência dos Materiais",
            "minCredits": 4,
            "subjects": [
                elec("q5_infoq", "Q5-01", "Tecnologias e Aplicações de Informação Quântica", "quadro_5", 4, 68, "info_quantica", prereqs=["mq1"], hours_theory=68, hours_practice=0),
                elec("q5_pbl", "Q5-02", "Aprendizagem Baseada em Problemas (PBL) de Ciência e Engenharia", "quadro_5", 4, 68, "pief", prereqs=["dev_proj"], hours_theory=34, hours_practice=34),
                elec("q5_otim", "Q5-03", "Tópicos de Otimização", "quadro_5", 4, 68, "calc_num", prereqs=["cnum"], hours_theory=68, hours_practice=0),
                elec("q5_micronano", "Q5-04", "Processos e Caracterização de Dispositivos Micro e Nanoeletrônicos", "quadro_5", 2, 34, "microfab", prereqs=["circ"], coreqs=["ele_ap"], hours_theory=34, hours_practice=0),
                elec("q5_ciemat", "Q5-05", "Ciência dos Materiais", "quadro_5", 4, 68, "ciencia_mat", prereqs=["fg1", "qg"], hours_theory=68, hours_practice=0),
            ],
        },
    ]


def build_universities():
    universities = [
        {
            "id": "ufscar",
            "acronym": "UFSCar",
            "name": "Universidade Federal de São Carlos",
            "campus": "Campus São Carlos",
            "city": "São Carlos",
            "state": "SP",
            "region": "Sudeste",
            "institute": "Departamento de Física (DF) — CCET",
            "foundedYear": 2000,
            "durationPeriods": 10,
            "totalHours": 3780,
            "accentColor": "#38bdf8",
            "emphases": ["Materiais Avançados e Nanotecnologia", "Automação, Instrumentação e Controle", "Óptica e Fotônica"],
            "description": "Primeiro curso de Engenharia Física do Brasil (fundado em 2000), referência nacional pela forte formação básica em Física aliada aos Projetos Integradores em Engenharia Física (PIEF I–III) e direcionamento em Materiais Avançados ou Automação e Controle.",
            "officialUrl": "https://www.df.ufscar.br/",
            "subjects": build_standard_curriculum(
                "DF-",
                custom_map={
                    "f1": {"code": "081110", "name": "Física A (Mecânica)"},
                    "fe1": {"code": "081111", "name": "Física Experimental A"},
                    "f2": {"code": "081120", "name": "Física B (Fluidos, Oscilações e Calor)"},
                    "fe2": {"code": "081121", "name": "Física Experimental B"},
                    "f3": {"code": "081130", "name": "Física C (Eletromagnetismo)"},
                    "fe3": {"code": "081131", "name": "Física Experimental C"},
                    "f4": {"code": "081140", "name": "Física D (Óptica e Moderna)"},
                    "fe4": {"code": "081141", "name": "Física Experimental D"},
                    "pief1": {"code": "082610", "name": "PIEF I — Projeto Integrador em Engenharia Física I"},
                    "pief2": {"code": "082810", "name": "PIEF II — Projeto Integrador em Engenharia Física II"},
                    "opt1": {"code": "082910", "name": "PIEF III — Projeto Integrador em Engenharia Física III", "summary": "Terceiro módulo integrador voltado a prototipagem avançada na ênfase de Materiais ou Automação."},
                    "opt2": {"code": "082950", "name": "Tecnologia de Vácuo e Criogenia (Ênfase)"},
                },
                extra_emphasis=[
                    sub("082960", "Microeletrônica e Processamento em Sala Limpa", 9, 4, 60, "microfab", stype="Optativa", prereqs=["ele1", "cmat"], sid="ufscar_micro"),
                ],
            ),
        },
        {
            "id": "usp-eel",
            "acronym": "USP · EEL",
            "name": "Universidade de São Paulo — Escola de Engenharia de Lorena",
            "campus": "Área II — Lorena",
            "city": "Lorena",
            "state": "SP",
            "region": "Sudeste",
            "institute": "Departamento de Engenharia de Materiais (DEMAR / EEL)",
            "foundedYear": 2012,
            "durationPeriods": 10,
            "totalHours": 3840,
            "accentColor": "#f59e0b",
            "emphases": ["Novos Materiais e Nanotecnologia", "Óptica, Fotônica e Lasers", "Energias Alternativas"],
            "description": "Curso sediado na Escola de Engenharia de Lorena (USP), fortemente integrado ao DEMAR. Destaca-se por supercondutividade, novos materiais metálicos/cerâmicos, fotônica, computação científica em Python e atividades extensionistas.",
            "officialUrl": "https://site.eel.usp.br/",
            "subjects": build_standard_curriculum(
                "LOB-",
                custom_map={
                    "c1": {"code": "LOB1001", "name": "Cálculo Diferencial e Integral I"},
                    "gaal": {"code": "LOB1002", "name": "Geometria Vetorial e Álgebra Linear"},
                    "prog": {"code": "LOB1015", "name": "Computação Científica em Python"},
                    "cmat": {"code": "LOM3001", "name": "Estrutura e Propriedades dos Materiais"},
                    "caract": {"code": "LOM3018", "name": "Caracterização Microestrutural e Espectroscópica"},
                    "semi": {"code": "LOB1080", "name": "Dispositivos Semicondutores e Nanomateriais"},
                    "opt1": {"code": "LOB1091", "name": "Energias Alternativas e Células Fotovoltaicas"},
                    "opt2": {"code": "LOB1092", "name": "Materiais Supercondutores e Aplicações"},
                },
            ),
        },
        {
            "id": "unicamp",
            "acronym": "UNICAMP",
            "name": "Universidade Estadual de Campinas",
            "campus": "Barão Geraldo (IFGW / FCA)",
            "city": "Campinas",
            "state": "SP",
            "region": "Sudeste",
            "institute": "Instituto de Física Gleb Wataghin (IFGW)",
            "foundedYear": 2013,
            "durationPeriods": 10,
            "totalHours": 3720,
            "accentColor": "#ef4444",
            "emphases": ["Optoeletrônica e Fotônica", "Produção Tecnológica e Materiais"],
            "description": "Estruturado pelo IFGW (um dos principais centros de física do país) em conjunto com faculdades de engenharia da UNICAMP. Permite escolher entre as ênfases em Optoeletrônica ou Produção Tecnológica nos semestres finais.",
            "officialUrl": "https://portal.ifi.unicamp.br/",
            "subjects": build_standard_curriculum(
                "F-",
                custom_map={
                    "c1": {"code": "MA111", "name": "Cálculo I"},
                    "gaal": {"code": "MA141", "name": "Geometria Analítica e Vetores"},
                    "c2": {"code": "MA211", "name": "Cálculo II"},
                    "c3": {"code": "MA311", "name": "Cálculo III"},
                    "f1": {"code": "F 128", "name": "Física Geral I"},
                    "fe1": {"code": "F 129", "name": "Física Experimental I"},
                    "f2": {"code": "F 228", "name": "Física Geral II"},
                    "fe2": {"code": "F 229", "name": "Física Experimental II"},
                    "f3": {"code": "F 328", "name": "Física Geral III"},
                    "fe3": {"code": "F 329", "name": "Física Experimental III"},
                    "f4": {"code": "F 428", "name": "Física Geral IV"},
                    "fe4": {"code": "F 429", "name": "Física Experimental IV"},
                    "opt1": {"code": "F 740", "name": "Optoeletrônica e Comunicações Ópticas (Ênfase)"},
                    "opt2": {"code": "F 850", "name": "Microfabricação e Produção Tecnológica (Ênfase)"},
                },
                extra_emphasis=[
                    sub("F 895", "Fabricação de Dispositivos Fotônicos e MEMS", 9, 4, 60, "microfab", stype="Optativa", prereqs=["optav", "ele1"], sid="unicamp_micro"),
                ],
            ),
        },
        {
            "id": "ufrgs",
            "acronym": "UFRGS",
            "name": "Universidade Federal do Rio Grande do Sul",
            "campus": "Campus do Vale / Centro",
            "city": "Porto Alegre",
            "state": "RS",
            "region": "Sul",
            "institute": "Instituto de Física & Escola de Engenharia",
            "foundedYear": 2010,
            "durationPeriods": 10,
            "totalHours": 3810,
            "accentColor": "#10b981",
            "emphases": ["Microeletrônica e Nanotecnologia", "Instrumentação, Vácuo e Superfícies"],
            "description": "Iniciativa conjunta entre o Instituto de Física e a Escola de Engenharia da UFRGS. Possui forte vocação em microeletrônica, nanotecnologia, tecnologia de vácuo, física de superfícies e instrumentação científica.",
            "officialUrl": "https://www.ufrgs.br/if/",
            "subjects": build_standard_curriculum(
                "FIS-",
                custom_map={
                    "c1": {"code": "MAT01353", "name": "Cálculo e Geometria Analítica I-A"},
                    "c2": {"code": "MAT01354", "name": "Cálculo e Geometria Analítica II-A"},
                    "gaal": {"code": "MAT01355", "name": "Álgebra Linear I-A"},
                    "f1": {"code": "FIS01181", "name": "Física I-C (Mecânica)"},
                    "f3": {"code": "FIS01183", "name": "Física Geral — Eletromagnetismo"},
                    "opt1": {"code": "FIS01220", "name": "Tecnologia de Vácuo e Filmes Finos"},
                    "opt2": {"code": "ENG04450", "name": "Microeletrônica e Dispositivos CMOS"},
                },
                extra_emphasis=[
                    sub("FIS01230", "Tecnologia de Vácuo e Criogenia Aplicada", 8, 4, 60, "vacuo_crio", stype="Obrigatória", prereqs=["termo", "ftrans"], sid="ufrgs_vac"),
                    sub("ENG04455", "Processos de Microfabricação em Silício", 9, 4, 60, "microfab", stype="Optativa", prereqs=["esol", "ele1"], sid="ufrgs_fab"),
                ],
            ),
        },
        {
            "id": "unila",
            "acronym": "UNILA",
            "name": "Universidade Federal da Integração Latino-Americana",
            "campus": "Campus Integração — Foz do Iguaçu",
            "city": "Foz do Iguaçu",
            "state": "PR",
            "region": "Sul",
            "institute": "ILACVN — Instituto Latino-Americano de Ciências da Vida e da Natureza",
            "foundedYear": 2013,
            "durationPeriods": 10,
            "totalHours": 4094,
            "totalClassHours": 4913,
            "accentColor": "#06b6d4",
            "emphases": [
                "Instrumentação Científica e Industrial",
                "Materiais Avançados e Optoeletrônica",
                "Sistemas Computacionais e Controle",
            ],
            "description": "Matriz oficial da UNILA (ILACVN · 4.913 h-a / 4.094 h-r): integra o Ciclo Comum Latino-Americano (Português/Espanhol, América Latina, Ética e Pensamento Científico) a uma sólida formação em Física, Eletrônica, Instrumentação, Controle, Microestágio e 5 Quadros de Optativas.",
            "officialUrl": "https://portal.unila.edu.br/graduacao/engenharia-fisica/matriz-curricular-e-ppc",
            "subjects": build_unila_curriculum(),
            "electiveGroups": build_unila_elective_groups(),
        },
        {
            "id": "ufla",
            "acronym": "UFLA",
            "name": "Universidade Federal de Lavras",
            "campus": "Campus Histórico / ICN",
            "city": "Lavras",
            "state": "MG",
            "region": "Sudeste",
            "institute": "Instituto de Ciências Naturais (ICN) / Departamento de Física (DFI)",
            "foundedYear": 2016,
            "durationPeriods": 10,
            "totalHours": 3750,
            "accentColor": "#8b5cf6",
            "emphases": ["Instrumentação Científica", "Criogenia, Vácuo e Automação", "Materiais e Optoeletrônica"],
            "description": "O curso da UFLA destaca-se nacionalmente pela forte formação em Instrumentação Científica, Automação de Equipamentos, Criogenia e Vácuo, apoiada por projetos experimentais progressivos e moderna infraestrutura laboratorial.",
            "officialUrl": "https://dfi.ufla.br/",
            "subjects": build_standard_curriculum(
                "GFI-",
                custom_map={
                    "pief1": {"code": "GFI210", "name": "Projetos de Física Experimental e Instrumentação I"},
                    "pief2": {"code": "GFI310", "name": "Projetos de Física Experimental e Instrumentação II"},
                    "inst": {"code": "GFI325", "name": "Instrumentação Científica Avançada e Aquisição"},
                    "opt1": {"code": "GFI415", "name": "Criogenia e Tecnologia de Alto Vácuo"},
                    "opt2": {"code": "GFI430", "name": "Automação de Equipamentos Científicos"},
                },
                extra_emphasis=[
                    sub("GFI340", "Técnicas de Vácuo e Criogenia", 8, 4, 60, "vacuo_crio", stype="Obrigatória", prereqs=["termo", "ftrans"], sid="ufla_vac"),
                ],
            ),
        },
        {
            "id": "ufvjm",
            "acronym": "UFVJM",
            "name": "Universidade Federal dos Vales do Jequitinhonha e Mucuri",
            "campus": "Campus Janaúba / IECT",
            "city": "Janaúba",
            "state": "MG",
            "region": "Sudeste",
            "institute": "Instituto de Engenharia, Ciência e Tecnologia (IECT)",
            "foundedYear": 2014,
            "durationPeriods": 10,
            "totalHours": 3660,
            "accentColor": "#ec4899",
            "emphases": ["Instrumentação e Eletrônica Aplicada", "Materiais Tecnológicos e Energia"],
            "description": "Sediado no IECT (Campus Janaúba), segue a estrutura das DCNs de Engenharia (~3.660h) com formação integrada em física moderna, ciência dos materiais, instrumentação e energias para o desenvolvimento regional.",
            "officialUrl": "https://portal.ufvjm.edu.br/",
            "subjects": build_standard_curriculum(
                "IECT-",
                custom_map={
                    "opt1": {"code": "IECT901", "name": "Energias Renováveis e Eficiência Energética"},
                    "opt2": {"code": "IECT950", "name": "Instrumentação Aplicada a Processos"},
                },
                extra_emphasis=[
                    sub("IECT880", "Conversão de Energia e Sistemas Fotovoltaicos", 9, 4, 60, "energias_ren", stype="Optativa", prereqs=["esol", "etec"], sid="ufvjm_ren"),
                ],
            ),
        },
        {
            "id": "ufg",
            "acronym": "UFG",
            "name": "Universidade Federal de Goiás",
            "campus": "Campus Samambaia",
            "city": "Goiânia",
            "state": "GO",
            "region": "Centro-Oeste",
            "institute": "Instituto de Física (IF)",
            "foundedYear": 2010,
            "durationPeriods": 10,
            "totalHours": 3740,
            "accentColor": "#eab308",
            "emphases": ["Caracterização de Materiais", "Automação, Eletrônica e Controle"],
            "description": "Curso do Instituto de Física da UFG (Campus Samambaia), com sólida base em física matemática, física quântica, caracterização avançada de materiais (DRX, espectrometria, ressonância), eletrônica e automação.",
            "officialUrl": "https://if.ufg.br/",
            "subjects": build_standard_curriculum(
                "IF-",
                custom_map={
                    "c1": {"code": "IME0075", "name": "Cálculo 1A"},
                    "c2": {"code": "IME0076", "name": "Cálculo 2A"},
                    "c3": {"code": "IME0077", "name": "Cálculo 3A"},
                    "caract": {"code": "IFG410", "name": "Caracterização Física e Espectroscópica de Materiais"},
                    "opt1": {"code": "IFG490", "name": "Ressonância Magnética e Técnicas Avançadas"},
                    "opt2": {"code": "IFG495", "name": "Automação e Instrumentação Eletrônica"},
                },
            ),
        },
        {
            "id": "ufms",
            "acronym": "UFMS",
            "name": "Universidade Federal de Mato Grosso do Sul",
            "campus": "Cidade Universitária",
            "city": "Campo Grande",
            "state": "MS",
            "region": "Centro-Oeste",
            "institute": "Instituto de Física (INFI)",
            "foundedYear": 2010,
            "durationPeriods": 10,
            "totalHours": 3720,
            "accentColor": "#0ea5e9",
            "emphases": ["Óptica e Acústica", "Geofísica e Física da Atmosfera", "Estado Sólido e Criogenia"],
            "description": "Ofertado pelo INFI em parceria com FACOM, INMA e FAENG. Destaca-se por abranger desde óptica e estado sólido até aplicações diferenciadas em acústica, geofísica, física da atmosfera e criogenia.",
            "officialUrl": "https://infi.ufms.br/",
            "subjects": build_standard_curriculum(
                "INFI-",
                custom_map={
                    "opt1": {"code": "INFI901", "name": "Acústica Aplicada e Vibrações"},
                    "opt2": {"code": "INFI902", "name": "Geofísica e Física da Atmosfera"},
                },
                extra_emphasis=[
                    sub("INFI860", "Acústica, Vibrações e Geofísica Aplicada", 8, 4, 60, "acustica_geofis", stype="Obrigatória", prereqs=["f4", "fmat"], sid="ufms_acu"),
                ],
            ),
        },
        {
            "id": "uems",
            "acronym": "UEMS",
            "name": "Universidade Estadual de Mato Grosso do Sul",
            "campus": "Unidade Universitária de Dourados",
            "city": "Dourados",
            "state": "MS",
            "region": "Centro-Oeste",
            "institute": "Coordenação de Engenharia Física",
            "foundedYear": 2008,
            "durationPeriods": 10,
            "totalHours": 3700,
            "accentColor": "#14b8a6",
            "emphases": ["Projeto Tecnológico e Empreendedorismo", "Materiais e Automação Agroindustrial"],
            "description": "Um dos cursos pioneiros no Centro-Oeste, focado em formar um engenheiro físico projetista, inovador e gestor, com forte componente em automação, ciência dos materiais, eletrônica e empreendedorismo tecnológico.",
            "officialUrl": "https://www.uems.br/",
            "subjects": build_standard_curriculum(
                "UEMS-",
                custom_map={
                    "gest": {"code": "UEMS805", "name": "Empreendedorismo Tecnológico e Gestão de Projetos"},
                    "opt1": {"code": "UEMS901", "name": "Automação e Sensoriamento Agroindustrial"},
                    "opt2": {"code": "UEMS902", "name": "Novos Materiais e Sustentabilidade"},
                },
            ),
        },
        {
            "id": "ufopa",
            "acronym": "UFOPA",
            "name": "Universidade Federal do Oeste do Pará",
            "campus": "Campus Tapajós",
            "city": "Santarém",
            "state": "PA",
            "region": "Norte",
            "institute": "Instituto de Engenharia e Geociências (IEG)",
            "foundedYear": 2015,
            "durationPeriods": 10,
            "totalHours": 3690,
            "accentColor": "#22c55e",
            "emphases": ["Energias Renováveis na Amazônia", "Automação e Instrumentação Ambiental", "Física Aplicada a Recursos Naturais"],
            "description": "Único curso de Engenharia Física da Região Norte, sediado em Santarém (PA). Direciona a sólida formação física e eletrônica para energias renováveis, instrumentação ambiental, sensoriamento remoto e automação sustentável na Amazônia.",
            "officialUrl": "https://www.ufopa.edu.br/ieg/",
            "subjects": build_standard_curriculum(
                "IEG-",
                custom_map={
                    "opt1": {"code": "IEG901", "name": "Energias Renováveis e Sistemas Solares Isolados"},
                    "opt2": {"code": "IEG902", "name": "Instrumentação Ambiental e Sensoriamento Amazônico"},
                },
                extra_emphasis=[
                    sub("IEG870", "Energias Renováveis e Conversão de Energia", 8, 4, 60, "energias_ren", stype="Obrigatória", prereqs=["termo", "circ"], sid="ufopa_ren"),
                ],
            ),
        },
    ]

    return {"version": "1.0.0", "universities": universities}


def validate(catalog, univ_data):
    templates = catalog["templates"]
    universities = univ_data["universities"]
    assert len(universities) == 11, f"Expected 11 universities, got {len(universities)}"

    for tid, t in templates.items():
        assert len(t["topics"]) >= 6, f"Template {tid} has fewer than 6 topics"
        assert len(t["books"]["basic"]) >= 2, f"Template {tid} needs >= 2 basic books"
        assert len(t["books"]["complementary"]) >= 1, f"Template {tid} needs >= 1 comp book"
        assert len(t["studyPlan"]["phases"]) == 4, f"Template {tid} needs 4 study phases"
        assert len(t["studyPlan"]["tips"]) >= 2, f"Template {tid} needs >= 2 tips"

    for u in universities:
        subs = u["subjects"]
        assert len(subs) >= 44, f"{u['id']} has only {len(subs)} subjects"
        periods = {s["period"] for s in subs}
        assert periods == set(range(1, 11)), f"{u['id']} missing periods: {set(range(1, 11)) - periods}"
        by_id = {s["id"]: s for s in subs}
        assert len(by_id) == len(subs), f"Duplicate subject IDs in {u['id']}"
        all_by_id = dict(by_id)
        for grp in u.get("electiveGroups", []):
            for el in grp.get("subjects", []):
                assert el["id"] not in all_by_id, f"Duplicate elective ID {el['id']} in {u['id']}"
                all_by_id[el["id"]] = el

        for s in subs:
            assert s["templateId"] in templates, f"Missing template {s['templateId']} in {u['id']}"
            for p in s["prereqs"]:
                assert p in by_id, f"Missing prereq {p} for {s['id']} in {u['id']}"
                assert by_id[p]["period"] < s["period"], (
                    f"Invalid period order in {u['id']}: {p} (P{by_id[p]['period']}) -> {s['id']} (P{s['period']})"
                )
            for c in s.get("coreqs", []):
                assert c in by_id, f"Missing coreq {c} for {s['id']} in {u['id']}"
                assert by_id[c]["period"] <= s["period"], (
                    f"Invalid coreq period order in {u['id']}: {c} (P{by_id[c]['period']}) -> {s['id']} (P{s['period']})"
                )

        for grp in u.get("electiveGroups", []):
            for el in grp.get("subjects", []):
                assert el["templateId"] in templates, f"Missing template {el['templateId']} for elective {el['id']}"
                for p in el.get("prereqs", []):
                    assert p in all_by_id, f"Missing prereq {p} for elective {el['id']} in {u['id']}"
                for c in el.get("coreqs", []):
                    assert c in all_by_id, f"Missing coreq {c} for elective {el['id']} in {u['id']}"


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    catalog = build_catalog()
    univ_data = build_universities()
    validate(catalog, univ_data)

    (DATA_DIR / "catalog.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")
    (DATA_DIR / "universities.json").write_text(json.dumps(univ_data, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Generated {len(catalog['templates'])} subject templates and {len(univ_data['universities'])} universities.")
    for u in univ_data["universities"]:
        print(f"  - {u['acronym']} ({u['state']}): {len(u['subjects'])} disciplinas")


if __name__ == "__main__":
    main()
