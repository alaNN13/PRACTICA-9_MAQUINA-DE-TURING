import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import json
import time
import xml.etree.ElementTree as ET
import re  
from visual_automata.fa.dfa import VisualDFA

# ==========================================
# CEREBRO MATEMÁTICO: CONVERSIÓN AFD A ER 
# ==========================================
class ConvertidorAFD_ER:
    def __init__(self, datos_afd):
        estado_ini_nuevo = "Qi"
        estado_fin_nuevo = "Qf"
        final = ""
        
        self.estados = [e['id'] for e in datos_afd['estados']]
        self.transiciones = [{"origen": t["de"], "destino": t["a"], "lectura": t["lee"]} for t in datos_afd['transiciones']]
        self.inicial_original = datos_afd['inicial']
        self.finales_originales = list(datos_afd['finales'])
        
        self.estados.append(estado_ini_nuevo)
        self.estados.append(estado_fin_nuevo)
        
        self.transiciones.append({"origen": estado_ini_nuevo, "destino": self.inicial_original, "lectura": "ε"})
        
        for final in self.finales_originales:
            self.transiciones.append({"origen": final, "destino": estado_fin_nuevo, "lectura": "ε"})
            
        self.estados_a_eliminar = [e for e in self.estados if e not in (estado_ini_nuevo, estado_fin_nuevo)]

    def ejecutar_siguiente_paso(self):
        q_elim = ""
        entrantes = []
        salientes = []
        bucles = []
        str_bucle = ""
        nuevas_transiciones = []
        r1 = ""
        r3 = ""
        r1_fmt = ""
        r3_fmt = ""
        nueva_ruta = ""
        t = {}
        ent = {}
        sal = {}

        if not self.estados_a_eliminar:
            for t in self.transiciones:
                if t["origen"] == "Qi" and t["destino"] == "Qf":
                    return t["lectura"]
            return "∅"

        q_elim = self.estados_a_eliminar.pop(0)
        
        entrantes = [t for t in self.transiciones if t['destino'] == q_elim and t['origen'] != q_elim]
        salientes = [t for t in self.transiciones if t['origen'] == q_elim and t['destino'] != q_elim]
        bucles = [t for t in self.transiciones if t['origen'] == q_elim and t['destino'] == q_elim]
        
        str_bucle = f"({bucles[0]['lectura']})*" if bucles else ""
        
        for ent in entrantes:
            for sal in salientes:
                r1 = ent['lectura']
                r3 = sal['lectura']
                
                r1_fmt = r1 if len(r1) == 1 else f"({r1})"
                r3_fmt = r3 if len(r3) == 1 else f"({r3})"
                
                nueva_ruta = f"{r1_fmt}{str_bucle}{r3_fmt}".replace("ε", "")
                
                nuevas_transiciones.append({
                    "origen": ent['origen'],
                    "destino": sal['destino'],
                    "lectura": nueva_ruta if nueva_ruta else "ε"
                })
                
        self.transiciones = [t for t in self.transiciones if t['origen'] != q_elim and t['destino'] != q_elim]
        self.transiciones.extend(nuevas_transiciones)
        self._simplificar_transiciones_paralelas()
        self.estados.remove(q_elim)
        
        return f"Se eliminó el estado: {q_elim}"

    def _simplificar_transiciones_paralelas(self):
        dic_trans = {}
        trans_simplificadas = []
        clave = ()
        unidas = ""
        t = {}
        o = ""
        d = ""
        lecturas = []
        
        for t in self.transiciones:
            clave = (t["origen"], t["destino"])
            if clave not in dic_trans:
                dic_trans[clave] = []
            dic_trans[clave].append(t["lectura"])
            
        for (o, d), lecturas in dic_trans.items():
            if len(lecturas) > 1:
                unidas = " U ".join(lecturas)
                trans_simplificadas.append({"origen": o, "destino": d, "lectura": f"({unidas})"})
            else:
                trans_simplificadas.append({"origen": o, "destino": d, "lectura": lecturas[0]})
                
        self.transiciones = trans_simplificadas

# ==========================================
# CEREBRO MATEMÁTICO: MOTOR AFN / AFN-λ / MINIMIZACIÓN
# ==========================================
class MotorAutomata:
    def __init__(self, datos_json):
        estado = {}
        t = {}
        origen = ""
        destino = ""
        simbolo = ""
        
        self.inicial = datos_json.get('inicial', '')
        self.finales = set(datos_json.get('finales', []))
        self.alfabeto = set(datos_json.get('alfabeto', []))
        self.transiciones = {}
        
        for estado in datos_json.get('estados', []):
            self.transiciones[estado['id']] = {}
            
        for t in datos_json.get('transiciones', []):
            origen = t['de']
            destino = t['a']
            simbolo = t['lee']
            
            if simbolo not in self.transiciones[origen]:
                self.transiciones[origen][simbolo] = set()
            self.transiciones[origen][simbolo].add(destino)

    def clausura_lambda(self, estados_actuales):
        clausura = set(estados_actuales)
        pila = list(estados_actuales)
        estado_actual = ""
        destinos_lambda = []
        destino = ""
        
        while pila:
            estado_actual = pila.pop()
            if 'λ' in self.transiciones.get(estado_actual, {}):
                destinos_lambda = self.transiciones[estado_actual]['λ']
                for destino in destinos_lambda:
                    if destino not in clausura:
                        clausura.add(destino)
                        pila.append(destino)
        return clausura

    def mover(self, estados_actuales, simbolo):
        destinos = set()
        estado = ""
        
        for estado in estados_actuales:
            if simbolo in self.transiciones.get(estado, {}):
                destinos.update(self.transiciones[estado][simbolo])
        return destinos

    def simular_cadena_paso_a_paso(self, cadena):
        historial = []
        estados_activos = set()
        i = 0
        simbolo = ""
        estados_alcanzados = set()
        es_aceptada = False
        
        estados_activos = self.clausura_lambda({self.inicial})
        
        historial.append({
            "paso": 0,
            "simbolo": "INICIO (λ)",
            "estados_activos": sorted(list(estados_activos))
        })
        
        for i, simbolo in enumerate(cadena):
            estados_alcanzados = self.mover(estados_activos, simbolo)
            estados_activos = self.clausura_lambda(estados_alcanzados)
            
            historial.append({
                "paso": i + 1,
                "simbolo": simbolo,
                "estados_activos": sorted(list(estados_activos)) if estados_activos else ["Ø (Muerte)"]
            })
            if not estados_activos:
                break
                
        es_aceptada = bool(estados_activos.intersection(self.finales))
        return es_aceptada, historial

    def minimizar_afd(self):
        alcanzables = set([self.inicial])
        pila = [self.inicial]
        est = ""
        sim = ""
        dest = []
        estados_eliminados = set()
        f_alcanzables = set()
        nf_alcanzables = set()
        particiones = []
        cambio = True
        nuevas_particiones = []
        grupo = []
        subgrupos = {}
        estado = ""
        firma = []
        destinos = []
        destino = ""
        idx = -1
        i = 0
        p = []
        nuevas_transiciones = []
        nombres_grupos = {}
        nombre = ""
        rep = ""
        origen = ""
        
        # 1. Eliminar inalcanzables
        while pila:
            est = pila.pop()
            for sim in self.alfabeto:
                dest = list(self.transiciones.get(est, {}).get(sim, set()))
                if dest and dest[0] not in alcanzables:
                    alcanzables.add(dest[0])
                    pila.append(dest[0])

        estados_eliminados = set(self.transiciones.keys()) - alcanzables

        # 2. Inicializar particiones
        f_alcanzables = self.finales.intersection(alcanzables)
        nf_alcanzables = alcanzables - f_alcanzables

        if f_alcanzables: particiones.append(f_alcanzables)
        if nf_alcanzables: particiones.append(nf_alcanzables)

        # 3. Refinar particiones
        while cambio:
            cambio = False
            nuevas_particiones = []
            for grupo in particiones:
                if len(grupo) <= 1:
                    nuevas_particiones.append(grupo)
                    continue

                subgrupos = {}
                for estado in grupo:
                    firma = []
                    for sim in sorted(list(self.alfabeto)):
                        destinos = list(self.transiciones.get(estado, {}).get(sim, set()))
                        destino = destinos[0] if destinos else None
                        idx = -1
                        for i, p in enumerate(particiones):
                            if destino in p:
                                idx = i
                                break
                        firma.append(idx)
                    firma = tuple(firma)
                    if firma not in subgrupos:
                        subgrupos[firma] = set()
                    subgrupos[firma].add(estado)

                nuevas_particiones.extend(subgrupos.values())
                if len(subgrupos) > 1:
                    cambio = True
            particiones = nuevas_particiones

        # 4. Construir Autómata Minimizado
        for grupo in particiones:
            nombre = "q{" + ",".join(sorted(list(grupo))) + "}"
            for est in grupo:
                nombres_grupos[est] = nombre

        for grupo in particiones:
            rep = list(grupo)[0]
            origen = nombres_grupos[rep]
            for sim in sorted(list(self.alfabeto)):
                destinos = list(self.transiciones.get(rep, {}).get(sim, set()))
                if destinos:
                    dest = destinos[0]
                    nuevas_transiciones.append({
                        "de": origen,
                        "lee": sim,
                        "a": nombres_grupos[dest]
                    })

        return {
            "eliminados": estados_eliminados,
            "particiones": particiones,
            "nuevas_transiciones": nuevas_transiciones
        }
    
    def convertir_afnd_a_afd(self):
        alfabeto_real = []
        inicial_afd = frozenset()
        estados_afd = []
        pila_procesamiento = []
        transiciones_afd = []
        estado_actual = frozenset()
        sim = ""
        alcanzables = set()
        destino_clausura = frozenset()
        finales_afd = []
        est = frozenset()
        
        alfabeto_real = sorted([s for s in self.alfabeto if s != 'λ'])
        
        inicial_afd = frozenset(self.clausura_lambda({self.inicial}))
        
        estados_afd = [inicial_afd]
        pila_procesamiento = [inicial_afd]
        
        while pila_procesamiento:
            estado_actual = pila_procesamiento.pop(0)
            
            for sim in alfabeto_real:
                alcanzables = self.mover(estado_actual, sim)
                
                if not alcanzables:
                    continue 
                    
                destino_clausura = frozenset(self.clausura_lambda(alcanzables))
                
                transiciones_afd.append({
                    "de": estado_actual,
                    "lee": sim,
                    "a": destino_clausura
                })
                
                if destino_clausura not in estados_afd:
                    estados_afd.append(destino_clausura)
                    pila_procesamiento.append(destino_clausura)
                    
        finales_afd = [est for est in estados_afd if est.intersection(self.finales)]
        
        return {
            "inicial": inicial_afd,
            "estados": estados_afd,
            "transiciones": transiciones_afd,
            "finales": finales_afd,
            "alfabeto": alfabeto_real
        }

# ==========================================
# CEREBRO MATEMÁTICO: MÁQUINA DE TURING UNIVERSAL
# ==========================================
class MotorTuring:
    def __init__(self):
        self.cinta = []
        self.cabezal = 0
        self.estado_actual = "q0"
        self.transiciones = {}
        self.estado_aceptacion = "q_acept"

    def cargar_reglas(self, texto_reglas):
        self.transiciones = {}
        lineas = texto_reglas.strip().split('\n')
        for linea in lineas:
            if not linea or linea.startswith("#"): continue
            try:
                parte_izq, parte_der = linea.split('->')
                est_act, lee = [x.strip() for x in parte_izq.split(',')]
                est_sig, escribe, mov = [x.strip() for x in parte_der.split(',')]
                self.transiciones[(est_act, lee)] = (est_sig, escribe, mov)
            except Exception as e:
                print(f"Error al cargar regla: {linea} - {e}")

    def inicializar_cinta(self, cadena_inicial):
        self.cinta = list(cadena_inicial) if cadena_inicial else ["_"]
        self.cabezal = 0
        self.estado_actual = "q0"

    def paso(self):
        if self.cabezal < 0:
            self.cinta.insert(0, "_")
            self.cabezal = 0
        elif self.cabezal >= len(self.cinta):
            self.cinta.append("_")

        simbolo_actual = self.cinta[self.cabezal]
        clave = (self.estado_actual, simbolo_actual)

        if clave in self.transiciones:
            est_sig, escribe, mov = self.transiciones[clave]
            
            self.cinta[self.cabezal] = escribe
            self.estado_actual = est_sig
            
            if mov == 'R':
                self.cabezal += 1
            elif mov == 'L':
                self.cabezal -= 1
            
            if self.estado_actual == self.estado_aceptacion:
                return "Acepta"
            return "Continuar"
        else:
            return "Rechaza"

# ==========================================
# APLICACIÓN PRINCIPAL (GUI)
# ==========================================
def main():
    root = tk.Tk()

    app_state = {
        "motor": None, 
        "datos_json": None, 
        "convertidor_er": None,
        "motor_turing": MotorTuring()
    }
    
    consola = notebook = None
    lbl_alfabeto = lbl_estados = lbl_inicial = lbl_finales = None
    lbl_resultado = lbl_stats_min = lbl_stats_conv = lbl_stats_lotes = None
    lbl_er_resultado = lbl_patron = lbl_res_val = lbl_sugerencia = None
    
    tabla_transiciones = tabla_orig = tabla_mini = tabla_simulacion = None
    tabla_nuevos_estados = tabla_nuevas_trans = tabla_lotes = None
    txt_pantalla_er = btn_paso_er = None

    root.title("Simulador Avanzado AFD/AFN y Máquina de Turing")
    root.geometry("1100x800")
    
    root.update_idletasks()
    ancho_ventana = 1100
    alto_ventana = 800
    x = (root.winfo_screenwidth() // 2) - (ancho_ventana // 2)
    y = (root.winfo_screenheight() // 2) - (alto_ventana // 2)
    root.geometry(f'{ancho_ventana}x{alto_ventana}+{x}+{y}')
    root.configure(bg="#f0f2f5")

    style = ttk.Style()
    style.theme_use('clam') 
    style.configure("TFrame", background="#f0f2f5")
    style.configure("TLabel", background="#f0f2f5", font=("Segoe UI", 10))
    style.configure("Header.TLabel", font=("Segoe UI", 16, "bold"), foreground="#1a365d")
    style.configure("TButton", font=("Segoe UI", 10, "bold"), padding=6, background="#2b6cb0", foreground="white")
    style.map("TButton", background=[("active", "#2c5282")])
    style.configure("TLabelframe", background="#ffffff", borderwidth=2)
    style.configure("TLabelframe.Label", font=("Segoe UI", 11, "bold"), foreground="#2d3748", background="#ffffff")
    style.configure("Treeview", font=("Consolas", 10), rowheight=30, borderwidth=0)
    style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"), background="#e2e8f0", foreground="#1a202c")
    style.map("Treeview", background=[("selected", "#bee3f8")], foreground=[("selected", "#2b6cb0")])

    def escribir_consola(mensaje):
        if consola:
            consola.config(state=tk.NORMAL)
            consola.insert(tk.END, f"> {mensaje}\n")
            consola.see(tk.END)
            consola.config(state=tk.DISABLED)
            root.update()
            time.sleep(0.05)

    def cargar_archivo():
        nonlocal consola, lbl_alfabeto, lbl_estados, lbl_inicial, lbl_finales
        nonlocal tabla_transiciones, tabla_orig, tabla_mini, txt_pantalla_er
        nonlocal lbl_er_resultado, btn_paso_er
        
        ruta = filedialog.askopenfilename(
            title="Descubre tu Autómata", 
            filetypes=[
                ("Todos los soportados", "*.jff *.json *.xml"),
                ("Archivos JFLAP", "*.jff"),
                ("Archivos JSON", "*.json"),
                ("Archivos XML", "*.xml")
            ]
        )
        if not ruta: return
            
        try:
            consola.config(state=tk.NORMAL)
            consola.delete(1.0, tk.END)
            consola.config(state=tk.DISABLED)
            
            escribir_consola(f"Iniciando análisis del archivo: {ruta.split('/')[-1]}...")
            
            if ruta.endswith('.json'):
                with open(ruta, 'r', encoding='utf-8') as f:
                    datos = json.load(f)
                escribir_consola("JSON descifrado con éxito.")
                
            elif ruta.endswith('.jff') or ruta.endswith('.xml'):
                escribir_consola("Detectado formato XML/JFLAP. Parseando nodos...")
                tree = ET.parse(ruta)
                root_xml = tree.getroot()
                automaton = root_xml.find('automaton')
                
                datos = {
                    'estados': [],
                    'transiciones': [],
                    'inicial': '',
                    'finales': [],
                    'alfabeto': set()
                }
                
                for state in automaton.findall('state'):
                    id_est = state.get('id')
                    nom = state.get('name')
                    datos['estados'].append({'id': id_est, 'nombre': nom})
                    if state.find('initial') is not None: datos['inicial'] = id_est
                    if state.find('final') is not None: datos['finales'].append(id_est)
                        
                for trans in automaton.findall('transition'):
                    orig = trans.find('from').text
                    dest = trans.find('to').text
                    rd_tag = trans.find('read')
                    lee = rd_tag.text if rd_tag is not None and rd_tag.text else 'λ'
                    datos['transiciones'].append({'de': orig, 'lee': lee, 'a': dest})
                    if lee != 'λ': datos['alfabeto'].add(lee)
                        
                datos['alfabeto'] = list(datos['alfabeto'])
                escribir_consola("Archivo JFLAP traducido a modelo lógico.")

            app_state["datos_json"] = datos
            app_state["motor"] = MotorAutomata(datos)
            
            lbl_alfabeto.config(text=f"Σ = {{ {', '.join(datos.get('alfabeto', []))} }}")
            nombres_ests = [e['nombre'] for e in datos.get('estados', [])]
            lbl_estados.config(text=f"Q = {{ {', '.join(nombres_ests)} }}")
            lbl_inicial.config(text=f"q0 = {datos.get('inicial', '')}")
            lbl_finales.config(text=f"F = {{ {', '.join(datos.get('finales', []))} }}")
            
            for item in tabla_transiciones.get_children(): tabla_transiciones.delete(item)
            for i, t in enumerate(datos.get("transiciones", [])):
                tag = 'par' if i % 2 == 0 else 'impar'
                tabla_transiciones.insert("", tk.END, values=(f"δ({t['de']}, {t['lee']})", "→", t["a"]), tags=(tag,))
            
            for item in tabla_orig.get_children(): tabla_orig.delete(item)
            for item in tabla_mini.get_children(): tabla_mini.delete(item)
            lbl_stats_min.config(text="Esperando ejecución...")

            app_state["convertidor_er"] = None
            txt_pantalla_er.config(state=tk.NORMAL)
            txt_pantalla_er.delete(1.0, tk.END)
            txt_pantalla_er.config(state=tk.DISABLED)
            lbl_er_resultado.config(text="Expresión Regular Resultante: [Esperando...]", foreground="#2b6cb0")
            btn_paso_er.config(state=tk.DISABLED)

            escribir_consola("¡Autómata ensamblado y listo para simular!")
            messagebox.showinfo("Éxito", "El autómata ha sido cargado.")
            
        except Exception as e:
            escribir_consola(f"[ERROR CRÍTICO] {str(e)}")
            messagebox.showerror("Error", "Archivo inválido o formato incorrecto.")

    header_frame = ttk.Frame(root, padding=15)
    header_frame.pack(fill='x')
    ttk.Label(header_frame, text="Suite de Simulación: Autómatas y Máquina de Turing", style="Header.TLabel").pack()
    
    notebook = ttk.Notebook(root)
    notebook.pack(fill='both', expand=True, padx=20, pady=(0, 20))

    # --- PESTAÑAS 1 a 7 (MANTENIDAS EXACTAMENTE IGUAL) ---
    tab1 = tk.Frame(notebook, bg="#f0f2f5")
    notebook.add(tab1, text="Definición y Carga ")

    panel_izq = ttk.Frame(tab1)
    panel_izq.pack(side=tk.LEFT, fill='y', padx=15, pady=15)
    ttk.Button(panel_izq, text="🔍 Explorar Archivo", command=cargar_archivo).pack(fill='x', pady=(0, 15), ipady=5)

    def visualizar_grafo():
        if not app_state.get("datos_json"):
            messagebox.showwarning("Alto", "Carga un autómata primero.")
            return
        datos = app_state["datos_json"]
        estados = {e['id'] for e in datos.get('estados', [])}
        alfabeto = set(datos.get('alfabeto', [])) - {'λ'}
        inicial = datos.get('inicial', '')
        finales = set(datos.get('finales', []))
        trans_graf = {est: {} for est in estados}
        for t in datos.get('transiciones', []):
            if t['lee'] != 'λ': trans_graf[t['de']][t['lee']] = t['a']
        try:
            dfa_v = VisualDFA(states=estados, input_symbols=alfabeto, transitions=trans_graf, initial_state=inicial, final_states=finales)
            dfa_v.show_diagram(view=True)
        except Exception as e:
            messagebox.showerror("Error", f"Falta Graphviz en PATH.\nDetalle: {e}")

    ttk.Button(panel_izq, text="👁 Visualizar Autómata (Grafo)", command=visualizar_grafo).pack(fill='x', pady=(0, 15), ipady=5)

    frame_info = ttk.LabelFrame(panel_izq, text=" 5 Tuplas del Autómata ")
    frame_info.pack(fill='both', expand=True)
    ttk.Label(frame_info, text="Alfabeto:", font=("Segoe UI", 9, "italic")).pack(anchor='w', padx=10, pady=(10,0))
    lbl_alfabeto = ttk.Label(frame_info, text="Σ = { }", font=("Consolas", 12, "bold"), foreground="#2b6cb0")
    lbl_alfabeto.pack(anchor='w', padx=10)
    ttk.Label(frame_info, text="Estados:", font=("Segoe UI", 9, "italic")).pack(anchor='w', padx=10, pady=(10,0))
    lbl_estados = ttk.Label(frame_info, text="Q = { }", font=("Consolas", 11, "bold"), foreground="#2b6cb0")
    lbl_estados.pack(anchor='w', padx=10)
    ttk.Label(frame_info, text="Estado Inicial:", font=("Segoe UI", 9, "italic")).pack(anchor='w', padx=10, pady=(10,0))
    lbl_inicial = ttk.Label(frame_info, text="q0 = ", font=("Consolas", 12, "bold"), foreground="#38a169")
    lbl_inicial.pack(anchor='w', padx=10)
    ttk.Label(frame_info, text="Estados Finales:", font=("Segoe UI", 9, "italic")).pack(anchor='w', padx=10, pady=(10,0))
    lbl_finales = ttk.Label(frame_info, text="F = { }", font=("Consolas", 12, "bold"), foreground="#e53e3e")
    lbl_finales.pack(anchor='w', padx=10, pady=(0, 10))

    panel_der = ttk.Frame(tab1)
    panel_der.pack(side=tk.RIGHT, fill='both', expand=True, padx=15, pady=15)
    frame_tabla = ttk.LabelFrame(panel_der, text=" Función de Transición ")
    frame_tabla.pack(fill='both', expand=True, pady=(0, 10))
    tabla_transiciones = ttk.Treeview(frame_tabla, columns=("origen", "flecha", "destino"), show="headings")
    tabla_transiciones.heading("origen", text="Estado + Lectura"); tabla_transiciones.heading("flecha", text=""); tabla_transiciones.heading("destino", text="Destino")
    tabla_transiciones.column("origen", anchor='center', width=200); tabla_transiciones.column("flecha", anchor='center', width=50); tabla_transiciones.column("destino", anchor='center', width=150)
    scroll_tabla = ttk.Scrollbar(frame_tabla, orient=tk.VERTICAL, command=tabla_transiciones.yview)
    tabla_transiciones.configure(yscroll=scroll_tabla.set); scroll_tabla.pack(side=tk.RIGHT, fill=tk.Y); tabla_transiciones.pack(fill='both', expand=True, padx=2, pady=2)
    tabla_transiciones.tag_configure('par', background='#f7fafc'); tabla_transiciones.tag_configure('impar', background='#ffffff')

    frame_consola = ttk.LabelFrame(panel_der, text=" Consola ")
    frame_consola.pack(fill='x')
    consola = tk.Text(frame_consola, height=6, bg="#1a202c", fg="#48bb78", font=("Consolas", 10), state=tk.DISABLED)
    consola.pack(fill='both', expand=True, padx=2, pady=2)

    # --- PESTAÑA 2: SIMULACIÓN ---
    tab2 = tk.Frame(notebook, bg="#f0f2f5")
    notebook.add(tab2, text="Simulación Paso a Paso ")
    frame_entrada = ttk.Frame(tab2, padding=20); frame_entrada.pack(fill='x')
    ttk.Label(frame_entrada, text="Ingresa la cadena:", font=("Segoe UI", 12, "bold")).pack(side=tk.LEFT, padx=(0, 10))
    entry_cadena = ttk.Entry(frame_entrada, font=("Consolas", 14), width=30); entry_cadena.pack(side=tk.LEFT, padx=10)
    
    def ejecutar_simulacion():
        nonlocal lbl_resultado, tabla_simulacion
        if not app_state["motor"]: return
        cadena = entry_cadena.get()
        for item in tabla_simulacion.get_children(): tabla_simulacion.delete(item)
        es_acep, hist = app_state["motor"].simular_cadena_paso_a_paso(cadena)
        for p in hist:
            est_fmt = f"{{ {', '.join(p['estados_activos'])} }}"
            tag = 'par' if p['paso'] % 2 == 0 else 'impar'
            tabla_simulacion.insert("", tk.END, values=(p['paso'], p['simbolo'], est_fmt), tags=(tag,))
        if es_acep: lbl_resultado.config(text="CADENA ACEPTADA", foreground="#38a169")
        else: lbl_resultado.config(text="CADENA RECHAZADA", foreground="#e53e3e")

    ttk.Button(frame_entrada, text="⚡ Ejecutar", command=ejecutar_simulacion).pack(side=tk.LEFT, padx=10, ipady=4)
    lbl_resultado = ttk.Label(tab2, text="ESPERANDO CADENA...", font=("Segoe UI", 20, "bold"), foreground="#718096"); lbl_resultado.pack(pady=10)
    frame_recorrido = ttk.LabelFrame(tab2, text=" Trazabilidad de Ramificaciones "); frame_recorrido.pack(fill='both', expand=True, padx=20, pady=(0, 20))
    tabla_simulacion = ttk.Treeview(frame_recorrido, columns=("paso", "simbolo", "estados"), show="headings")
    tabla_simulacion.heading("paso", text="Paso"); tabla_simulacion.heading("simbolo", text="Símbolo"); tabla_simulacion.heading("estados", text="Estados Activos")
    tabla_simulacion.column("paso", anchor='center', width=80); tabla_simulacion.column("simbolo", anchor='center', width=150); tabla_simulacion.column("estados", anchor='center', width=500)
    scroll_sim = ttk.Scrollbar(frame_recorrido, orient=tk.VERTICAL, command=tabla_simulacion.yview)
    tabla_simulacion.configure(yscroll=scroll_sim.set); scroll_sim.pack(side=tk.RIGHT, fill=tk.Y); tabla_simulacion.pack(fill='both', expand=True, padx=2, pady=2)

    # --- PESTAÑA 3: MINIMIZACIÓN LADO A LADO ---
    tab3 = tk.Frame(notebook, bg="#f0f2f5")
    notebook.add(tab3, text="Minimización y Reducción ")
    frame_controles_min = ttk.Frame(tab3, padding=15); frame_controles_min.pack(fill='x')

    def ejecutar_minimizacion():
        if not app_state["motor"]: return messagebox.showwarning("Alto", "Carga un autómata primero.")
        for item in tabla_orig.get_children(): tabla_orig.delete(item)
        for item in tabla_mini.get_children(): tabla_mini.delete(item)
        for i, t in enumerate(app_state["datos_json"]["transiciones"]):
            tag = 'par' if i % 2 == 0 else 'impar'
            tabla_orig.insert("", tk.END, values=(t["de"], "→", t["a"]), tags=(tag,))
        resultado = app_state["motor"].minimizar_afd()
        for i, t in enumerate(resultado["nuevas_transiciones"]):
            tag = 'par' if i % 2 == 0 else 'impar'
            tabla_mini.insert("", tk.END, values=(t["de"], f"--({t['lee']})-->", t["a"]), tags=(tag,))
        estados_orig = len(app_state["motor"].transiciones)
        estados_nuevos = len(resultado["particiones"])
        lbl_stats_min.config(text=f"Estados Originales: {estados_orig} | Minimizados: {estados_nuevos} | Inalcanzables Eliminados: {len(resultado['eliminados'])}")

    ttk.Button(frame_controles_min, text="✂️ Ejecutar Algoritmo Hopcroft", command=ejecutar_minimizacion).pack(side=tk.LEFT, padx=10, ipady=4)
    lbl_stats_min = ttk.Label(frame_controles_min, text="Esperando ejecución...", font=("Segoe UI", 11, "bold"), foreground="#2b6cb0")
    lbl_stats_min.pack(side=tk.LEFT, padx=20)
    frame_tablas_min = ttk.Frame(tab3, padding=10); frame_tablas_min.pack(fill='both', expand=True)
    frame_orig = ttk.LabelFrame(frame_tablas_min, text=" Grafo Original "); frame_orig.pack(side=tk.LEFT, fill='both', expand=True, padx=5)
    tabla_orig = ttk.Treeview(frame_orig, columns=("origen", "flecha", "destino"), show="headings"); tabla_orig.heading("origen", text="Origen"); tabla_orig.heading("flecha", text=""); tabla_orig.heading("destino", text="Destino"); tabla_orig.pack(fill='both', expand=True, padx=2, pady=2)
    frame_mini = ttk.LabelFrame(frame_tablas_min, text=" Grafo Minimizado "); frame_mini.pack(side=tk.RIGHT, fill='both', expand=True, padx=5)
    tabla_mini = ttk.Treeview(frame_mini, columns=("origen", "flecha", "destino"), show="headings"); tabla_mini.heading("origen", text="Origen Fusionado"); tabla_mini.heading("flecha", text=""); tabla_mini.heading("destino", text="Destino Fusionado"); tabla_mini.pack(fill='both', expand=True, padx=2, pady=2)

    # --- PESTAÑA 4: CONVERSIÓN AFND -> AFD ---
    tab4 = tk.Frame(notebook, bg="#f0f2f5")
    notebook.add(tab4, text="Conversión a AFD (Subconjuntos) ")
    frame_controles_conv = ttk.Frame(tab4, padding=15); frame_controles_conv.pack(fill='x')

    def ejecutar_conversion():
        if not app_state["motor"]: return messagebox.showwarning("Alto", "Carga un autómata primero.")
        for item in tabla_nuevos_estados.get_children(): tabla_nuevos_estados.delete(item)
        for item in tabla_nuevas_trans.get_children(): tabla_nuevas_trans.delete(item)
        resultado = app_state["motor"].convertir_afnd_a_afd()
        for est in resultado["estados"]:
            es_inicial = "SÍ" if est == resultado["inicial"] else "No"
            es_final = "SÍ" if est in resultado["finales"] else "No"
            tag = 'final' if es_final == "SÍ" else 'normal'
            tabla_nuevos_estados.insert("", tk.END, values=(f"{{ {', '.join(sorted(list(est)))} }}" if est else "Ø", es_inicial, es_final), tags=(tag,))
        for i, t in enumerate(resultado["transiciones"]):
            tag = 'par' if i % 2 == 0 else 'impar'
            tabla_nuevas_trans.insert("", tk.END, values=(f"{{ {', '.join(sorted(list(t['de'])))} }}", f"--({t['lee']})-->", f"{{ {', '.join(sorted(list(t['a'])))} }}"), tags=(tag,))
        lbl_stats_conv.config(text=f"Proceso completado. Se generaron {len(resultado['estados'])} estados deterministas.")

    ttk.Button(frame_controles_conv, text="🔄 Ejecutar Algoritmo de Subconjuntos", command=ejecutar_conversion).pack(side=tk.LEFT, padx=10, ipady=4)
    lbl_stats_conv = ttk.Label(frame_controles_conv, text="Esperando ejecución...", font=("Segoe UI", 11, "bold"), foreground="#2b6cb0"); lbl_stats_conv.pack(side=tk.LEFT, padx=20)
    frame_tablas_conv = ttk.Frame(tab4, padding=10); frame_tablas_conv.pack(fill='both', expand=True)
    frame_est_conv = ttk.LabelFrame(frame_tablas_conv, text=" Determinación de Estados AFD "); frame_est_conv.pack(side=tk.LEFT, fill='both', expand=True, padx=5)
    tabla_nuevos_estados = ttk.Treeview(frame_est_conv, columns=("nombre", "inicial", "final"), show="headings"); tabla_nuevos_estados.heading("nombre", text="Nuevo Estado"); tabla_nuevos_estados.heading("inicial", text="¿Es Inicial?"); tabla_nuevos_estados.heading("final", text="¿Aceptación?"); tabla_nuevos_estados.pack(fill='both', expand=True, padx=2, pady=2); tabla_nuevos_estados.tag_configure('final', background='#e6ffed', foreground='#22543d')
    frame_trans_conv = ttk.LabelFrame(frame_tablas_conv, text=" Nueva Tabla de Transiciones AFD "); frame_trans_conv.pack(side=tk.RIGHT, fill='both', expand=True, padx=5)
    tabla_nuevas_trans = ttk.Treeview(frame_trans_conv, columns=("origen", "flecha", "destino"), show="headings"); tabla_nuevas_trans.heading("origen", text="Estado Origen"); tabla_nuevas_trans.heading("flecha", text=""); tabla_nuevas_trans.heading("destino", text="Estado Destino"); tabla_nuevas_trans.pack(fill='both', expand=True, padx=2, pady=2)

    # --- PESTAÑA 5: PRUEBAS MÚLTIPLES ---
    tab5 = tk.Frame(notebook, bg="#f0f2f5"); notebook.add(tab5, text=" Pruebas Múltiples ")
    frame_controles_lotes = ttk.Frame(tab5, padding=15); frame_controles_lotes.pack(fill='x')

    def cargar_y_probar_lote():
        if not app_state["motor"]: return messagebox.showwarning("Alto", "Carga un autómata en la Pestaña 1 primero.")
        ruta = filedialog.askopenfilename(title="Selecciona el archivo de cadenas (.txt)", filetypes=[("Archivos de texto", "*.txt")])
        if not ruta: return
        for item in tabla_lotes.get_children(): tabla_lotes.delete(item)
        try:
            with open(ruta, 'r', encoding='utf-8') as f: cadenas = [linea.strip() for linea in f if linea.strip()] 
            aceptadas = rechazadas = 0
            for i, cadena in enumerate(cadenas):
                cad_p = "" if cadena.lower() in ["lambda", "λ", "epsilon"] else cadena
                es_acep, _ = app_state["motor"].simular_cadena_paso_a_paso(cad_p)
                if es_acep: aceptadas += 1; tag = 'aceptada'
                else: rechazadas += 1; tag = 'rechazada'
                tabla_lotes.insert("", tk.END, values=(i+1, cadena if cad_p else "λ (Cadena Vacía)", "Aceptada" if es_acep else "Rechazada"), tags=(tag,))
            lbl_stats_lotes.config(text=f"Total Evaluadas: {len(cadenas)} | Aceptadas: {aceptadas} | Rechazadas: {rechazadas}")
        except Exception as e: messagebox.showerror("Error", f"No se pudo procesar el archivo:\n{e}")

    ttk.Button(frame_controles_lotes, text="Cargar Archivo .TXT y Evaluar", command=cargar_y_probar_lote).pack(side=tk.LEFT, padx=10, ipady=4)
    lbl_stats_lotes = ttk.Label(frame_controles_lotes, text="Esperando archivo...", font=("Segoe UI", 11, "bold"), foreground="#2b6cb0"); lbl_stats_lotes.pack(side=tk.LEFT, padx=20)
    frame_tabla_lotes = ttk.LabelFrame(tab5, text=" Informe de Evaluación por Lotes "); frame_tabla_lotes.pack(fill='both', expand=True, padx=20, pady=(0, 20))
    tabla_lotes = ttk.Treeview(frame_tabla_lotes, columns=("num", "cadena", "resultado"), show="headings"); tabla_lotes.heading("num", text="#"); tabla_lotes.heading("cadena", text="Cadena Evaluada"); tabla_lotes.heading("resultado", text="Resultado Final"); tabla_lotes.pack(fill='both', expand=True, padx=2, pady=2)
    tabla_lotes.tag_configure('aceptada', background='#e6ffed', foreground='#22543d'); tabla_lotes.tag_configure('rechazada', background='#fff5f5', foreground='#9b2c2c')

    # --- PESTAÑA 6: CONVERSIÓN AFD -> ER ---
    tab6 = tk.Frame(notebook, bg="#f0f2f5"); notebook.add(tab6, text=" Conversión AFD a ER ")
    frame_controles_er = ttk.Frame(tab6, padding=15); frame_controles_er.pack(fill='x')
    marco_visual_er = ttk.LabelFrame(tab6, text=" Proceso de Eliminación de Estados ", padding="10"); marco_visual_er.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 10))
    txt_pantalla_er = tk.Text(marco_visual_er, height=15, state=tk.DISABLED, font=("Consolas", 11), bg="#1a202c", fg="#63b3ed"); txt_pantalla_er.pack(fill=tk.BOTH, expand=True)
    lbl_er_resultado = ttk.Label(tab6, text="Expresión Regular Resultante: [Esperando...]", font=("Segoe UI", 14, "bold"), foreground="#2b6cb0"); lbl_er_resultado.pack(pady=10)

    def iniciar_conversion_er():
        if not app_state["datos_json"]: return messagebox.showwarning("Alto", "Carga un autómata en la Pestaña 1 primero.")
        app_state["convertidor_er"] = ConvertidorAFD_ER(app_state["datos_json"])
        txt_pantalla_er.config(state=tk.NORMAL); txt_pantalla_er.delete(1.0, tk.END); txt_pantalla_er.insert(tk.END, f"=== Iniciando Conversión ===\nEstados a eliminar: {app_state['convertidor_er'].estados_a_eliminar}\n"); txt_pantalla_er.config(state=tk.DISABLED)
        btn_paso_er.config(state=tk.NORMAL); lbl_er_resultado.config(text="Expresión Regular Resultante: [En proceso...]", foreground="#2b6cb0")

    def accion_paso_siguiente_er():
        motor_er = app_state["convertidor_er"]
        if motor_er:
            if motor_er.estados_a_eliminar:
                res = motor_er.ejecutar_siguiente_paso()
                txt_pantalla_er.config(state=tk.NORMAL); txt_pantalla_er.insert(tk.END, f"\n--- {res} ---\n"); txt_pantalla_er.config(state=tk.DISABLED)
            else:
                er_final = motor_er.ejecutar_siguiente_paso()
                lbl_er_resultado.config(text=f"Expresión Regular Resultante: {er_final}", foreground="#38a169"); btn_paso_er.config(state=tk.DISABLED)

    ttk.Button(frame_controles_er, text=" Iniciar con AFD Actual", command=iniciar_conversion_er).pack(side=tk.LEFT, padx=10, ipady=4)
    btn_paso_er = ttk.Button(frame_controles_er, text=" Eliminar Siguiente Estado", command=accion_paso_siguiente_er, state=tk.DISABLED); btn_paso_er.pack(side=tk.LEFT, padx=10, ipady=4)

    # --- PESTAÑA 7: APLICACIÓN PRÁCTICA ---
    tab7 = tk.Frame(notebook, bg="#f0f2f5"); notebook.add(tab7, text=" Casos de Uso (Validadores) ")
    frame_controles_val = ttk.Frame(tab7, padding=15); frame_controles_val.pack(fill='x')
    ttk.Label(frame_controles_val, text="Selecciona el Validador:", font=("Segoe UI", 11, "bold")).pack(side=tk.LEFT, padx=(0, 10))
    combo_val = ttk.Combobox(frame_controles_val, values=["Correo Electrónico", "Teléfono Nacional", "Contraseña Segura"], state="readonly", width=25, font=("Consolas", 11)); combo_val.current(0); combo_val.pack(side=tk.LEFT, padx=10)
    marco_ingreso = ttk.Frame(tab7, padding=20); marco_ingreso.pack(fill='x')
    ttk.Label(marco_ingreso, text="Texto a Validar:", font=("Segoe UI", 12, "bold")).pack(side=tk.LEFT, padx=(0, 10))
    entry_val = ttk.Entry(marco_ingreso, font=("Consolas", 14), width=40); entry_val.pack(side=tk.LEFT, padx=10)
    marco_resultados = ttk.LabelFrame(tab7, text=" Resultados y Retroalimentación ", padding="15"); marco_resultados.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 20))
    lbl_patron = ttk.Label(marco_resultados, text="Expresión Regular:", font=("Consolas", 12), foreground="#2b6cb0"); lbl_patron.pack(anchor='w', pady=5)
    lbl_res_val = ttk.Label(marco_resultados, text="Esperando entrada...", font=("Segoe UI", 16, "bold")); lbl_res_val.pack(anchor='w', pady=10)
    lbl_sugerencia = ttk.Label(marco_resultados, text="", font=("Segoe UI", 11, "italic"), foreground="#4a5568"); lbl_sugerencia.pack(anchor='w', pady=5)

    def ejecutar_validacion():
        tipo = combo_val.get(); texto = entry_val.get()
        if tipo == "Correo Electrónico": patron = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"; sug = "Faltan componentes. Formato: usuario@dominio.com"
        elif tipo == "Teléfono Nacional": patron = r"^\d{10}$"; sug = "Debe contener 10 dígitos numéricos consecutivos."
        else: patron = r"^(?=.*[A-Z])(?=.*\d)[A-Za-z\d@$!%*?&]{8,}$"; sug = "Mínimo 8 caracteres, 1 mayúscula y 1 número."
        lbl_patron.config(text=f"Expresión Regular: {patron}")
        if bool(re.match(patron, texto)): lbl_res_val.config(text="✓ TEXTO VÁLIDO", foreground="#38a169"); lbl_sugerencia.config(text="Patrón cumplido.")
        else: lbl_res_val.config(text="✗ TEXTO INVÁLIDO", foreground="#e53e3e"); lbl_sugerencia.config(text=sug)

    ttk.Button(marco_ingreso, text=" Validar Entrada", command=ejecutar_validacion).pack(side=tk.LEFT, padx=10, ipady=4)

    # ==========================================
    # PESTAÑA 8: MÁQUINA DE TURING UNIVERSAL
    # ==========================================
    tab8 = tk.Frame(notebook, bg="#f0f2f5")
    notebook.add(tab8, text=" Simulador MTU (Universal) ")

    frame_config = ttk.LabelFrame(tab8, text=" Definición de Transiciones (La MT a simular) ", padding=10)
    frame_config.pack(fill='x', padx=20, pady=10)

    ttk.Label(frame_config, text="Formato: estado_actual, lee -> estado_siguiente, escribe, movimiento (L/R/S)\nEjemplo Inversor: q0, 0 -> q0, 1, R").pack(anchor='w')
    
    text_reglas = tk.Text(frame_config, height=6, font=("Consolas", 11), bg="#1a202c", fg="#cbd5e0")
    text_reglas.pack(fill='x', pady=5)
    # Reglas por defecto: Inversor de bits
    text_reglas.insert(tk.END, "q0, 0 -> q0, 1, R\nq0, 1 -> q0, 0, R\nq0, _ -> q_acept, _, S")

    frame_turing_ctrl = ttk.Frame(tab8, padding=10)
    frame_turing_ctrl.pack(fill='x')

    ttk.Label(frame_turing_ctrl, text="Cinta (Entrada):", font=("Segoe UI", 12, "bold")).pack(side=tk.LEFT, padx=(0, 10))
    entry_turing = ttk.Entry(frame_turing_ctrl, font=("Consolas", 14), width=20)
    entry_turing.pack(side=tk.LEFT, padx=10)
    entry_turing.insert(0, "0101")

    lbl_turing_estado = ttk.Label(tab8, text="Estado Actual: --", font=("Segoe UI", 16, "bold"), foreground="#2b6cb0")
    lbl_turing_estado.pack(pady=5)

    canvas_cinta = tk.Canvas(tab8, height=120, bg="#ffffff", relief="sunken", borderwidth=2)
    canvas_cinta.pack(fill='x', padx=20, pady=10)

    def dibujar_cinta():
        canvas_cinta.delete("all")
        motor_t = app_state["motor_turing"]
        
        lbl_turing_estado.config(text=f"Estado Actual: {motor_t.estado_actual}", foreground="#2b6cb0")
        
        x_inicio = 50
        ancho_celda = 60
        alto_celda = 60
        
        for i, simbolo in enumerate(motor_t.cinta):
            x1 = x_inicio + (i * ancho_celda)
            y1 = 30
            x2 = x1 + ancho_celda
            y2 = y1 + alto_celda
            
            color_fondo = "#c6f6d5" if i == motor_t.cabezal else "#ffffff"
            grosor = 3 if i == motor_t.cabezal else 1
            
            canvas_cinta.create_rectangle(x1, y1, x2, y2, fill=color_fondo, outline="#2d3748", width=grosor)
            canvas_cinta.create_text(x1 + 30, y1 + 30, text=simbolo, font=("Consolas", 18, "bold"))
            
            if i == motor_t.cabezal:
                canvas_cinta.create_polygon(x1 + 20, y2 + 20, x1 + 40, y2 + 20, x1 + 30, y2 + 5, fill="#e53e3e")
                canvas_cinta.create_text(x1 + 30, y2 + 30, text="Cabezal", font=("Segoe UI", 9, "bold"), fill="#e53e3e")

    def turing_iniciar():
        motor_t = app_state["motor_turing"]
        motor_t.cargar_reglas(text_reglas.get("1.0", tk.END))
        motor_t.inicializar_cinta(entry_turing.get())
        dibujar_cinta()

    def turing_paso():
        motor_t = app_state["motor_turing"]
        resultado = motor_t.paso()
        dibujar_cinta()
        
        if resultado == "Acepta":
            lbl_turing_estado.config(text=f"¡HALT! (Aceptación en {motor_t.estado_actual})", foreground="#38a169")
        elif resultado == "Rechaza":
            lbl_turing_estado.config(text=f"CRASH (Sin transición para {motor_t.estado_actual})", foreground="#e53e3e")

    ttk.Button(frame_turing_ctrl, text="⚙️ Cargar MT en Cinta", command=turing_iniciar).pack(side=tk.LEFT, padx=10)
    ttk.Button(frame_turing_ctrl, text="⏭️ Siguiente Paso (Trace)", command=turing_paso).pack(side=tk.LEFT, padx=10)

    root.mainloop()

if __name__ == "__main__":
    main()