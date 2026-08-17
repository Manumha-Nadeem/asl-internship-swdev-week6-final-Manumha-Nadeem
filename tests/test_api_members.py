def test_create_and_get_member(client, auth_headers):
    resp = client.post("/api/members", json={
        "member_code": "M001", "name": "Ali Raza", "email": "ali@example.com"
    }, headers=auth_headers)
    assert resp.status_code == 201
    member = resp.get_json()
    assert member["name"] == "Ali Raza"

    resp2 = client.get(f"/api/members/{member['id']}", headers=auth_headers)
    assert resp2.status_code == 200
    assert resp2.get_json()["email"] == "ali@example.com"


def test_invalid_email_returns_400(client, auth_headers):
    resp = client.post("/api/members", json={
        "member_code": "M002", "name": "Bad Email", "email": "not-an-email"
    }, headers=auth_headers)
    assert resp.status_code == 400


def test_duplicate_email_returns_409(client, auth_headers):
    payload = {"member_code": "M003", "name": "A", "email": "dup@example.com"}
    client.post("/api/members", json=payload, headers=auth_headers)
    resp = client.post("/api/members", json={
        "member_code": "M004", "name": "B", "email": "dup@example.com"
    }, headers=auth_headers)
    assert resp.status_code == 409


def test_delete_member_with_returned_loan_history_returns_409(client, auth_headers):
    # Same FK-bug regression as books, applied to members.
    book_resp = client.post("/api/books", json={
        "isbn": "777-7", "title": "Book", "author": "Author", "total_copies": 1
    }, headers=auth_headers)
    book_id = book_resp.get_json()["id"]

    member_resp = client.post("/api/members", json={
        "member_code": "M005", "name": "Delete Me", "email": "deleteme@example.com"
    }, headers=auth_headers)
    member_id = member_resp.get_json()["id"]

    borrow_resp = client.post("/api/loans/borrow", json={
        "book_id": book_id, "member_id": member_id
    }, headers=auth_headers)
    loan_id = borrow_resp.get_json()["id"]

    client.post(f"/api/loans/{loan_id}/return", headers=auth_headers)

    delete_resp = client.delete(f"/api/members/{member_id}", headers=auth_headers)
    assert delete_resp.status_code == 409


def test_member_loans_endpoint(client, auth_headers):
    book_resp = client.post("/api/books", json={
        "isbn": "888-8", "title": "Book", "author": "Author", "total_copies": 1
    }, headers=auth_headers)
    book_id = book_resp.get_json()["id"]

    member_resp = client.post("/api/members", json={
        "member_code": "M006", "name": "Loan History", "email": "loanhist@example.com"
    }, headers=auth_headers)
    member_id = member_resp.get_json()["id"]

    client.post("/api/loans/borrow", json={"book_id": book_id, "member_id": member_id}, headers=auth_headers)

    resp = client.get(f"/api/members/{member_id}/loans", headers=auth_headers)
    assert resp.status_code == 200
    loans = resp.get_json()
    assert len(loans) == 1
    assert loans[0]["book_title"] == "Book"
