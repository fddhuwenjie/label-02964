from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./lottery.db")

engine = create_async_engine(DATABASE_URL, echo=True)
async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

Base = declarative_base()

class LotteryData(Base):
    __tablename__ = "lottery_data"
    
    id = Column(Integer, primary_key=True, index=True)
    period = Column(Integer, unique=True, index=True)  # 期号
    red1 = Column(Integer)
    red2 = Column(Integer)
    red3 = Column(Integer)
    red4 = Column(Integer)
    red5 = Column(Integer)
    red6 = Column(Integer)
    blue = Column(Integer)
    draw_date = Column(String)
    created_at = Column(DateTime)

class PredictionHistory(Base):
    __tablename__ = "prediction_history"
    
    id = Column(Integer, primary_key=True, index=True)
    period = Column(Integer, index=True)
    red1 = Column(Integer)
    red2 = Column(Integer)
    red3 = Column(Integer)
    red4 = Column(Integer)
    red5 = Column(Integer)
    red6 = Column(Integer)
    blue = Column(Integer)
    confidence = Column(Float)
    created_at = Column(DateTime)

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

async def get_session():
    async with async_session() as session:
        yield session
