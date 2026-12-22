"""Tests del CRUD de contactos del usuario autenticado."""

CONTACTO = {
    "nombre": "Bruno",
    "email": "bruno@example.com",
    "telefono": "351-555-1234",
    "nota": "Cliente de prueba",
}


def test_crear_contacto_devuelve_campos_y_id(client, registrarse, auth_headers):
    token, _ = registrarse()
    resp = client.post("/contactos", json=CONTACTO, headers=auth_headers(token))
    assert resp.status_code == 200
    cuerpo = resp.json()
    assert cuerpo == {"id": 1, **CONTACTO}


def test_listar_y_buscar_por_nombre_parcial_sin_distinguir_mayusculas(
    client, registrarse, auth_headers
):
    token, _ = registrarse()
    headers = auth_headers(token)
    for nombre in ("Bruno Díaz", "Carla Gómez", "brunito"):
        assert client.post(
            "/contactos",
            json={"nombre": nombre, "email": "x@example.com"},
            headers=headers,
        ).status_code == 200

    todos = client.get("/contactos", headers=headers)
    assert todos.status_code == 200
    assert [c["nombre"] for c in todos.json()["items"]] == ["brunito", "Bruno Díaz", "Carla Gómez"]

    busqueda = client.get("/contactos", params={"nombre": "BRU"}, headers=headers)
    assert busqueda.status_code == 200
    assert sorted(c["nombre"] for c in busqueda.json()["items"]) == ["Bruno Díaz", "brunito"]

    sin_resultados = client.get("/contactos", params={"nombre": "zzz"}, headers=headers)
    assert sin_resultados.status_code == 200
    assert sin_resultados.json() == {
        "items": [],
        "total": 0,
        "pagina": 1,
        "por_pagina": 20,
        "total_paginas": 0,
    }


def test_put_reemplaza_todos_los_campos(client, registrarse, auth_headers):
    token, _ = registrarse()
    headers = auth_headers(token)
    creado = client.post("/contactos", json=CONTACTO, headers=headers).json()

    nuevo = {
        "nombre": "Bruno Actualizado",
        "email": "nuevo@example.com",
        "telefono": "351-000-0000",
        "nota": "Nota nueva",
    }
    resp = client.put(f"/contactos/{creado['id']}", json=nuevo, headers=headers)
    assert resp.status_code == 200
    assert resp.json() == {"id": creado["id"], **nuevo}

    # PUT sin telefono/nota los reemplaza por null (es un reemplazo completo)
    minimo = {"nombre": "Solo Nombre", "email": "solo@example.com"}
    resp2 = client.put(f"/contactos/{creado['id']}", json=minimo, headers=headers)
    assert resp2.status_code == 200
    assert resp2.json() == {"id": creado["id"], **minimo, "telefono": None, "nota": None}


def test_patch_modifica_solo_los_campos_enviados(client, registrarse, auth_headers):
    token, _ = registrarse()
    headers = auth_headers(token)
    creado = client.post("/contactos", json=CONTACTO, headers=headers).json()

    resp = client.patch(
        f"/contactos/{creado['id']}",
        json={"telefono": "351-999-9999"},
        headers=headers,
    )
    assert resp.status_code == 200
    esperado = {**CONTACTO, "telefono": "351-999-9999"}
    assert resp.json() == {"id": creado["id"], **esperado}


def test_delete_elimina_el_contacto(client, registrarse, auth_headers):
    token, _ = registrarse()
    headers = auth_headers(token)
    creado = client.post("/contactos", json=CONTACTO, headers=headers).json()

    resp = client.delete(f"/contactos/{creado['id']}", headers=headers)
    assert resp.status_code == 200
    assert resp.json() == {"mensaje": "Contacto eliminado"}

    assert client.get("/contactos", headers=headers).json()["items"] == []
    assert client.delete(f"/contactos/{creado['id']}", headers=headers).status_code == 404


def test_contacto_inexistente_404_en_put_patch_delete(client, registrarse, auth_headers):
    token, _ = registrarse()
    headers = auth_headers(token)

    assert client.put("/contactos/999", json=CONTACTO, headers=headers).status_code == 404
    assert client.patch("/contactos/999", json={"nombre": "X"}, headers=headers).status_code == 404
    assert client.delete("/contactos/999", headers=headers).status_code == 404


def test_contactos_sin_token_rechazados(client, registrarse, auth_headers):
    token, _ = registrarse()
    creado = client.post(
        "/contactos", json=CONTACTO, headers=auth_headers(token)
    ).json()

    assert client.get("/contactos").status_code in (401, 403)
    assert client.post("/contactos", json=CONTACTO).status_code in (401, 403)
    assert client.put(f"/contactos/{creado['id']}", json=CONTACTO).status_code in (401, 403)
    assert client.patch(f"/contactos/{creado['id']}", json={"nombre": "X"}).status_code in (401, 403)
    assert client.delete(f"/contactos/{creado['id']}").status_code in (401, 403)

    # El contacto de prueba sigue existiendo
    assert client.get("/contactos", headers=auth_headers(token)).json()["items"][0]["id"] == creado["id"]
