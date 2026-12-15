# Viajes Aventura

**Viajes Aventura** es una aplicación de terminal desarrollada en Python para administrar los servicios de una agencia de viajes. Permite organizar destinos y paquetes turísticos, programar salidas, gestionar reservas y consultar el seguimiento de los pasajeros.

El sistema utiliza programación orientada a objetos y una arquitectura por capas. Dispone de dos perfiles de acceso: **administrador** y **cliente**.

## Funcionalidades

**Administrador**

- Gestiona países, destinos y paquetes turísticos.
- Organiza los destinos de cada paquete y programa salidas con fechas, precios y cupos.
- Consulta reservas y pasajeros, incluidos filtros por paquete, período y estado.
- Actualiza el avance de las etapas de viaje y consulta el historial de modificaciones.

**Cliente**

- Crea una cuenta e inicia sesión con su correo electrónico.
- Consulta paquetes y salidas disponibles.
- Realiza reservas para uno o varios pasajeros mediante un pago simulado.
- Revisa sus reservas, itinerarios y avances de viaje.
- Cancela reservas cuando las condiciones del sistema lo permiten.

Los formularios validan la información ingresada. Si un dato es incorrecto, se solicita nuevamente el mismo campo. Para abandonar un formulario, se puede escribir **`CANCELAR`**.

## Requisitos

- **Python 3.10 o superior**.
- Acceso a una terminal, como PowerShell o Símbolo del sistema.
- **SQLite** (incluido con Python) o un servidor **MySQL** instalado y configurado.
- Las dependencias indicadas en `requirements.txt`.

## Instalación

1. Descarga o clona el repositorio y abre una terminal en la carpeta principal del proyecto, donde está `requirements.txt`.
2. Crea un entorno virtual e instala las dependencias.

**Windows (PowerShell):**

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r .\requirements.txt
```

**Linux o macOS:**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

3. Crea un archivo llamado **`.env`** en la carpeta principal, tomando `.env.example` como referencia.
4. Configura **un solo motor de base de datos**, SQLite o MySQL, como se indica a continuación.
5. Ejecuta el programa desde la carpeta principal:

```bash
python src/main.py
```

En algunos equipos con Linux o macOS, el comando de ejecución es `python3 src/main.py`.

## Configuración del archivo `.env`

El archivo **`.env.example`** muestra las dos alternativas disponibles. Cada integrante debe crear su propio archivo **`.env`**, con **una sola configuración activa**. No deben copiarse los dos bloques al mismo tiempo, porque repiten `DB_ENGINE` y `DB_NAME`.

### Opción 1: SQLite

Contenido del archivo `.env`:

```dotenv
DB_ENGINE=sqlite
DB_NAME=viajes_aventura.db
```

SQLite crea el archivo `viajes_aventura.db` en la carpeta principal del proyecto cuando se inicia la aplicación, si todavía no existe. No requiere instalar un servidor de base de datos.

### Opción 2: MySQL

Primero, crea una base de datos vacía en tu servidor MySQL, por ejemplo:

```sql
CREATE DATABASE viajes_aventura CHARACTER SET utf8mb4;
```

Después, configura tu `.env` con los datos reales de acceso:

```dotenv
DB_ENGINE=mysql
DB_HOST=localhost
DB_PORT=3306
DB_NAME=viajes_aventura
DB_USER=tu_usuario
DB_PASSWORD=tu_contrasena
```

El usuario de MySQL debe tener permisos para crear y utilizar las tablas de esa base de datos.

**Importante:** `.env` contiene información local y no debe subirse al repositorio. El archivo `.env.example` sí se conserva como plantilla, sin credenciales personales.

## Primer inicio

Al ejecutar `src/main.py`, el sistema crea las tablas necesarias y verifica los datos iniciales.

- Si todavía no existe un administrador, solicita crear su cuenta mediante la terminal.
- La aplicación carga los ejemplos al inicializar una base sin destinos, paquetes ni clientes. En los siguientes arranques verifica el esquema y los datos de referencia.
- Las reservas nuevas guardan el tipo de documento. En reservas antiguas se conserva el número registrado y el tipo queda sin asignar hasta contar con ese dato.

## Reglas de las reservas y salidas

- El RUT se valida con módulo 11 y se guarda con puntos y guion. Un mismo documento solo puede ocupar un cupo confirmado por salida.
- Una salida nueva debe comenzar hoy o más adelante. Cada paquete admite una salida por combinación de fecha de inicio y término. Las salidas con destinos desactivados dejan de estar disponibles para reservar.
- Para registrar el avance, primero inicia la salida y luego cierra las etapas de cada pasajero en orden. Una salida completada o cancelada es definitiva. Al cancelar una salida se cancelan sus reservas confirmadas y sus etapas pendientes.

No es necesario agregar variables adicionales al `.env` para la semilla ni para el pago simulado. Los pagos no realizan cobros reales.

## Organización del proyecto

```text
src/
├── main.py
├── complementos/   Validaciones y utilidades de terminal
├── dominio/        Clases y reglas del sistema
├── persistencia/   Conexión, tablas, DAO y datos iniciales
├── servicios/      Autenticación y operaciones del negocio
└── menus/          Menús del administrador y del cliente
```

Las **13 clases del dominio** representan los elementos principales del UML, mientras que la base de datos contiene **13 tablas** para guardar la información. Los DAO se encargan de la persistencia y los servicios coordinan las operaciones del sistema.

Los diagramas y demás documentos del proyecto se encuentran en `docs/`.

## Pruebas reproducibles

Desde la raíz, ejecutar `python -m unittest discover -s tests -v`.
Las pruebas crean una base SQLite temporal independiente y no modifican los datos locales.
Consultar `docs/evidencias_pruebas.md` y `docs/validacion_base_de_datos.md`.
Para MySQL, repetir el flujo manual en una base de pruebas separada; no se ha verificado un servidor real en esta revisión.
La semilla contiene cuentas ficticias con contraseña de demostración: no utilizar esta configuración en producción.

## CUENTA ADMIN
correo: martin.santis@viajes.com
contraseña: 38869199
