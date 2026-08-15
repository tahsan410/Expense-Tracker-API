from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from datetime import date
from typing import Annotated, Optional
from database import SessionLocal
from models import Transactions
from router.auth import get_current_user
from fastapi.responses import JSONResponse

router = APIRouter(
    prefix="/transactions",
    tags=["transactions"]
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

db_dependency = Annotated[Session, Depends(get_db)]
user_dependency = Annotated[dict, Depends(get_current_user)]


class TransactionRequest(BaseModel):
    title: str
    amount: float = Field(gt=0, description="Amount must be a positive number")
    type: str = Field(pattern="^(income|expense)$", description="Type must be either 'income' or 'expense'")
    category: str
    Date: date


class TransactionUpdateRequest(BaseModel):
    title: Optional[str] = None
    amount: Optional[float] = Field(default=None, gt=0)
    type: Optional[str] = Field(default=None, pattern="^(income|expense)$")
    category: Optional[str] = None
    Date: Optional[date] = None


@router.post("", status_code=status.HTTP_201_CREATED)
def create_transaction(user: user_dependency, db: db_dependency, transaction_request: TransactionRequest):
    if user is None:
        raise HTTPException(status_code=401, detail='Authentication Failed')

    transaction_model = Transactions(
        **transaction_request.model_dump(),
        owner_id=user.get('id')
    )

    db.add(transaction_model)
    db.commit()
    db.refresh(transaction_model)
    return transaction_model


@router.get("", status_code=status.HTTP_200_OK)
def read_all_transactions(user: user_dependency, db: db_dependency):
    if user is None:
        raise HTTPException(status_code=401, detail='Authentication Failed')

    return db.query(Transactions).filter(Transactions.owner_id == user.get('id')).all()


@router.get("/filter", status_code=status.HTTP_200_OK)
def filter_transactions(
    user: user_dependency,
    db: db_dependency,
    type: Optional[str] = Query(None, description="income or expense"),
    category: Optional[str] = None,
    minimum_amount: Optional[float] = Query(None, ge=0),
    maximum_amount: Optional[float] = Query(None, ge=0)
):
    if user is None:
        raise HTTPException(status_code=401, detail='Authentication Failed')

    query = db.query(Transactions).filter(Transactions.owner_id == user.get('id'))

    if type:
        query = query.filter(Transactions.type == type)
    if category:
        query = query.filter(Transactions.category == category)
    if minimum_amount is not None:
        query = query.filter(Transactions.amount >= minimum_amount)
    if maximum_amount is not None:
        query = query.filter(Transactions.amount <= maximum_amount)

    return query.all()


@router.get("/{transaction_id}", status_code=status.HTTP_200_OK)
def read_transaction_by_id(user: user_dependency, db: db_dependency, transaction_id: int):
    if user is None:
        raise HTTPException(status_code=401, detail='Authentication Failed')

    transaction = db.query(Transactions).filter(
        Transactions.id == transaction_id,
        Transactions.owner_id == user.get('id')
    ).first()

    if transaction is None:
        raise HTTPException(status_code=404, detail='Transaction not found')

    return transaction


@router.put("/{transaction_id}", status_code=status.HTTP_200_OK)
def update_transaction(
    user: user_dependency,
    db: db_dependency,
    transaction_id: int,
    update_data: TransactionUpdateRequest
):
    if user is None:
        raise HTTPException(status_code=401, detail='Authentication Failed')

    transaction = db.query(Transactions).filter(
        Transactions.id == transaction_id,
        Transactions.owner_id == user.get('id')
    ).first()

    if transaction is None:
        raise HTTPException(status_code=404, detail='Transaction not found')

    update_dict = update_data.model_dump(exclude_unset=True)
    for key, value in update_dict.items():
        setattr(transaction, key, value)

    db.commit()
    db.refresh(transaction)
    return transaction


@router.delete("/{transaction_id}", status_code=status.HTTP_200_OK)
def delete_transaction(user: user_dependency, db: db_dependency, transaction_id: int):
    if user is None:
        raise HTTPException(status_code=401, detail='Authentication Failed')

    transaction = db.query(Transactions).filter(
        Transactions.id == transaction_id,
        Transactions.owner_id == user.get('id')
    ).first()

    if transaction is None:
        raise HTTPException(status_code=404, detail='Transaction not found')

    db.delete(transaction)
    db.commit()
    return JSONResponse(status_code=200, content={'message': 'Transaction deleted successfully'})