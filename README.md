# stack-diagram (fork local, sin red)

Skill de agente para generar diagramas de arquitectura con logos oficiales, en HTML
autocontenido, PNG, TSX o artifact.

Fork de [`caru-ini/stack-diagram`](https://github.com/caru-ini/stack-diagram) (MIT)
con tres cambios: **biblioteca de iconos local** (los logos se siembran una vez y a
partir de ahí los diagramas se construyen sin tocar la red), **sin subida a ninguna
galería pública** y **`name=URL` restringido a https** sin direcciones privadas.
El detalle está en [`FORK.md`](skills/stack-diagram/FORK.md).

## Instalación

Copia `skills/stack-diagram/` al directorio de skills de tu agente:

| Agente | Directorio |
|---|---|
| Claude Code | `~/.claude/skills/stack-diagram/` |
| Agentes con `.agents` | `~/.agents/skills/stack-diagram/` |

Luego siembra la biblioteca de iconos, una sola vez:

```bash
python3 skills/stack-diagram/scripts/seed_library.py
```

Baja los catálogos de logos a `~/.stack-diagram/library` (unos 10 minutos). Desde ese
momento la skill funciona **offline**: no hace ni una petición al generar un diagrama.
Es reanudable, así que si se corta, se vuelve a lanzar y sigue donde iba.

Para PNG hace falta además Playwright con Chromium:

```bash
pip install playwright && python3 -m playwright install --with-deps chromium
```

## Qué no está en este repo

La carpeta `library/` con los iconos, a propósito. Los logos son marcas registradas
de cada empresa, y los paquetes de AWS, Google Cloud, Azure, Tencent y Databricks
permiten su uso en diagramas pero no su redistribución. Cada quien siembra la suya
con el script, que además le trae los logos de las tecnologías que use, no solo las
mías.
