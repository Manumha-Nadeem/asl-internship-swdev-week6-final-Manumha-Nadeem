def test_create_and_get_book(client, auth_headers):
    resp = client.post("/api/books", json={
        "isbn": "111-1", "title": "Clean Code", "author": "Robert Martin", "total_copies": 2
    }, headers=auth_headers)
    assert resp.status_code == 201
    book = resp.get_json()
    assert book["title"] == "Clean Code"
    assert book["available_copies"] == 2

    resp2 = client.get(f"/api/books/{book['id']}", headers=auth_headers)
    assert resp2.status_code == 200
    assert resp2.get_json()["isbn"] == "111-1"


def test_duplicate_isbn_returns_409(client, auth_headers):
    payload = {"isbn": "222-2", "title": "A", "author": "B", "total_copies": 1}
    client.post("/api/books", json=payload, headers=auth_headers)
    resp = client.post("/api/books", json=payload, headers=auth_headers)
    assert resp.status_code == 409


def test_invalid_isbn_returns_400(client, auth_headers):
    resp = client.post("/api/books", json={
        "isbn": "!!not valid!!", "title": "A", "author": "B", "total_copies": 1
    }, headers=auth_headers)
    assert resp.status_code == 400


def test_missing_book_returns_404(client, auth_headers):
    resp = client.get("/api/books/9999", headers=auth_headers)
    assert resp.status_code == 404


def test_update_book_rejects_total_copies(client, auth_headers):
    resp = client.post("/api/books", json={
        "isbn": "333-3", "title": "A", "author": "B", "total_copies": 1
    }, headers=auth_headers)
    book_id = resp.get_json()["id"]

    resp2 = client.patch(f"/api/books/{book_id}", json={"total_copies": 5}, headers=auth_headers)
    assert resp2.status_code == 409


def test_update_book_title(client, auth_headers):
    resp = client.post("/api/books", json={
        "isbn": "444-4", "title": "Old Title", "author": "B", "total_copies": 1
    }, headers=auth_headers)
    book_id = resp.get_json()["id"]

    resp2 = client.patch(f"/api/books/{book_id}", json={"title": "New Title"}, headers=auth_headers)
    assert resp2.status_code == 200
    assert resp2.get_json()["title"] == "New Title"


def test_delete_book_with_returned_loan_history_returns_409(client, auth_headers):
    # Regression test for the FK bug found during integration: Week 3's
    # delete_book only checks ACTIVE loans, but ON DELETE RESTRICT
    # blocks deletion for ANY loan row (even RETURNED ones).
    book_resp = client.post("/api/books", json={
        "isbn": "555-5", "title": "Refactoring", "author": "Fowler", "total_copies": 1
    }, headers=auth_headers)
    book_id = book_resp.get_json()["id"]

    member_resp = client.post("/api/members", json={
        "member_code": "M100", "name": "Test User", "email": "t100@example.com"
    }, headers=auth_headers)
    member_id = member_resp.get_json()["id"]

    borrow_resp = client.post("/api/loans/borrow", json={
        "book_id": book_id, "member_id": member_id
    }, headers=auth_headers)
    loan_id = borrow_resp.get_json()["id"]

    client.post(f"/api/loans/{loan_id}/return", headers=auth_headers)

    delete_resp = client.delete(f"/api/books/{book_id}", headers=auth_headers)
    assert delete_resp.status_code == 409


def test_list_books_search(client, auth_headers):
    client.post("/api/books", json={
        "isbn": "666-6", "title": "Domain-Driven Design", "author": "Evans", "total_copies": 1
    }, headers=auth_headers)
    resp = client.get("/api/books?search=Domain", headers=auth_headers)
    assert resp.status_code == 200
    results = resp.get_json()
    assert len(results) == 1
    assert results[0]["title"] == "Domain-Driven Design"


def test_missing_token_returns_401(client):
    resp = client.get("/api/books")
    assert resp.status_code == 401


def test_member_role_forbidden_from_creating_book(client, member_headers):
    resp = client.post("/api/books", json={
        "isbn": "999-9", "title": "A", "author": "B", "total_copies": 1
    }, headers=member_headers)
    assert resp.status_code == 403


def test_member_role_can_still_list_books(client, member_headers, admin_headers):
    client.post("/api/books", json={
        "isbn": "000-1", "title": "Readable", "author": "B", "total_copies": 1
    }, headers=admin_headers)
    resp = client.get("/api/books", headers=member_headers)
    assert resp.status_code == 200
