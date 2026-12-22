"""Tests de orden y paginación de contactos (Etapa 6a)."""


def _crear(client, headers, nombre, email, telefono=None, nota=None):
    cuerpo = {"nombre": nombre, "email": email}
    if telefono is not None:
        cuerpo["telefono"] = telefono
    if nota is not None:
        cuerpo["nota"] = nota
    resp = client.post("/contactos", json=cuerpo, headers=headers)
    assert resp.status_code == 200, resp.text
    return resp.json()


def _listar(client, headers, **params):
    resp = client.get("/contactos", params=params, headers=headers)
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_listado_paginado_incluye_metadatos(client, registrarse, auth_headers):
    token, _ = registrarse()
    headers = auth_headers(token)
    for i in range(3):
        _crear(client, headers, f"Contacto {i}", f"c{i}@example.com")

    datos = _listar(client, headers)
    assert datos["pagina"] == 1
    assert datos["por_pagina"] == 20
    assert datos["total"] == 3
    assert datos["total_paginas"] == 1
    assert len(datos["items"]) == 3


def test_orden_por_nombre_y_email_case_insensitive(client, registrarse, auth_headers):
    token, _ = registrarse()
    headers = auth_headers(token)
    _crear(client, headers, "Carla", "carla@example.com")
    _crear(client, headers, "ana", "Zeta@example.com")
    _crear(client, headers, "Bruno", "beta@example.com")

    nombres = [c["nombre"] for c in _listar(client, headers)["items"]]
    assert nombres == ["ana", "Bruno", "Carla"]
    emails = [c["email"] for c in _listar(client, headers, orden="email")["items"]]
    assert emails == ["beta@example.com", "carla@example.com", "Zeta@example.com"]

    nombres_desc = [c["nombre"] for c in _listar(client, headers, direccion="desc")["items"]]
    assert nombres_desc == ["Carla", "Bruno", "ana"]
    emails_desc = [
        c["email"] for c in _listar(client, headers, orden="email", direccion="desc")["items"]
    ]
    assert emails_desc == ["Zeta@example.com", "carla@example.com", "beta@example.com"]


def test_orden_reciente_es_por_id_descendente_por_defecto(client, registrarse, auth_headers):
    token, _ = registrarse()
    headers = auth_headers(token)
    primero = _crear(client, headers, "A", "a@example.com")
    segundo = _crear(client, headers, "B", "b@example.com")
    tercero = _crear(client, headers, "C", "c@example.com")

    ids = [c["id"] for c in _listar(client, headers, orden="reciente")["items"]]
    assert ids == [tercero["id"], segundo["id"], primero["id"]]

    ids_asc = [
        c["id"]
        for c in _listar(client, headers, orden="reciente", direccion="asc")["items"]
    ]
    assert ids_asc == [primero["id"], segundo["id"], tercero["id"]]


def test_desempate_estable_por_id(client, registrarse, auth_headers):
    token, _ = registrarse()
    headers = auth_headers(token)
    primero = _crear(client, headers, "Ana", "ana@example.com")
    segundo = _crear(client, headers, "Ana", "ana2@example.com")

    ids = [c["id"] for c in _listar(client, headers)["items"]]
    assert ids == [primero["id"], segundo["id"]]
    ids_desc = [c["id"] for c in _listar(client, headers, direccion="desc")["items"]]
    assert ids_desc == [segundo["id"], primero["id"]]


def test_paginacion_devuelve_porciones_y_total_correcto(client, registrarse, auth_headers):
    token, _ = registrarse()
    headers = auth_headers(token)
    for i in range(5):
        _crear(client, headers, f"Contacto {i}", f"c{i}@example.com")

    primera = _listar(client, headers, pagina=1, por_pagina=2)
    assert [c["nombre"] for c in primera["items"]] == ["Contacto 0", "Contacto 1"]
    assert primera["total"] == 5
    assert primera["total_paginas"] == 3

    segunda = _listar(client, headers, pagina=2, por_pagina=2)
    assert [c["nombre"] for c in segunda["items"]] == ["Contacto 2", "Contacto 3"]

    tercera = _listar(client, headers, pagina=3, por_pagina=2)
    assert [c["nombre"] for c in tercera["items"]] == ["Contacto 4"]

    fuera = _listar(client, headers, pagina=4, por_pagina=2)
    assert fuera["items"] == []
    assert fuera["total"] == 5
    assert fuera["total_paginas"] == 3


def test_filtro_nombre_conserva_total_y_pagina(client, registrarse, auth_headers):
    token, _ = registrarse()
    headers = auth_headers(token)
    for nombre in ("Juan Perez", "Juan Gomez", "Pedro Juan", "Ana Lopez"):
        _crear(client, headers, nombre, f"{nombre.split()[0].lower()}@example.com")

    datos = _listar(client, headers, nombre="JUAN", por_pagina=2)
    assert datos["total"] == 3
    assert datos["total_paginas"] == 2
    assert [c["nombre"] for c in datos["items"]] == ["Juan Gomez", "Juan Perez"]

    segunda = _listar(client, headers, nombre="JUAN", por_pagina=2, pagina=2)
    assert [c["nombre"] for c in segunda["items"]] == ["Pedro Juan"]
    assert segunda["total"] == 3


def test_parametros_invalidos_responden_422(client, registrarse, auth_headers):
    token, _ = registrarse()
    headers = auth_headers(token)
    for params in (
        {"orden": "invalido"},
        {"direccion": "arriba"},
        {"pagina": 0},
        {"pagina": -1},
        {"por_pagina": 0},
        {"por_pagina": 101},
    ):
        resp = client.get("/contactos", params=params, headers=headers)
        assert resp.status_code == 422, params


def test_paginacion_y_orden_respetan_aislamiento(client, registrarse, auth_headers):
    token_a, _ = registrarse(email="a@example.com")
    token_b, _ = registrarse(email="b@example.com")
    headers_a = auth_headers(token_a)
    headers_b = auth_headers(token_b)
    for i in range(4):
        _crear(client, headers_a, f"A {i}", f"a{i}@example.com")
    _crear(client, headers_b, "B 0", "b0@example.com")

    datos_a = _listar(client, headers_a, por_pagina=2, pagina=2, orden="reciente")
    assert datos_a["total"] == 4
    assert datos_a["total_paginas"] == 2
    assert len(datos_a["items"]) == 2
    assert all(c["email"].startswith("a") for c in datos_a["items"])

    datos_b = _listar(client, headers_b)
    assert datos_b["total"] == 1
    assert [c["nombre"] for c in datos_b["items"]] == ["B 0"]
