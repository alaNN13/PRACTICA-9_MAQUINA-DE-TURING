//Ejercicio 1 (teórico) - Algoritmo de Simulación Finita
#include <stdio.h>
#include <string.h>
#include <stdbool.h>

// 1. Definimos la estructura abstracta para que el compilador la reconozca
typedef struct {
    int estado_inicial;
} AFD;

// 2. Simulamos la inicialización de la máquina
AFD inicializar_AFD() {
    AFD maquina;
    maquina.estado_inicial = 1;
    return maquina;
}

// 3. Simulamos la existencia de transiciones (siempre true para la demostración)
bool existe_transicion(AFD M, int estado_actual, char simbolo) {
    return true; // Asumimos que el autómata está completo para esta cadena
}

// 4. Simulamos el cambio de estados para generar la salida en consola
int obtener_siguiente_estado(AFD M, int estado_actual, char simbolo) {
    if (simbolo == 'a') return 1;
    if (simbolo == 'b') return 2;
    if (simbolo == 'c') return 3;
    return estado_actual;
}

// --- LA FUNCIÓN DECISORA PRINCIPAL ---
// Retorna 'true' (SÍ) si logramos confirmar que la máquina se detiene.
bool simular_y_decidir_L43(AFD M, const char* cadena_x) {
    
    // Calculamos el límite máximo de pasos (nuestras "vías del tren")
    int longitud_x = strlen(cadena_x); 
    int estado_actual = M.estado_inicial;
    
    printf("Iniciando simulacion L43. Pasos maximos posibles: %d\n", longitud_x);
    printf("--------------------------------------------------\n");

    // El ciclo 'for' es la clave de la demostración lógica.
    for (int paso = 0; paso < longitud_x; paso++) {
        char simbolo_leido = cadena_x[paso];
        
        if (!existe_transicion(M, estado_actual, simbolo_leido)) {
            printf("Error en paso %d: Sin transicion. El AFD se detuvo.\n", paso + 1);
            return true; 
        }
        
        estado_actual = obtener_siguiente_estado(M, estado_actual, simbolo_leido);
        printf("Paso %d ejecutado: Leido '%c', Estado actual: %d\n", paso + 1, simbolo_leido, estado_actual);
    }

    printf("--------------------------------------------------\n");
    printf("Cadena agotada. El AFD se detuvo tras exactamente %d pasos.\n", longitud_x);
    printf("La maquina NO entro en bucle infinito. Lenguaje decidible.\n");
    
    return true; 
}

int main() {
    AFD mi_maquina = inicializar_AFD();
    
    // Usamos const char* para evitar el warning de ISO C++
    const char* entrada = "abacaba"; 
    
    simular_y_decidir_L43(mi_maquina, entrada);
    
    return 0;
}