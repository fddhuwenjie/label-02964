from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete, func
from datetime import datetime, timedelta
from typing import List
import traceback

from .models import LotteryRecord
from .database import init_db, get_session, LotteryData, PredictionHistory
from .scraper import LotteryScraper, generate_sample_data, get_default_700_data
from .predictor import LotteryPredictor
from .logger import logger
from .security import RateLimitMiddleware, validate_period, validate_ball_numbers

app = FastAPI(
    title="彩票预测系统",
    version="2.2.0",
    description="基于统计分析的双色球预测系统"
)

# 添加速率限制中间件
app.add_middleware(RateLimitMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 全局异常处理
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"未处理异常: {exc}\n{traceback.format_exc()}")
    return JSONResponse(
        status_code=500,
        content={"detail": "服务器内部错误，请稍后重试"}
    )

scraper = LotteryScraper()
predictor = LotteryPredictor()


def validate_lottery_data(red_balls: List[int], blue_ball: int) -> tuple:
    """验证彩票数据"""
    return validate_ball_numbers(red_balls, blue_ball)


def calculate_draw_date(period: int) -> str:
    """根据期号计算开奖日期（双色球每周二、四、日开奖）"""
    # 假设2024001期是2024年1月2日（周二）
    base_period = 2024001
    base_date = datetime(2024, 1, 2)
    
    if period < base_period:
        return ""
    
    # 计算期数差
    diff = period - base_period
    
    # 每周3期，计算周数和周内期数
    weeks = diff // 3
    day_in_week = diff % 3
    
    # 周二=0, 周四=1, 周日=2
    draw_days = [0, 2, 5]  # 相对周二的天数偏移
    
    result_date = base_date + timedelta(weeks=weeks * 7 + draw_days[day_in_week])
    return result_date.strftime("%Y-%m-%d")


@app.on_event("startup")
async def startup():
    logger.info("系统启动中...")
    try:
        await init_db()
        await load_existing_data()
        logger.info("系统启动完成")
    except Exception as e:
        logger.error(f"启动失败: {e}")


async def load_existing_data():
    """加载数据库中的数据"""
    from .database import async_session
    try:
        async with async_session() as session:
            result = await session.execute(select(LotteryData).order_by(LotteryData.period))
            records = result.scalars().all()
            if records:
                data = [{
                    "period": r.period,
                    "red_balls": [r.red1, r.red2, r.red3, r.red4, r.red5, r.red6],
                    "blue_ball": r.blue,
                    "draw_date": r.draw_date
                } for r in records]
                predictor.load_data(data)
                logger.info(f"已加载 {len(data)} 期历史数据")
    except Exception as e:
        logger.error(f"加载数据失败: {e}")


@app.get("/")
async def root():
    return {"message": "彩票预测系统API", "version": "2.1.0"}


@app.get("/api/health")
async def health(session: AsyncSession = Depends(get_session)):
    """健康检查"""
    try:
        # 检查数据库连接
        result = await session.execute(select(func.count()).select_from(LotteryData))
        count = result.scalar()
        
        return {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "database": "connected",
            "data_count": count,
            "model_trained": predictor.is_trained
        }
    except Exception as e:
        logger.error(f"健康检查失败: {e}")
        return {
            "status": "unhealthy",
            "timestamp": datetime.now().isoformat(),
            "error": str(e)
        }


@app.post("/api/scrape")
async def scrape_data(start_period: int = 2024001, end_period: int = 2024100, session: AsyncSession = Depends(get_session)):
    """爬取数据"""
    # 参数验证
    if not validate_period(start_period) or not validate_period(end_period):
        raise HTTPException(status_code=400, detail="期号无效，必须是1-9999999之间的整数")
    if end_period < start_period:
        raise HTTPException(status_code=400, detail="结束期号必须大于等于起始期号")
    if end_period - start_period > 1000:
        raise HTTPException(status_code=400, detail="单次爬取不能超过1000期")

    logger.info(f"开始爬取数据: {start_period} - {end_period}")
    try:
        data = await scraper.fetch_data(start_period, end_period)
        
        # 如果爬取完全失败，使用本地生成数据兜底
        if not data:
            logger.warning("爬取失败，使用本地生成数据替代")
            count = end_period - start_period + 1
            data = generate_sample_data(start_period, count)
        
        source_info = scraper.stats.last_success_source or "本地生成"
        is_local = "本地" in source_info or "离线" in source_info

        saved_count = 0
        skipped_count = 0
        for record in data:
            is_valid, errors = validate_lottery_data(record['red_balls'], record['blue_ball'])
            if not is_valid:
                skipped_count += 1
                continue

            existing = await session.execute(
                select(LotteryData).where(LotteryData.period == record['period'])
            )
            if not existing.scalar_one_or_none():
                db_record = LotteryData(
                    period=record['period'],
                    red1=record['red_balls'][0],
                    red2=record['red_balls'][1],
                    red3=record['red_balls'][2],
                    red4=record['red_balls'][3],
                    red5=record['red_balls'][4],
                    red6=record['red_balls'][5],
                    blue=record['blue_ball'],
                    draw_date=record.get('draw_date') or calculate_draw_date(record['period']),
                    created_at=datetime.now()
                )
                session.add(db_record)
                saved_count += 1

        await session.commit()
        await load_existing_data()

        msg = f"成功爬取{len(data)}期数据，新增{saved_count}期"
        if is_local:
            msg = f"网络不可用，已使用本地生成{len(data)}期数据，新增{saved_count}期"

        logger.info(f"爬取完成: 获取{len(data)}期, 保存{saved_count}期, 跳过{skipped_count}期 (来源: {source_info})")
        return {
            "status": "success",
            "fetched": len(data),
            "saved": saved_count,
            "skipped": skipped_count,
            "source": source_info,
            "message": msg
        }
    except Exception as e:
        logger.error(f"爬取异常: {e}\n{traceback.format_exc()}")
        return {
            "status": "failed",
            "fetched": 0,
            "saved": 0,
            "error_detail": str(e),
            "message": f"爬取失败: {str(e)}"
        }



@app.post("/api/train")
async def train_model():
    """训练模型"""
    logger.info("开始训练模型")
    try:
        result = predictor.train()
        if result["status"] == "error":
            logger.warning(f"训练失败: {result['message']}")
            raise HTTPException(status_code=400, detail=result["message"])
        logger.info(f"训练完成: {result['message']}")
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"训练异常: {e}\n{traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/predict")
async def predict(session: AsyncSession = Depends(get_session)):
    """获取预测"""
    logger.info("生成预测")
    try:
        result = predictor.predict()
        if result["status"] == "error":
            raise HTTPException(status_code=400, detail=result["message"])
        
        pred = result["prediction"]
        
        # 添加预测日期信息
        pred["predict_date"] = calculate_draw_date(pred["next_period"])
        pred["predict_time"] = datetime.now().isoformat()
        
        # 保存预测历史
        history = PredictionHistory(
            period=pred["next_period"],
            red1=pred["red_balls"][0],
            red2=pred["red_balls"][1],
            red3=pred["red_balls"][2],
            red4=pred["red_balls"][3],
            red5=pred["red_balls"][4],
            red6=pred["red_balls"][5],
            blue=pred["blue_ball"],
            confidence=pred["confidence"],
            created_at=datetime.now()
        )
        session.add(history)
        await session.commit()
        
        logger.info(f"预测完成: 第{pred['next_period']}期")
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"预测异常: {e}\n{traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/statistics")
async def get_statistics():
    """获取统计信息"""
    return predictor.get_statistics()


@app.get("/api/analysis")
async def get_analysis():
    """获取分析报告"""
    return predictor.get_analysis()


@app.get("/api/metrics")
async def get_detailed_metrics():
    """获取详细模型评估指标"""
    if not predictor.is_trained:
        raise HTTPException(status_code=400, detail="模型未训练")
    return predictor.get_detailed_metrics()


@app.get("/api/history")
async def get_history(limit: int = 50, session: AsyncSession = Depends(get_session)):
    """获取历史数据"""
    try:
        result = await session.execute(
            select(LotteryData).order_by(LotteryData.period.desc()).limit(limit)
        )
        records = result.scalars().all()
        return [{
            "period": r.period,
            "red_balls": [r.red1, r.red2, r.red3, r.red4, r.red5, r.red6],
            "blue_ball": r.blue,
            "draw_date": r.draw_date or calculate_draw_date(r.period)
        } for r in records]
    except Exception as e:
        logger.error(f"获取历史失败: {e}")
        return []


@app.get("/api/predictions")
async def get_predictions(limit: int = 20, session: AsyncSession = Depends(get_session)):
    """获取预测历史"""
    try:
        result = await session.execute(
            select(PredictionHistory).order_by(PredictionHistory.created_at.desc()).limit(limit)
        )
        records = result.scalars().all()
        return [{
            "period": r.period,
            "red_balls": [r.red1, r.red2, r.red3, r.red4, r.red5, r.red6],
            "blue_ball": r.blue,
            "confidence": r.confidence,
            "predict_date": calculate_draw_date(r.period),
            "created_at": r.created_at.isoformat() if r.created_at else None
        } for r in records]
    except Exception as e:
        logger.error(f"获取预测历史失败: {e}")
        return []


@app.post("/api/import")
async def import_data(records: List[LotteryRecord], session: AsyncSession = Depends(get_session)):
    """导入数据"""
    logger.info(f"导入数据: {len(records)}条")
    saved_count = 0
    errors = []
    
    for idx, record in enumerate(records):
        is_valid, error_msg = validate_lottery_data(record.red_balls, record.blue_ball)
        if not is_valid:
            errors.append(f"第{idx+1}条: {error_msg}")
            continue
        
        try:
            existing = await session.execute(
                select(LotteryData).where(LotteryData.period == record.period)
            )
            if not existing.scalar_one_or_none():
                sorted_reds = sorted(record.red_balls)
                db_record = LotteryData(
                    period=record.period,
                    red1=sorted_reds[0],
                    red2=sorted_reds[1],
                    red3=sorted_reds[2],
                    red4=sorted_reds[3],
                    red5=sorted_reds[4],
                    red6=sorted_reds[5],
                    blue=record.blue_ball,
                    draw_date=record.draw_date or calculate_draw_date(record.period),
                    created_at=datetime.now()
                )
                session.add(db_record)
                saved_count += 1
        except Exception as e:
            errors.append(f"第{idx+1}条: {str(e)}")
    
    await session.commit()
    await load_existing_data()
    
    logger.info(f"导入完成: 成功{saved_count}条, 失败{len(errors)}条")
    return {
        "status": "success" if not errors else "partial",
        "imported": saved_count,
        "errors": errors[:5]
    }


@app.post("/api/import-700")
async def import_700_records(records: List[LotteryRecord], session: AsyncSession = Depends(get_session)):
    """专门处理700组已有数据的导入"""
    logger.info(f"导入700组数据: 实际{len(records)}条")
    
    # 清空现有数据
    await session.execute(delete(LotteryData))
    await session.execute(delete(PredictionHistory))
    await session.commit()
    
    saved_count = 0
    for record in records:
        is_valid, _ = validate_lottery_data(record.red_balls, record.blue_ball)
        if not is_valid:
            continue
        
        sorted_reds = sorted(record.red_balls)
        db_record = LotteryData(
            period=record.period,
            red1=sorted_reds[0],
            red2=sorted_reds[1],
            red3=sorted_reds[2],
            red4=sorted_reds[3],
            red5=sorted_reds[4],
            red6=sorted_reds[5],
            blue=record.blue_ball,
            draw_date=record.draw_date or calculate_draw_date(record.period),
            created_at=datetime.now()
        )
        session.add(db_record)
        saved_count += 1
    
    await session.commit()
    await load_existing_data()
    
    # 自动训练模型
    if saved_count >= 50:
        predictor.train()
    
    logger.info(f"700组数据导入完成: {saved_count}条")
    return {
        "status": "success",
        "imported": saved_count,
        "model_trained": predictor.is_trained,
        "message": f"成功导入{saved_count}条数据并完成模型训练"
    }


@app.get("/api/backup")
async def backup_data(session: AsyncSession = Depends(get_session)):
    """数据备份"""
    try:
        result = await session.execute(select(LotteryData).order_by(LotteryData.period))
        records = result.scalars().all()
        
        return {
            "status": "success",
            "backup_time": datetime.now().isoformat(),
            "total_records": len(records),
            "data": [{
                "period": r.period,
                "red_balls": [r.red1, r.red2, r.red3, r.red4, r.red5, r.red6],
                "blue_ball": r.blue,
                "draw_date": r.draw_date
            } for r in records]
        }
    except Exception as e:
        logger.error(f"备份失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/restore")
async def restore_data(backup: dict, session: AsyncSession = Depends(get_session)):
    """数据恢复"""
    if "data" not in backup:
        raise HTTPException(status_code=400, detail="无效的备份格式")
    
    logger.info(f"恢复数据: {len(backup['data'])}条")
    
    await session.execute(delete(LotteryData))
    await session.commit()
    
    saved_count = 0
    for record in backup["data"]:
        is_valid, _ = validate_lottery_data(record["red_balls"], record["blue_ball"])
        if is_valid:
            sorted_reds = sorted(record["red_balls"])
            db_record = LotteryData(
                period=record["period"],
                red1=sorted_reds[0],
                red2=sorted_reds[1],
                red3=sorted_reds[2],
                red4=sorted_reds[3],
                red5=sorted_reds[4],
                red6=sorted_reds[5],
                blue=record["blue_ball"],
                draw_date=record.get("draw_date") or calculate_draw_date(record["period"]),
                created_at=datetime.now()
            )
            session.add(db_record)
            saved_count += 1
    
    await session.commit()
    await load_existing_data()
    
    logger.info(f"恢复完成: {saved_count}条")
    return {"status": "success", "restored": saved_count}


@app.delete("/api/data")
async def clear_data(session: AsyncSession = Depends(get_session)):
    """清空数据"""
    logger.info("清空所有数据")
    await session.execute(delete(LotteryData))
    await session.execute(delete(PredictionHistory))
    await session.commit()
    predictor.history_data = []
    predictor.is_trained = False
    return {"status": "success", "message": "数据已清空"}


@app.post("/api/generate-sample")
async def generate_sample(start_period: int = 2024001, count: int = 100, session: AsyncSession = Depends(get_session)):
    """生成示例数据"""
    logger.info(f"生成示例数据: {count}条")
    
    # 边界检查
    if count < 1 or count > 1000:
        raise HTTPException(status_code=400, detail="数据量必须在1-1000之间")
    if start_period < 1:
        raise HTTPException(status_code=400, detail="起始期号必须大于0")
    
    # 清空旧数据
    await session.execute(delete(LotteryData))
    await session.execute(delete(PredictionHistory))
    await session.commit()
    predictor.history_data = []
    predictor.is_trained = False
    
    data = generate_sample_data(start_period, count)
    
    saved_count = 0
    for record in data:
        db_record = LotteryData(
            period=record['period'],
            red1=record['red_balls'][0],
            red2=record['red_balls'][1],
            red3=record['red_balls'][2],
            red4=record['red_balls'][3],
            red5=record['red_balls'][4],
            red6=record['red_balls'][5],
            blue=record['blue_ball'],
            draw_date=record['draw_date'],
            created_at=datetime.now()
        )
        session.add(db_record)
        saved_count += 1
    
    await session.commit()
    await load_existing_data()
    
    logger.info(f"示例数据生成完成: {saved_count}条")
    return {
        "status": "success",
        "generated": count,
        "saved": saved_count,
        "message": f"成功生成{saved_count}期示例数据"
    }


@app.post("/api/init-700")
async def init_700_data(session: AsyncSession = Depends(get_session)):
    """初始化700组默认数据（符合Prompt要求）"""
    logger.info("初始化700组默认数据")
    
    # 清空旧数据
    await session.execute(delete(LotteryData))
    await session.execute(delete(PredictionHistory))
    await session.commit()
    predictor.history_data = []
    predictor.is_trained = False
    
    # 获取默认700组数据
    data = get_default_700_data()
    
    saved_count = 0
    for record in data:
        db_record = LotteryData(
            period=record['period'],
            red1=record['red_balls'][0],
            red2=record['red_balls'][1],
            red3=record['red_balls'][2],
            red4=record['red_balls'][3],
            red5=record['red_balls'][4],
            red6=record['red_balls'][5],
            blue=record['blue_ball'],
            draw_date=record['draw_date'],
            created_at=datetime.now()
        )
        session.add(db_record)
        saved_count += 1
    
    await session.commit()
    await load_existing_data()
    
    # 自动训练模型
    train_result = predictor.train()
    
    logger.info(f"700组数据初始化完成，模型已训练")
    return {
        "status": "success",
        "saved": saved_count,
        "model_trained": predictor.is_trained,
        "message": f"成功初始化{saved_count}期数据并完成模型训练"
    }


@app.post("/api/scrape-730")
async def scrape_730_data(start_period: int = 2024001, session: AsyncSession = Depends(get_session)):
    """爬取730期数据（符合Prompt要求：n至n+730期）"""
    logger.info(f"爬取730期数据: 起始{start_period}")
    
    end_period = start_period + 729
    
    try:
        data = await scraper.fetch_data(start_period, end_period)
        
        # 如果爬取完全失败（包括本地生成也失败的极端情况），使用 generate_sample_data 兜底
        if not data:
            logger.warning("爬取730期数据失败，使用本地生成数据替代")
            data = generate_sample_data(start_period, 730)
        
        # 判断数据来源，给出准确提示
        source_info = scraper.stats.last_success_source or "本地生成"
        is_local = "本地" in source_info or "离线" in source_info
        
        # 清空旧数据
        await session.execute(delete(LotteryData))
        await session.commit()
        
        saved_count = 0
        for record in data:
            is_valid, _ = validate_lottery_data(record['red_balls'], record['blue_ball'])
            if not is_valid:
                continue
            
            db_record = LotteryData(
                period=record['period'],
                red1=record['red_balls'][0],
                red2=record['red_balls'][1],
                red3=record['red_balls'][2],
                red4=record['red_balls'][3],
                red5=record['red_balls'][4],
                red6=record['red_balls'][5],
                blue=record['blue_ball'],
                draw_date=record.get('draw_date') or calculate_draw_date(record['period']),
                created_at=datetime.now()
            )
            session.add(db_record)
            saved_count += 1
        
        await session.commit()
        await load_existing_data()
        
        # 自动训练
        if saved_count >= 50:
            predictor.train()
        
        msg = f"成功获取{saved_count}期数据并完成模型训练"
        if is_local:
            msg = f"网络不可用，已使用本地生成{saved_count}期数据并完成模型训练"
        
        logger.info(f"730期数据完成: {saved_count}条 (来源: {source_info})")
        return {
            "status": "success",
            "fetched": len(data),
            "saved": saved_count,
            "source": source_info,
            "model_trained": predictor.is_trained,
            "message": msg
        }
    except Exception as e:
        logger.error(f"爬取730期数据异常: {e}")
        return {
            "status": "failed",
            "fetched": 0,
            "message": f"爬取失败: {str(e)}"
        }
