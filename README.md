# docker-flask-stack

API de notas en Flask. Las notas se guardan en PostgreSQL, y las consultas son almacenadas en cache con Redis por 30s y se usa NGINX como proxy inverso.
Todo ello orquestado mediante Docker Compose.

## Arquitectura
```
Navegador / curl
      │  localhost:8080
      ▼
┌──────────┐  red: frontend
│  proxy   │──────────────┐
│ (nginx)  │              │
└──────────┘        ┌─────┴─────┐
                    │    app    │  ← Flask + gunicorn
                    └─────┬─────┘
                          │  red: backend
              ┌───────────┴───────────┐
        ┌─────┴─────┐           ┌─────┴──────┐
        │    db     │           │   redis    │
        │ (postgres)│           │  (caché)   │
        │ (volumen) │           │ (sin vol.) │
        └───────────┘           └────────────┘
```
      
## Tecnologías

Flask, gunicorn, PostgreSQL, Redis, Nginx, Docker Compose

## Desarrollo vs producción
Considerar que el modo desarrollo utiliza los archivos compose.override.yaml + compose.yaml (Compose combina automaticamente), en produccion usa solo compose.yaml

| | Desarrollo | Producción |
|---|---|---|
| Comando | `docker compose up -d` | `docker compose -f compose.yaml up -d --build` |
| Código | Montado desde la carpeta local (bind mount) | Copiado dentro de la imagen |
| Servidor | flask | gunicorn |
| Recarga al editar | se actualiza solo | no, hay que reconstruir |
| Puerto de PostgreSQL | 127.0.0.1:5432 (solo local) | ninguno |

- En produccion, el codigo vive dentro de la imagen para que sea inmutable y se pueda replicar en cualquier entorno.
- La base de datos no se expone en producción porque en el se almacenan información personal y confidencial de los usuarios, clientes, etc.

## Cómo ejecutarlo

En produccion:
```bash
git clone https://github.com/crisanampa/docker-flask-stack.git
cd docker-flask-stack
cp .env.example .env
docker compose -f compose.yaml up -d --build
```

En desarrollo:
```bash
git clone https://github.com/crisanampa/docker-flask-stack.git
cd docker-flask-stack
cp .env.example .env
docker compose up -d
```

## Uso

Crear una nota:
```bash
curl -X POST http://localhost:8080/notas \
  -H "Content-Type: application/json" \
  -d '{"texto":"hola"}'
```

Listar las notas:
```bash
curl http://localhost:8080/notas
```

El campo `fuente` indica de dónde viene la respuesta:
- `"base de datos"`: primera consulta, o la caché ya expiró (30 s).
- `"cache"`: la respuesta vino de Redis.

Al crear una nota, la caché se invalida y la siguiente consulta vuelve a leer de PostgreSQL.

## Decisiones técnicas

- **Multi-stage:**  Separa lo que se necesita para construir de lo que se necesita para ejecutar de modo que la imagen final lleva el entorno solo ya listo.
- **Dockerfile con usuario distinto a root**, para asignar minimos privilegios y securizar mi app
- **NGINX:** Se utiliza como una unica puerta de entrada, sin exponer directamente el app.
- **Postgres con Volumen y Redis sin Volumen:** Se usa Postgres como base para persistencia de los datos porque es mas robusta mientras que Redis es usada para datos volatiles.
- **Dos Redes Frontend y Backend:** Por si es vulnerado NGINX, NGINX no tiene como comunicarse directamente con redis y postgres.
- **.env y .env.example:** los secretos no se pueden subir a GitHub, se crea un archivo editable para cualquier usuario.
- **proxy espera app en healthy:** Para que NGINX pueda permitir solo las consultas siempre y cuando la aplicacion este lista y no solo haya arrancado.


## Próximos pasos
- CI/CD con GitHub Actions
- Escaneo de seguridad
- Despliegue en AWS
