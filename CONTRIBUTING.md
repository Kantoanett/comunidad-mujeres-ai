# Cómo aportar

## Lo que sí va

- Guías, plantillas, prompts y skills que sirvan a otras.
- Enlaces a herramientas, cursos y artículos.
- Resúmenes y materiales de las charlas.

## Lo que nunca va

- Capturas o copias de conversaciones del grupo.
- Nombres, teléfonos, correos, fotos o cualquier dato personal, salvo que la persona lo autorice por escrito.
- Contraseñas, claves de API, tokens o datos de clientes y empresas.

## Archivos grandes

GitHub no acepta archivos de más de 100 MB. Videos y grabaciones van en Drive; aquí se deja solo el enlace.

## Nombres de archivos

- Cada documento lleva el código de su categoría y el número que sigue: `22.03-tema.md`.
- Sin espacios ni tildes en los nombres: `22.03-configurar-claude.md`.
- Cada `.md` abre con este bloque:

```yaml
---
titulo: 'Igual al título del documento'
tipo: guia          # guia | indice | registro | charla | recurso
estado: vigente     # vigente | borrador | superado
actualizado: AAAA-MM-DD
resumen: 'Qué dice el documento, en una o dos frases.'
---
```

- Lo viejo no se borra: se cambia a `estado: superado` y se enlaza lo nuevo.

Si no sabes qué número poner, no importa: quien revisa el aporte lo asigna.

## Cómo subir algo

1. **Sin saber Git:** abre un *issue* con el formulario "Compartir un recurso". Alguien lo agrega.
2. **Sabiendo Git:** haz un *fork*, agrega el archivo en la carpeta que corresponde y abre un *pull request*.

Todo cambio pasa por revisión antes de entrar.

## Revisión automática

Cada *pull request* pasa por una revisión automática ("Revisar aportes") que no deja entrar:

- teléfonos, correos, contraseñas, claves o tokens;
- un `.md` sin el bloque de datos del inicio, o con valores que no son los de arriba;
- dos documentos con el mismo código (`22.01`);
- enlaces internos a archivos que no existen.

Los enlaces externos que no abren salen como aviso, sin frenar el aporte. Los nombres de personas no
los puede revisar una máquina: los revisa quien aprueba.
