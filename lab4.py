

from graphviz import Digraph



contador_estados = 0


def nuevo_estado():
    global contador_estados
    nombre = "q" + str(contador_estados)
    contador_estados = contador_estados + 1
    return nombre


class Nodo:
    def __init__(self, tipo, valor, izq, der):
        # tipo puede ser: "simbolo", "epsilon", "or", "concat",
        #                 "star", "plus", "opcional"
        self.tipo = tipo
        self.valor = valor   # solo se usa cuando tipo es "simbolo"/"epsilon"
        self.izq = izq
        self.der = der



# Paso 1

def limpiar_regex(regex):
    limpia = ""
    i = 0
    while i < len(regex):
        c = regex[i]
        if c == "∗":
            c = "*"
        if c != " ":
            limpia = limpia + c
        i = i + 1
    return limpia


def es_operando(c):
    # una letra, un numero o epsilon cuentan como operando
    return c.isalnum()


def insertar_concatenacion(regex):
    regex = limpiar_regex(regex)
    resultado = ""

    i = 0
    while i < len(regex):
        actual = regex[i]
        resultado = resultado + actual

        if i + 1 < len(regex):
            siguiente = regex[i + 1]

            actual_cierra = es_operando(actual) or actual in [")", "*", "+", "?"]

            siguiente_abre = es_operando(siguiente) or siguiente == "("

            if actual_cierra and siguiente_abre:
                resultado = resultado + "."

        i = i + 1

    return resultado



# Paso 2

def precedencia(op):
    if op == "|":
        return 1
    if op == ".":
        return 2
    if op == "*" or op == "+" or op == "?":
        return 3
    return 0


def infijo_a_postfijo(regex):
    salida = ""
    pila = []

    i = 0
    while i < len(regex):
        c = regex[i]

        if es_operando(c):
            salida = salida + c

        elif c == "(":
            pila.append(c)

        elif c == ")":
            while len(pila) > 0 and pila[-1] != "(":
                salida = salida + pila.pop()
            if len(pila) > 0:
                pila.pop()  # se descarta el "("

        else:
            # es un operador: | . * + ?
            while len(pila) > 0 and pila[-1] != "(" and precedencia(pila[-1]) >= precedencia(c):
                salida = salida + pila.pop()
            pila.append(c)

        i = i + 1

    while len(pila) > 0:
        salida = salida + pila.pop()

    return salida



# Paso 3

def construir_arbol(postfijo):
    pila = []

    i = 0
    while i < len(postfijo):
        c = postfijo[i]

        if c == "|":
            der = pila.pop()
            izq = pila.pop()
            pila.append(Nodo("or", None, izq, der))

        elif c == ".":
            der = pila.pop()
            izq = pila.pop()
            pila.append(Nodo("concat", None, izq, der))

        elif c == "*":
            hijo = pila.pop()
            pila.append(Nodo("star", None, hijo, None))

        elif c == "+":
            hijo = pila.pop()
            pila.append(Nodo("plus", None, hijo, None))

        elif c == "?":
            hijo = pila.pop()
            pila.append(Nodo("opcional", None, hijo, None))

        elif c == "ε":
            pila.append(Nodo("epsilon", "ε", None, None))

        else:
            pila.append(Nodo("simbolo", c, None, None))

        i = i + 1

    return pila.pop()


# Imprime el arbol en la consola, con sangria, solo para verlo.
# Se recorre con una pila (ciclo), no con recursion.
def imprimir_arbol(raiz, prefijo="Arbol: "):
    print(prefijo)
    pila = [(raiz, 1)]
    while len(pila) > 0:
        nodo, nivel = pila.pop()
        sangria = "    " * nivel
        if nodo.tipo == "simbolo" or nodo.tipo == "epsilon":
            print(sangria + "- " + nodo.tipo + " (" + str(nodo.valor) + ")")
        else:
            print(sangria + "- " + nodo.tipo)
        if nodo.der is not None:
            pila.append((nodo.der, nivel + 1))
        if nodo.izq is not None:
            pila.append((nodo.izq, nivel + 1))


# Recorrido
def recorrido_postorden(raiz):
    pila1 = [raiz]
    pila2 = []

    while len(pila1) > 0:
        nodo = pila1.pop()
        pila2.append(nodo)
        if nodo.izq is not None:
            pila1.append(nodo.izq)
        if nodo.der is not None:
            pila1.append(nodo.der)

    orden = []
    while len(pila2) > 0:
        orden.append(pila2.pop())

    return orden

# Paso 4
def construir_afn_desde_arbol(raiz):
    orden = recorrido_postorden(raiz)

    pila_fragmentos = []
    transiciones = []   # cada transicion es (origen, simbolo, destino)

    i = 0
    while i < len(orden):
        nodo = orden[i]

        if nodo.tipo == "simbolo":
            s1 = nuevo_estado()
            s2 = nuevo_estado()
            transiciones.append((s1, nodo.valor, s2))
            pila_fragmentos.append((s1, s2))

        elif nodo.tipo == "epsilon":
            s1 = nuevo_estado()
            s2 = nuevo_estado()
            transiciones.append((s1, "ε", s2))
            pila_fragmentos.append((s1, s2))

        elif nodo.tipo == "concat":
            frag_der = pila_fragmentos.pop()
            frag_izq = pila_fragmentos.pop()
            transiciones.append((frag_izq[1], "ε", frag_der[0]))
            pila_fragmentos.append((frag_izq[0], frag_der[1]))

        elif nodo.tipo == "or":
            frag_der = pila_fragmentos.pop()
            frag_izq = pila_fragmentos.pop()
            s1 = nuevo_estado()
            s2 = nuevo_estado()
            transiciones.append((s1, "ε", frag_izq[0]))
            transiciones.append((s1, "ε", frag_der[0]))
            transiciones.append((frag_izq[1], "ε", s2))
            transiciones.append((frag_der[1], "ε", s2))
            pila_fragmentos.append((s1, s2))

        elif nodo.tipo == "star":
            frag = pila_fragmentos.pop()
            s1 = nuevo_estado()
            s2 = nuevo_estado()
            transiciones.append((s1, "ε", frag[0]))
            transiciones.append((s1, "ε", s2))
            transiciones.append((frag[1], "ε", frag[0]))
            transiciones.append((frag[1], "ε", s2))
            pila_fragmentos.append((s1, s2))

        elif nodo.tipo == "plus":
            frag = pila_fragmentos.pop()
            s1 = nuevo_estado()
            s2 = nuevo_estado()
            transiciones.append((s1, "ε", frag[0]))
            transiciones.append((frag[1], "ε", frag[0]))
            transiciones.append((frag[1], "ε", s2))
            pila_fragmentos.append((s1, s2))

        elif nodo.tipo == "opcional":
            frag = pila_fragmentos.pop()
            s1 = nuevo_estado()
            s2 = nuevo_estado()
            transiciones.append((s1, "ε", frag[0]))
            transiciones.append((s1, "ε", s2))
            transiciones.append((frag[1], "ε", s2))
            pila_fragmentos.append((s1, s2))

        i = i + 1

    fragmento_final = pila_fragmentos.pop()
    inicio = fragmento_final[0]
    aceptacion = fragmento_final[1]

    return inicio, aceptacion, transiciones

# Paso 5
def dibujar_afn(inicio, aceptacion, transiciones, nombre_archivo):
    dibujo = Digraph(format="png")
    dibujo.attr(rankdir="LR")

    # flecha que marca cual es el estado inicial
    dibujo.node("flecha_inicio", shape="none", label="")

    # juntamos todos los nombres de estados que aparecen
    estados = []
    i = 0
    while i < len(transiciones):
        origen = transiciones[i][0]
        destino = transiciones[i][2]
        if origen not in estados:
            estados.append(origen)
        if destino not in estados:
            estados.append(destino)
        i = i + 1

    if inicio not in estados:
        estados.append(inicio)
    if aceptacion not in estados:
        estados.append(aceptacion)

    # dibujamos los estados: el de aceptacion con doble circulo
    i = 0
    while i < len(estados):
        est = estados[i]
        if est == aceptacion:
            dibujo.node(est, shape="doublecircle")
        else:
            dibujo.node(est, shape="circle")
        i = i + 1

    dibujo.edge("flecha_inicio", inicio, label="inicio")

    transiciones_unicas = []
    i = 0
    while i < len(transiciones):
        t = transiciones[i]
        if t not in transiciones_unicas:
            transiciones_unicas.append(t)
        i = i + 1

    i = 0
    while i < len(transiciones_unicas):
        t = transiciones_unicas[i]
        dibujo.edge(t[0], t[2], label=t[1])
        i = i + 1

    dibujo.render(nombre_archivo, cleanup=True)
    print("Imagen guardada como: " + nombre_archivo + ".png")


# Paso 6

# cerradura-epsilon
def cerradura_epsilon(estados_iniciales, transiciones):
    resultado = list(estados_iniciales)
    pendientes = list(estados_iniciales)

    while len(pendientes) > 0:
        actual = pendientes.pop()
        i = 0
        while i < len(transiciones):
            t = transiciones[i]
            if t[0] == actual and t[1] == "ε":
                if t[2] not in resultado:
                    resultado.append(t[2])
                    pendientes.append(t[2])
            i = i + 1

    return resultado


# mover: desde un grupo de estados, a que estados se llega consumiendo
# el simbolo indicado
def mover(estados, simbolo, transiciones):
    resultado = []
    i = 0
    while i < len(estados):
        actual = estados[i]
        j = 0
        while j < len(transiciones):
            t = transiciones[j]
            if t[0] == actual and t[1] == simbolo:
                if t[2] not in resultado:
                    resultado.append(t[2])
            j = j + 1
        i = i + 1
    return resultado


def simular_afn(inicio, aceptacion, transiciones, cadena):
    actuales = cerradura_epsilon([inicio], transiciones)

    i = 0
    while i < len(cadena):
        simbolo = cadena[i]
        siguientes = mover(actuales, simbolo, transiciones)
        actuales = cerradura_epsilon(siguientes, transiciones)
        i = i + 1

    if aceptacion in actuales:
        return True
    else:
        return False


# programa  principal

def main():
    global contador_estados

    archivo = open("expresiones.txt", "r", encoding="utf-8")
    lineas = archivo.readlines()
    archivo.close()

    indice_regex = 1
    i = 0
    while i < len(lineas):
        linea = lineas[i].strip()
        i = i + 1

        if linea == "":
            continue

        print("")
        print("Expresion regular #" + str(indice_regex) + " : " + linea)

        # reiniciamos el contador de estados para que cada AFN
        # empiece limpio desde q0
        contador_estados = 0

        con_puntos = insertar_concatenacion(linea)
        postfijo = infijo_a_postfijo(con_puntos)
        print("Postfijo: " + postfijo)

        arbol = construir_arbol(postfijo)
        imprimir_arbol(arbol)

        inicio, aceptacion, transiciones = construir_afn_desde_arbol(arbol)
        print("Estado inicial: " + inicio)
        print("Estado de aceptacion: " + aceptacion)

        nombre_imagen = "afn_" + str(indice_regex)
        dibujar_afn(inicio, aceptacion, transiciones, nombre_imagen)

        cadena_w = input("Ingrese la cadena w para probar esta expresion: ")

        if simular_afn(inicio, aceptacion, transiciones, cadena_w):
            print('La cadena "' + cadena_w + '" SI pertenece al lenguaje -> si')
        else:
            print('La cadena "' + cadena_w + '" NO pertenece al lenguaje -> no')

        indice_regex = indice_regex + 1


if __name__ == "__main__":
    main()