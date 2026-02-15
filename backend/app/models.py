from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

class LotteryRecord(BaseModel):
    period: int  # 期号
    red_balls: List[int]  # 红球 1-33 选6个
    blue_ball: int  # 蓝球 1-16 选1个
    draw_date: Optional[str] = None

class PredictionResult(BaseModel):
    red_balls: List[int]
    blue_ball: int
    confidence: float
    next_period: int

class TrainRequest(BaseModel):
    start_period: int
    end_period: int

class ScrapeRequest(BaseModel):
    start_period: int
    end_period: int
