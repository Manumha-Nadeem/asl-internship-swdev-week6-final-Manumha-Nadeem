def _make_book_and_member(client, headers, isbn="900-0", copies=1):
    book_resp = client.post("/api/books", json={
        "isbn": isbn, "title": "Loan Test Book", "author": "Author", "total_copies": copies
    }, headers=headers)
    member_resp = client.post("/api/members", json={
        "member_code": f"M{isbn}", "name": "Loan Test Member", "email": f"{isbn}@example.com"
    }, headers=headers)
    return book_resp.get_json()["id"], member_resp.get_json()["id"]


def test_borrow_and_return(client, auth_headers):
    book_id, member_id = _make_book_and_member(client, auth_headers)

    borrow_resp = client.post("/api/loans/borrow", json={
        "book_id": book_id, "member_id": member_id
    }, headers=auth_headers)
    assert borrow_resp.status_code == 201
    loan = borrow_resp.get_json()
    assert loan["status"] == "ACTIVE"

    book_after_borrow = client.get(f"/api/books/{book_id}", headers=auth_headers).get_json()
    assert book_after_borrow["available_copies"] == 0

    return_resp = client.post(f"/api/loans/{loan['id']}/return", headers=auth_headers)
    assert return_resp.status_code == 200
    assert return_resp.get_json()["status"] == "RETURNED"

    book_after_return = client.get(f"/api/books/{book_id}", headers=auth_headers).get_json()
    assert book_after_return["available_copies"] == 1


def test_borrow_with_no_copies_returns_409(client, auth_headers):
    book_id, m1 = _make_book_and_member(client, auth_headers, isbn="901-1", copies=1)
    _, m2 = _make_book_and_member(client, auth_headers, isbn="902-2")

    client.post("/api/loans/borrow", json={"book_id": book_id, "member_id": m1}, headers=auth_headers)
    resp = client.post("/api/loans/borrow", json={"book_id": book_id, "member_id": m2}, headers=auth_headers)
    assert resp.status_code == 409


def test_double_return_returns_409(client, auth_headers):
    book_id, member_id = _make_book_and_member(client, auth_headers, isbn="903-3")
    borrow_resp = client.post("/api/loans/borrow", json={
        "book_id": book_id, "member_id": member_id
    }, headers=auth_headers)
    loan_id = borrow_resp.get_json()["id"]

    client.post(f"/api/loans/{loan_id}/return", headers=auth_headers)
    resp = client.post(f"/api/loans/{loan_id}/return", headers=auth_headers)
    assert resp.status_code == 409


def test_list_loans_filter_by_status(client, auth_headers):
    book_id, member_id = _make_book_and_member(client, auth_headers, isbn="904-4")
    client.post("/api/loans/borrow", json={"book_id": book_id, "member_id": member_id}, headers=auth_headers)

    active = client.get("/api/loans?status=ACTIVE", headers=auth_headers).get_json()
    returned = client.get("/api/loans?status=RETURNED", headers=auth_headers).get_json()
    assert len(active) == 1
    assert len(returned) == 0


def test_active_loans_report(client, auth_headers):
    book_id, member_id = _make_book_and_member(client, auth_headers, isbn="905-5")
    client.post("/api/loans/borrow", json={"book_id": book_id, "member_id": member_id}, headers=auth_headers)

    resp = client.get("/api/loans/reports/active", headers=auth_headers)
    assert resp.status_code == 200
    rows = resp.get_json()
    assert len(rows) == 1
    assert rows[0]["book_title"] == "Loan Test Book"


def test_borrow_missing_book_returns_404(client, auth_headers):
    _, member_id = _make_book_and_member(client, auth_headers, isbn="906-6")
    resp = client.post("/api/loans/borrow", json={"book_id": 9999, "member_id": member_id}, headers=auth_headers)
    assert resp.status_code == 404


def test_member_role_can_borrow_but_not_view_reports(client, admin_headers, member_headers):
    # Setup (create book/member) needs admin; borrowing itself doesn't.
    book_id, member_id = _make_book_and_member(client, admin_headers, isbn="907-7")

    borrow_resp = client.post(
        "/api/loans/borrow",
        json={"book_id": book_id, "member_id": member_id},
        headers=member_headers,
    )
    assert borrow_resp.status_code == 201

    report_resp = client.get("/api/loans/reports/active", headers=member_headers)
    assert report_resp.status_code == 403
