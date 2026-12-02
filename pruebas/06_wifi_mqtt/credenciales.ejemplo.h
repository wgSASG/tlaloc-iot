// Copia este archivo como credenciales.h (misma carpeta) y pon tus redes.
#pragma once
struct Red { const char* nombre; const char* clave; const char* servidor; };   // servidor = IP que imprime el servidor
const Red REDES[] = {
  {"TU_RED_1",     "TU_CLAVE_1",      "192.168.1.10"},    // red 1 → computadora con el servidor
  {"TU_RED_2",     "TU_CLAVE_2",      "192.168.1.11"},   // red 2 → otra computadora
};
