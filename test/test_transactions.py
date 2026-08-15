from test.test_main import client
from main import app
from fastapi import status
from router.auth import get_current_user
from database import SessionLocal
from models import Transactions, Users
from datetime import date


def override_get_current_user():
    db = SessionLocal()

    user = db.query(Users).filter(
        Users.username == "testuser"
    ).first()

    if user is None:
        user = Users(
            username="testuser",
            email="testuser@test.com",
            hashed_password="testpassword"
        )

        db.add(user)
        db.commit()
        db.refresh(user)

    user_id = user.id

    db.close()

    return {
        'id': user_id,
        'username': 'testuser'
    }


app.dependency_overrides[get_current_user] = override_get_current_user


def test_transaction():

    db = SessionLocal()

    user = db.query(Users).filter(
        Users.username == "testuser"
    ).first()

    if user is None:
        user = Users(
            username="testuser",
            email="testuser@test.com",
            hashed_password="testpassword"
        )

        db.add(user)
        db.commit()
        db.refresh(user)

    # remove old test transaction if it exists
    db.query(Transactions).filter(
        Transactions.id == 99
    ).delete()

    db.commit()

    transaction = Transactions(
        id=99,
        title='Testing',
        amount=500,
        type='expense',
        category='Food',
        Date=date(2026, 8, 16),
        owner_id=user.id
    )

    db.add(transaction)
    db.commit()

    db.close()


def test_read_all_transactions():

    response = client.get('/transactions')

    assert response.status_code == status.HTTP_200_OK


def test_read_specific_transaction():

    response = client.get('/transactions/99')

    assert response.status_code == status.HTTP_200_OK

    data = response.json()

    assert data["title"] == "Testing"
    assert data["amount"] == 500
    assert data["type"] == "expense"
    assert data["category"] == "Food"


def test_create_transaction():

    db = SessionLocal()

    # remove old test transaction if it exists
    db.query(Transactions).filter(
        Transactions.title == "Test Transaction"
    ).delete()

    db.commit()
    db.close()

    request_data = {
        "title": "Test Transaction",
        "amount": 1000,
        "type": "income",
        "category": "Salary",
        "Date": "2026-08-16"
    }

    response = client.post(
        '/transactions',
        json=request_data
    )

    assert response.status_code == status.HTTP_201_CREATED

    data = response.json()

    assert data["title"] == "Test Transaction"
    assert data["amount"] == 1000
    assert data["type"] == "income"
    assert data["category"] == "Salary"


def test_filter_transactions():

    response = client.get(
        '/transactions/filter?type=expense'
    )

    assert response.status_code == status.HTTP_200_OK

    data = response.json()

    for transaction in data:
        assert transaction["type"] == "expense"


def test_update_transaction():

    request_data = {
        "title": "Updated",
        "amount": 600
    }

    response = client.put(
        '/transactions/99',
        json=request_data
    )

    assert response.status_code == status.HTTP_200_OK

    data = response.json()

    assert data["title"] == "Updated"
    assert data["amount"] == 600


def test_delete_transaction():

    response = client.delete('/transactions/99')

    assert response.status_code == status.HTTP_200_OK

    assert response.json() == {
        'message': 'Transaction deleted successfully'
    }