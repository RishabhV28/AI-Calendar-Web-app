import pytest
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from sqlalchemy import create_engine
from app.database import Base
from app.models.user import User
from app.models.event import Event
from app.chat.state import PENDING

@pytest.fixture
def db():
    engine=create_engine("sqlite://",connect_args={'check_same_thread':False},poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    session=sessionmaker(bind=engine)()
    yield session
    session.close()

@pytest.fixture
def user(db):
    u=User(google_id="test",email="t@example.com",name="Test")
    db.add(u)
    db.commit()
    db.refresh(u)
    return u

@pytest.fixture(autouse=True)
def clear_pending():
    PENDING.clear()
    