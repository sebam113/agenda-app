"""Tests de aislamiento: cada usuario solo ve y toca sus propios contactos."""

CONTACTO_A = {"nombre": "Contacto de A", "email": "a@example.com"}
CONTACTO_B = {"nombre": "Contacto de B", "email": "b@example.com"}


def test_cada_usuario_lista_solo_sus_contactos(client, registrarse, auth_headers):
    token_a, _ = registrarse(email="a@example.com")
    token_b, _ = registrarse(email="b@example.com")

    client.post("/contactos", json=CONTACTO_A, headers=auth_headers(token_a))
    client.post("/contactos", json=CONTACTO_B, headers=auth_headers(token_b))

    lista_a = client.get("/contactos", headers=auth_headers(token_a)).json()["items"]
    lista_b = client.get("/contactos", headers=auth_headers(token_b)).json()["items"]
    assert [c["nombre"] for c in lista_a] == ["Contacto de A"]
    assert [c["nombre"] for c in lista_b] == ["Contacto de B"]


def test_busqueda_no_filtra_contactos_ajenos(client, registrarse, auth_headers):
    token_a, _ = registrarse(email="a@example.com")
    token_b, _ = registrarse(email="b@example.com")

    client.post("/contactos", json={"nombre": "Juan Perez", "email": "juan@example.com"}, headers=auth_headers(token_a))
    client.post("/contactos", json={"nombre": "Juan Gomez", "email": "gomez@example.com"}, headers=auth_headers(token_b))

    # A busca "Juan": solo debe ver el suyo
    resultado_a = client.get(
        "/contactos", params={"nombre": "Juan"}, headers=auth_headers(token_a)
    ).json()["items"]
    assert [c["nombre"] for c in resultado_a] == ["Juan Perez"]

    resultado_b = client.get(
        "/contactos", params={"nombre": "Juan"}, headers=auth_headers(token_b)
    ).json()["items"]
    assert [c["nombre"] for c in resultado_b] == ["Juan Gomez"]


def test_usuario_b_no_puede_ver_editar_ni_borrar_contacto_de_a(
    client, registrarse, auth_headers
):
    token_a, _ = registrarse(email="a@example.com")
    token_b, _ = registrarse(email="b@example.com")
    headers_a = auth_headers(token_a)
    headers_b = auth_headers(token_b)

    creado = client.post("/contactos", json=CONTACTO_A, headers=headers_a).json()
    cid = creado["id"]

    # No aparece en el listado de B
    assert client.get("/contactos", headers=headers_b).json()["items"] == []

    # B no puede modificarlo con PUT ni PATCH
    assert client.put(f"/contactos/{cid}", json=CONTACTO_B, headers=headers_b).status_code == 404
    assert (
        client.patch(f"/contactos/{cid}", json={"nombre": "Hackeado"}, headers=headers_b).status_code
        == 404
    )

    # B no puede borrarlo
    assert client.delete(f"/contactos/{cid}", headers=headers_b).status_code == 404

    # El contacto de A sigue intacto
    lista_a = client.get("/contactos", headers=headers_a).json()["items"]
    assert len(lista_a) == 1
    assert lista_a[0] == creado


def test_ids_de_otro_usuario_no_revelan_existencia(client, registrarse, auth_headers):
    token_a, _ = registrarse(email="a@example.com")
    token_b, _ = registrarse(email="b@example.com")
    headers_a = auth_headers(token_a)
    headers_b = auth_headers(token_b)

    ids_a = []
    for i in range(3):
        ids_a.append(
            client.post(
                "/contactos",
                json={"nombre": f"Contacto A {i}", "email": f"a{i}@example.com"},
                headers=headers_a,
            ).json()["id"]
        )

    # B crea el suyo: debe tener un id propio (no reutiliza ids de A)
    creado_b = client.post("/contactos", json=CONTACTO_B, headers=headers_b).json()
    assert creado_b["id"] not in ids_a

    # B recibe 404 en todos los ids de A, como si no existieran
    for cid in ids_a:
        assert client.patch(f"/contactos/{cid}", json={"nombre": "X"}, headers=headers_b).status_code == 404

    # A conserva sus 3 contactos sin cambios
    assert len(client.get("/contactos", headers=headers_a).json()["items"]) == 3
