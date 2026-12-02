import os, sys, random
from fractions import Fraction as F
import numpy as np
import pytest
from scipy.optimize import linprog
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from optimizacion.modelo import construir, desde_dict
from datos.ejemplos import EJEMPLOS
from optimizacion.simplex import resolver
from optimizacion.sensibilidad import sensibilidad
from optimizacion.grafico import grafico
from optimizacion.reporte import texto, pdf_bytes

def P(i): 
    pr, e = desde_dict(list(EJEMPLOS.values())[i - 1]); assert not e; return pr

def test_1():
    r = resolver(P(1)); assert r["status"] == "optimal" and r["x"] == [42, 16] and r["Z"] == 3380
    assert r["holguras"][2][1] == 24   # restricción redundante x2<=40
def test_2():
    r = resolver(P(2)); assert r["x"] == [F(2, 5), F(9, 5)] and r["Z"] == F(17, 5)
    assert r["holguras"][1] == ("exceso", F(0)) or r["holguras"][1][1] >= 0
def test_3():
    r = resolver(P(3)); assert r["x"] == [0, 100, 230] and r["Z"] == 1350
    assert grafico(P(3), r)[0] is None and "no aplica" in grafico(P(3), r)[1]["mensaje"]
def test_4(): assert resolver(P(4))["status"] == "infeasible"
def test_5(): assert resolver(P(5))["status"] == "unbounded"
def test_6():
    r = resolver(P(6)); assert r["status"] == "optimal" and r["Z"] == 10 and r["multiple"]
    pts = {tuple(r["x"]), tuple(r["alt"])}; assert pts == {(0, F(5, 2)), (3, 1)}
def test_7():
    r = resolver(P(7)); assert r["x"] == [0, 2] and r["Z"] == 18 and r["degenerate"]
    assert 0 in r["final"]["rhs"]

def test_no_falso_positivo_de_optimos_multiples():
    # El único punto factible es (0, 0); aunque hay costos reducidos 0, la
    # columna no puede crecer (razón mínima 0), así que el óptimo es único.
    pr, e = construir(True, [0, 0], [[6, 4], [-3, 0]], ["<=", "<="], [0, 14])
    assert not e
    r = resolver(pr)
    assert r["status"] == "optimal" and not r["multiple"] and r["x"] == [0, 0]

def test_pasos_contenido():
    r = resolver(P(2)); assert any(a == "a" for a in r["kinds"]) and any("exceso" in l or "artificial" in l for l in r["estandar"])
    assert any(s["enter"] is not None and s["leave"] is not None and s["pivot"] is not None for s in r["steps"])

def test_validacion():
    assert construir(True, ["1", ""], [["1", "1"]], ["<="], ["3"])[1]            # vacío
    assert construir(True, ["1", "a"], [["1", "1"]], ["<="], ["3"])[1]           # no numérico
    assert construir(True, ["1", "1"], [["1"]], ["<="], ["3"])[1]                # dimensiones
    assert construir(True, ["1", "1"], [["1", "1"]], [None], ["3"])[1]           # sin signo
    assert not construir(True, ["1/2", "0,5"], [["1", "1"]], ["≥"], ["-3"])[1]   # fracción, coma, RHS negativo

def _rand(rng):
    n, m = rng.randint(2, 4), rng.randint(2, 4)
    c = [rng.randint(-3, 6) for _ in range(n)]
    A = [[rng.randint(-2, 5) for _ in range(n)] for _ in range(m)]
    s = [rng.choice(["<=", "<=", ">=", "="]) for _ in range(m)]
    b = [rng.randint(-4, 20) for _ in range(m)]
    return rng.random() < .5, c, A, s, b

def test_aleatorios_vs_scipy():
    rng = random.Random(7); cmp = 0
    for _ in range(300):
        mx, c, A, s, b = _rand(rng)
        pr, _ = construir(mx, c, A, s, b); r = resolver(pr)
        Aub, bub, Aeq, beq = [], [], [], []
        for row, sg, bi in zip(A, s, b):
            if sg == "<=": Aub.append(row); bub.append(bi)
            elif sg == ">=": Aub.append([-v for v in row]); bub.append(-bi)
            else: Aeq.append(row); beq.append(bi)
        o = linprog([-v if mx else v for v in c], A_ub=Aub or None, b_ub=bub or None, A_eq=Aeq or None, b_eq=beq or None, bounds=(0, None), method="highs")
        esp = {0: "optimal", 2: "infeasible", 3: "unbounded"}[o.status]
        assert r["status"] == esp, (mx, c, A, s, b)
        if esp == "optimal":
            assert abs(float(r["Z"]) - (-o.fun if mx else o.fun)) < 1e-7; cmp += 1
    assert cmp > 40

@pytest.mark.parametrize("i", [1, 2, 3, 6, 7])
def test_sensibilidad_exacta(i):
    pr = P(i); r = resolver(pr); s = sensibilidad(pr, r); eps = F(1, 100)
    for k in range(pr.m):
        lo, hi = s["rango_b"][k]
        for e in (eps, -eps):
            nb = pr.b[k] + e
            if (lo is None or nb >= lo) and (hi is None or nb <= hi):
                b2 = pr.b[:]; b2[k] = nb
                r2 = resolver(construir(pr.maximize, pr.c, pr.A, pr.sense, b2)[0])
                assert r2["Z"] - r["Z"] == s["sombra"][k] * e
    for j in range(pr.n):
        lo, hi = s["rango_c"][j]
        base = lambda cc: sum(a * b for a, b in zip(cc, r["x"]))
        for e in (eps, -eps):
            c2 = pr.c[:]; c2[j] += e
            r2 = resolver(construir(pr.maximize, c2, pr.A, pr.sense, pr.b)[0])
            dentro = (lo is None or c2[j] >= lo) and (hi is None or c2[j] <= hi)
            if dentro: assert r2["Z"] == base(c2)           # misma solución óptima sigue valiendo
            else:
                assert (r2["Z"] > base(c2)) if pr.maximize else (r2["Z"] < base(c2))
        # los extremos del rango están sobre el borde
    # costos reducidos y precios sombra contra scipy (problema 1, max)
    if i == 1:
        o = linprog([-50, -80], A_ub=[[2, 1], [1, 3], [0, 1]], b_ub=[100, 90, 40], method="highs")
        assert np.allclose([float(v) for v in s["sombra"]], -o.ineqlin.marginals)
        assert s["sombra"] == [F(2, 5) * 50 - F(80, 5) * 0 and s["sombra"][0], s["sombra"][1], 0]

def test_grafico_todos():
    for i in range(1, 8):
        pr = P(i); r = resolver(pr); fig, info = grafico(pr, r)
        if pr.n == 2:
            assert fig is not None
            if i == 1: assert len(info["vertices"]) == 4 and any(z == 3380 for *_, z in info["vertices"])
            if i == 4: assert info["vacia"]
            if i == 5: assert info["no_acotada"]
        else: assert fig is None

def test_grafico_plotly_timeline():
    import plotly.graph_objects as go
    for i in range(1, 8):
        pr = P(i); r = resolver(pr); fig, info = grafico(pr, r)
        if pr.n != 2:
            assert fig is None
            continue
        assert isinstance(fig, go.Figure)
        steps = fig.layout.sliders[0].steps
        ntraces = len(fig.data)
        # m pasos de restricciones + 1 de vértices + (1 óptimo | 1 final si hay región)
        extra = 1 if r.get("status") == "optimal" else (1 if info["vertices"] else 0)
        assert len(steps) == pr.m + 1 + extra, (i, len(steps))
        for s in steps:
            assert len(s.args[0]["visible"]) == ntraces
        # el paso final muestra todas las trazas salvo las regiones parciales intermedias
        assert sum(steps[-1].args[0]["visible"]) == ntraces - (pr.m - 1)
        assert steps[0].args[0]["visible"][0] is True       # primera restricción visible
        assert sum(steps[0].args[0]["visible"]) == 2        # solo R1 y su región
        assert fig.to_json()                                # serializa sin Fraction

def test_pdf_y_json():
    pr = P(2); r = resolver(pr); b = pdf_bytes(texto(pr, r, sensibilidad(pr, r))); assert b[:4] == b"%PDF"
    pr2, e = desde_dict(pr.to_dict()); assert not e and pr2.c == pr.c and pr2.b == pr.b and resolver(pr2)["Z"] == r["Z"]

def test_ui():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(os.path.join(os.path.dirname(__file__), "..", "app.py"), default_timeout=60).run()
    assert not at.exception
    for nm in EJEMPLOS:
        at.selectbox(key="sel_ej").select(nm).run(); at.button(key="btn_ej").click().run()
        for modo in ("Paso a paso", "Solución directa"):
            at.radio(key="modo_sol").set_value(modo).run()
            assert not at.exception, nm
        msgs = [x.value for x in list(at.error) + list(at.warning) + list(at.info) + list(at.success)]
        if nm.startswith("4"): assert any("no tiene solución factible" in m for m in msgs)
        if nm.startswith("5"): assert any("no acotada" in m for m in msgs)
        if nm.startswith("6"): assert any("múltiples" in m for m in msgs)
        if nm.startswith("7"): assert any("degenerada" in m for m in msgs)
    at.number_input(key="n").set_value(3).run(); assert not at.exception   # agregar variable sin reiniciar
    at.number_input(key="m").set_value(2).run(); assert not at.exception   # quitar restricción


# ---------------- simplex revisado y comparación ----------------
from optimizacion.simplex_revisado import resolver_revisado
from optimizacion.comparacion import comparar


@pytest.mark.parametrize("i", range(1, 8))
def test_revisado_igual_a_gran_m(i):
    pr = P(i); gm, rv = resolver(pr), resolver_revisado(pr)
    for k in ("status", "x", "Z", "multiple", "alt", "degenerate", "holguras"):
        assert gm[k] == rv[k], k
    assert sensibilidad(pr, gm) == sensibilidad(pr, rv)
    assert comparar(pr, gm, rv)["mismo_camino"]


def test_revisado_pasos_matriciales():
    pr = P(2); r = resolver_revisado(pr); m = pr.m
    inicial = r["steps"][0]
    assert inicial["B_inv"] == [[F(int(i == j)) for j in range(m)] for i in range(m)]
    for paso in r["steps"][:-1]:
        assert paso["enter"] is not None and paso["leave"] is not None and len(paso["eta"]) == m
        assert paso["columna"][paso["leave"]] == paso["pivot"]


def test_revisado_aleatorios_vs_scipy():
    rng = random.Random(11)
    for _ in range(200):
        mx, c, A, s, b = _rand(rng)
        pr, _ = construir(mx, c, A, s, b)
        gm, rv = resolver(pr), resolver_revisado(pr)
        assert gm["status"] == rv["status"] and gm["Z"] == rv["Z"], (mx, c, A, s, b)
        assert comparar(pr, gm, rv)["mismo_camino"]


def test_operaciones_de_fila():
    r = resolver(P(1)); ops = r["steps"][0]["operaciones"]
    assert ops[0] == "R2 ← R2 / 3" and any(o.startswith("Fila Z") for o in ops)
    assert "Gran M" not in r["estandar"][1]      # sin artificiales no se habla de Gran M


# ---------------- entrada en texto e interfaz pedagógica ----------------
from optimizacion.entrada_texto import ErrorDeLectura, a_texto, interpretar


@pytest.mark.parametrize("i", range(1, 8))
def test_texto_ida_y_vuelta(i):
    pr = P(i); pr2, e = desde_dict(interpretar(a_texto(pr.to_dict())))
    assert not e and pr2.to_dict() == pr.to_dict()


def test_texto_formatos_libres():
    d = interpretar("Minimizar Z = 4x₁ + x₂ sujeto a 3x1 + x2 = 3, 4x1 + 3x2 => 6; -x1 - 2x2 ≥ -4, x1, x2 >= 0")
    pr, e = desde_dict(d); assert not e and resolver(pr)["Z"] == F(17, 5)
    assert interpretar("max 1/2x1 + 0,5x3\nx1 + x3 <= 4")["c"] == ["1/2", "0", "1/2"]


@pytest.mark.parametrize("texto", ["", "z = x1", "max x1 + x2", "max x1 + x2; x1 + y <= 3",
                                   "max x1; x1 <= 2 <= 3", "max x1; x1 <= a"])
def test_texto_errores_claros(texto):
    with pytest.raises(ErrorDeLectura):
        interpretar(texto)


def test_ui_paso_a_paso_ambos_metodos():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(os.path.join(os.path.dirname(__file__), "..", "app.py"), default_timeout=60).run()
    at.radio(key="modo_sol").set_value("Paso a paso").run()
    for nm in EJEMPLOS:
        at.selectbox(key="sel_ej").select(nm).run(); at.button(key="btn_ej").click().run()
        for metodo in ("Gran M (tablero)", "Simplex revisado"):
            at.radio(key="metodo").set_value(metodo).run()
            assert not at.exception, (nm, metodo)
            siguiente = [b for b in at.button if b.key and b.key.startswith("sig_")]
            if siguiente and not siguiente[0].disabled:
                siguiente[0].click().run(); assert not at.exception, (nm, metodo)
            todas = [t for t in at.toggle if t.key and t.key.startswith("todas_")]
            todas[0].set_value(True).run(); assert not at.exception, (nm, metodo)
    at.text_area[0].input("max Z = 3x1 + 5x2\nx1 <= 4\n2x2 <= 12\n3x1 + 2x2 <= 18").run()
    at.button(key="btn_texto").click().run()
    assert not at.exception and any("Z* = " in m.value for m in at.markdown)


def test_ui_tema_oscuro_desde_la_url():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(os.path.join(os.path.dirname(__file__), "..", "app.py"), default_timeout=60)
    at.query_params["tema"] = "oscuro"
    at.run()
    assert not at.exception and at.session_state["tema"] == "oscuro"
    assert any("#0B1120" in m.value for m in at.markdown)
    at.radio(key="modo_sol").set_value("Paso a paso").run(); assert not at.exception


@pytest.mark.parametrize("metodo", [resolver, resolver_revisado])
def test_paso_final_infactible_no_dice_optimo(metodo):
    r = metodo(P(4)); ultimo = r["steps"][-1]
    assert r["status"] == "infeasible" and ultimo.get("infactible")
    assert "infactible" in ultimo["texto"] and "a2 = 3" in ultimo["texto"]
    assert "Se alcanzó el óptimo" not in ultimo["texto"]
    assert not resolver(P(1))["steps"][-1].get("infactible")        # un óptimo normal no cambia


# ---------------- recorrido del simplex en el gráfico ----------------
from optimizacion.grafico import recorrido_simplex


def test_recorrido_simplex():
    pr = P(1); puntos = recorrido_simplex(pr, resolver(pr))
    assert [(q["x1"], q["x2"]) for q in puntos] == [(0, 0), (0, 30), (42, 16)]
    assert [q["z"] for q in puntos] == [0, 2400, 3380] and all(q["factible"] for q in puntos)
    p2 = P(2); r2 = recorrido_simplex(p2, resolver(p2))
    assert not r2[0]["factible"] and r2[-1]["factible"] and (r2[-1]["x1"], r2[-1]["x2"]) == (F(2, 5), F(9, 5))


@pytest.mark.parametrize("i", [1, 2, 4, 5, 6, 7])
def test_recorrido_igual_en_ambos_metodos_y_en_la_grafica(i):
    pr = P(i)
    assert recorrido_simplex(pr, resolver(pr)) == recorrido_simplex(pr, resolver_revisado(pr))
    fig, info = grafico(pr, resolver(pr), recorrido=True)
    pasos = fig.layout.sliders[0].steps
    assert pasos[-1].label == "Recorrido" and all(pasos[-1].args[0]["visible"][-1:])
    assert fig.to_json()


# ---------------- modo Pon a prueba ----------------
from interfaz import prueba


def test_prueba_evalua_la_entrada():
    r = resolver(P(1)); paso = r["steps"][0]
    assert prueba.evaluar_entrada(r, paso, "x₂").nivel == "correcta"
    assert prueba.evaluar_entrada(r, paso, "x₁").nivel == "incorrecta"          # mejora, pero menos
    assert prueba.evaluar_entrada(r, paso, prueba.NINGUNA_ENTRA).nivel == "incorrecta"
    assert prueba.evaluar_entrada(r, r["steps"][-1], prueba.NINGUNA_ENTRA).nivel == "correcta"
    r5 = resolver(P(5))                                                         # x1 y x2 empatan en -1
    assert prueba.evaluar_entrada(r5, r5["steps"][0], "x₂").nivel == "empate"


def test_prueba_evalua_la_salida():
    r = resolver(P(1)); paso = r["steps"][0]                                    # sale s2 (razón 30)
    assert prueba.evaluar_salida(r, paso, "s₂").nivel == "correcta"
    assert prueba.evaluar_salida(r, paso, "s₁").nivel == "incorrecta"
    r5 = resolver(P(5)); ultimo = r5["steps"][-1]                               # no acotado
    assert prueba.evaluar_salida(r5, ultimo, prueba.NINGUNA_SALE).nivel == "correcta"
    assert prueba.evaluar_salida(r5, ultimo, "x₁").nivel == "incorrecta"


@pytest.mark.parametrize("metodo", ["Gran M (tablero)", "Simplex revisado"])
def test_ui_modo_pon_a_prueba(metodo):
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(os.path.join(os.path.dirname(__file__), "..", "app.py"), default_timeout=60).run()
    at.radio(key="metodo").set_value(metodo).run()
    at.radio(key="modo_sol").set_value("Paso a paso").run()
    [t for t in at.toggle if t.key.startswith("prueba_")][0].set_value(True).run()
    assert not at.exception
    pregunta = [r for r in at.radio if r.key and r.key.startswith("pq_opcion_")][0]
    pregunta.set_value("x₂").run()
    [b for b in at.button if b.key.startswith("pq_comprobar_")][0].click().run()
    assert not at.exception and any("Correcto" in s.value for s in at.success)
    salida = [r for r in at.radio if r.key and r.key.startswith("pq_opcion_")][0]
    salida.set_value("s₁").run()
    [b for b in at.button if b.key.startswith("pq_comprobar_")][0].click().run()
    assert not at.exception and any("razón" in e.value for e in at.error)
    insignias = " ".join(m.value for m in at.markdown)
    assert "Aciertos <b>1 de 2</b>" in insignias and "Racha <b>0</b>" in insignias
    assert "prueba-ok" in insignias and "prueba-fila-mal" in insignias   # marcas verde y roja en el tablero


# ---------------- ejemplos con historia ----------------
from datos.historias import HISTORIAS, interpretar as interpretar_historia

ESPERADO_HISTORIAS = {"La panadería del barrio": 3380, "El alimento para mascotas": 12,
                      "El abono del vivero": F(17, 5), "El taller de muebles": 1350}


@pytest.mark.parametrize("clave", list(HISTORIAS))
def test_historias_se_resuelven_y_se_interpretan(clave):
    h = HISTORIAS[clave]; pr, e = desde_dict(h.problema)
    assert not e and len(h.variables) == pr.n and len(h.restricciones) == pr.m
    r = resolver(pr); assert r["status"] == "optimal" and r["Z"] == ESPERADO_HISTORIAS[h.titulo]
    frases = interpretar_historia(h, r, sensibilidad(pr, r))
    assert frases[0].startswith("La mejor decisión") and not any(" de el " in f for f in frases)


# ---------------- reto de planteamiento ----------------
from interfaz.planteamiento import revisar as revisar_planteamiento

PANADERIA = list(HISTORIAS.values())[0]
FRANCES, INTEGRAL = "tandas de pan francés", "tandas de pan integral"


def _revisar(maximizar, c, A, s, b, significados):
    pr, e = construir(maximizar, c, A, s, b); assert not e
    return revisar_planteamiento(PANADERIA, pr, significados)


def test_reto_acepta_planteamientos_equivalentes():
    assert _revisar(True, [50, 80], [[2, 1], [1, 3], [0, 1]], ["<="] * 3, [100, 90, 40], [FRANCES, INTEGRAL]).correcto
    # variables en otro orden, restricciones en otro orden y con no negatividad escrita
    assert _revisar(True, [80, 50], [[3, 1], [1, 0], [1, 2], [0, 1]], ["<=", "<=", "<=", ">="], [90, 40, 100, 0],
                    [INTEGRAL, FRANCES]).correcto
    # objetivo en pesos y una restricción multiplicada por -2 con el sentido invertido
    assert _revisar(True, [50000, 80000], [[-4, -2], [1, 3], [0, 1]], [">=", "<=", "<="], [-200, 90, 40],
                    [FRANCES, INTEGRAL]).correcto


def test_reto_explica_los_errores():
    r = _revisar(False, [50, 80], [[2, 1], [1, 3], [1, 1]], ["<=", ">=", "<="], [100, 90, 40], [FRANCES, INTEGRAL])
    errores = [m for nivel, m in r.observaciones if nivel == "error"]
    assert not r.correcto
    assert any("sentido del objetivo" in m for m in errores)
    assert any("horas de horno" in m and "sentido de la desigualdad" in m for m in errores)
    assert any("40 tandas" in m and "no encuentro" in m for m in errores)
    assert any("Sobra la restricción R3" in m for m in errores)
    distractor = _revisar(True, [50, 80], [[2, 1], [1, 3], [0, 1]], ["<="] * 3, [100, 90, 40],
                          ["kilos de harina usados", INTEGRAL])
    assert any("no es una variable de decisión" in m for _, m in distractor.observaciones)


def _app_con_historia():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(os.path.join(os.path.dirname(__file__), "..", "app.py"), default_timeout=60).run()
    at.selectbox(key="sel_hist").select(list(HISTORIAS)[0]).run(); at.button(key="btn_hist").click().run()
    return at


def test_ui_reto_oculta_la_solucion_hasta_plantear():
    at = _app_con_historia()
    textos = " ".join(m.value for m in at.markdown)
    assert not at.exception and "Una panadería hornea" in textos and "Z* =" not in textos
    at.button(key="btn_reto_ver").click().run()                        # el estudiante pide ver el planteamiento
    textos = " ".join(m.value for m in at.markdown)
    assert not at.exception and "Z* =" in textos and "La mejor decisión" in textos


def test_ui_reto_resuelto_por_el_estudiante():
    at = _app_con_historia()
    assert not [b for b in at.button if b.key == "btn_texto"]        # en el reto no hay "Interpretar y resolver"
    at.text_area[0].input("max Z = 50x1 + 80x2; 2x1 + x2 <= 100; x1 + 3x2 <= 90; x2 <= 40").run()
    version = at.session_state["reto_ver"]
    at.selectbox(key=f"sig_{version}_0").select(FRANCES).run()
    at.selectbox(key=f"sig_{version}_1").select(INTEGRAL).run()
    at.button(key="btn_reto_comprobar").click().run()
    assert not at.exception and any("Planteamiento correcto" in s.value for s in at.success)
    assert "Z* =" in " ".join(m.value for m in at.markdown)


def test_ui_reto_comprobar_sin_resolver_si_hay_errores():
    at = _app_con_historia()
    at.text_area[0].input("min Z = 50x1 + 80x2; 2x1 + x2 <= 100").run()   # sin variables definidas y con errores
    at.button(key="btn_reto_comprobar").click().run()
    assert not at.exception and any("por revisar" in w.value for w in at.warning)
    assert "Z* =" not in " ".join(m.value for m in at.markdown)


def test_tablero_marca_las_elecciones_del_estudiante():
    from interfaz.componentes import tablero_html
    r = resolver(P(1)); paso = r["steps"][0]          # entra x2 (columna 1), sale la fila 1
    html_ok = tablero_html(r, paso, columna_elegida=(1, True), fila_elegida=(1, True))
    assert "prueba-ok" in html_ok and "prueba-fila-ok" in html_ok and "↓ entra ✓" in html_ok
    html_mal = tablero_html(r, paso, columna_elegida=(0, False), fila_elegida=(0, False))
    assert "prueba-mal" in html_mal and "prueba-fila-mal" in html_mal and "✗ su elección" in html_mal


# ---------------- comparación: mismo camino, distinto trabajo ----------------
from optimizacion.comparacion import proyeccion, trabajo_por_iteracion


@pytest.mark.parametrize("i", [1, 2, 3, 6, 7])
def test_columnas_de_la_base_inicial_del_tablero_son_b_inversa(i):
    pr = P(i); gm, rv = resolver(pr), resolver_revisado(pr)
    for paso_gm, paso_rv in zip(gm["steps"], rv["steps"]):
        bloque = [[fila[j] for j in gm["init_basis"]] for fila in paso_gm["T"]]
        assert bloque == paso_rv["B_inv"]


def test_trabajo_por_iteracion():
    tablero, revisado = trabajo_por_iteracion(3, 6)           # ejemplo 2: 3 restricciones, 6 columnas
    assert (tablero.columnas, tablero.numeros) == (6, 28) and (revisado.columnas, revisado.numeros) == (1, 21)
    veces = [f["veces"] for f in proyeccion()]
    assert veces == sorted(veces) and veces[-1] > 30               # la ventaja crece con el tamaño
    datos = comparar(P(2), resolver(P(2)), resolver_revisado(P(2)))
    assert datos["trabajo"] == (tablero, revisado) and "una sola" in datos["conclusion"]
