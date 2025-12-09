import os
from typing import List

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import sessionmaker, declarative_base, Session


# ----------------------------------------------------
# 1) DATABASE SETUP (PostgreSQL + SQLAlchemy)
# ----------------------------------------------------

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://contact_user:contact_password@localhost:5432/contact_db",
)

engine = create_engine(DATABASE_URL, echo=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class ContactModel(Base):
    __tablename__ = "contacts"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    number = Column(String, nullable=False)


Base.metadata.create_all(bind=engine)


# ----------------------------------------------------
# 2) PYDANTIC SCHEMAS (JSON in / out)
# ----------------------------------------------------

class ContactBase(BaseModel):
    name: str
    number: str


class ContactCreate(ContactBase):
    pass


class Contact(ContactBase):
    id: int

    class Config:
        orm_mode = True


# ----------------------------------------------------
# 3) FASTAPI APP + CORS
# ----------------------------------------------------

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ----------------------------------------------------
# 4) ROUTES
# ----------------------------------------------------

@app.get("/contacts", response_model=List[Contact])
def get_contacts(db: Session = Depends(get_db)):
    contacts = db.query(ContactModel).all()
    return contacts


@app.post("/contacts", response_model=Contact)
def create_contact(contact: ContactCreate, db: Session = Depends(get_db)):
    db_contact = ContactModel(
        name=contact.name,
        number=contact.number,
    )

    db.add(db_contact)
    db.commit()
    db.refresh(db_contact)

    return db_contact


@app.delete("/contacts/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_contact(contact_id: int, db: Session = Depends(get_db)):
    contact = db.query(ContactModel).filter(ContactModel.id == contact_id).first()

    if contact is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Contact with id {contact_id} not found",
        )

    db.delete(contact)
    db.commit()
    return None
