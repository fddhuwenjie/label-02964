"""预测模型模块 - 增强版（完整评估指标）"""
import numpy as np
from typing import List, Dict, Tuple, Optional
from collections import Counter
import random
from datetime import datetime
from dataclasses import dataclass, field

from .logger import logger


@dataclass
class ModelMetrics:
    """模型评估指标 - 完整版"""
    # 基础指标
    accuracy: float = 0.0
    precision: float = 0.0
    recall: float = 0.0
    f1_score: float = 0.0
    
    # 交叉验证
    cross_val_scores: List[float] = field(default_factory=list)
    cross_val_mean: float = 0.0
    cross_val_std: float = 0.0
    
    # 详细指标
    red_ball_accuracy: float = 0.0  # 红球命中率
    blue_ball_accuracy: float = 0.0  # 蓝球命中率
    top3_hit_rate: float = 0.0  # 前3热门号命中率
    top5_hit_rate: float = 0.0  # 前5热门号命中率
    
    # 混淆矩阵相关
    true_positives: int = 0
    false_positives: int = 0
    true_negatives: int = 0
    false_negatives: int = 0
    
    # 其他指标
    mae: float = 0.0  # 平均绝对误差
    rmse: float = 0.0  # 均方根误差
    coverage: float = 0.0  # 号码覆盖率
    
    # 元数据
    train_time: Optional[str] = None
    data_count: int = 0
    version: str = "2.2"
    evaluation_method: str = "5-fold cross-validation"


@dataclass
class EvaluationReport:
    """评估报告"""
    metrics: ModelMetrics
    summary: str = ""
    recommendations: List[str] = field(default_factory=list)
    confidence_level: str = "low"  # low, medium, high


class LotteryPredictor:
    """彩票预测模型 - 多策略融合 + 增强评估 + 高级算法"""
    
    def __init__(self):
        self.history_data: List[Dict] = []
        self.is_trained: bool = False
        
        # 统计特征
        self.red_frequency = Counter()
        self.blue_frequency = Counter()
        self.red_pairs = Counter()
        self.red_triples = Counter()
        self.weighted_red_freq = Counter()
        self.weighted_blue_freq = Counter()
        
        # 遗漏值
        self.red_missing = {i: 0 for i in range(1, 34)}
        self.blue_missing = {i: 0 for i in range(1, 17)}
        
        # 高级特征
        self.red_consecutive = Counter()  # 连号统计
        self.red_zone_dist = []  # 区间分布
        self.odd_even_ratio = []  # 奇偶比
        self.sum_values = []  # 和值分布
        self.span_values = []  # 跨度分布
        
        # 马尔可夫转移矩阵
        self.markov_red = {}
        self.markov_blue = {}
        
        # 模型指标
        self.metrics = ModelMetrics()
        
        # 策略权重（动态调整）
        self.strategy_weights = {
            "frequency": 0.30,
            "hot_cold": 0.20,
            "missing": 0.15,
            "combination": 0.15,
            "markov": 0.10,
            "pattern": 0.10
        }
    
    def load_data(self, data: List[Dict]):
        """加载历史数据"""
        self.history_data = sorted(data, key=lambda x: x['period'])
        self._analyze_patterns()
        logger.info(f"加载数据: {len(self.history_data)}条")
    
    def _analyze_patterns(self):
        """分析历史数据模式（增强版）"""
        self._reset_statistics()
        
        prev_red = None
        prev_blue = None
        
        for record in self.history_data:
            red_balls = record['red_balls']
            blue_ball = record['blue_ball']
            
            self._analyze_frequency(red_balls, blue_ball)
            self._analyze_combinations(red_balls)
            self._analyze_patterns_detail(red_balls)
            self._analyze_markov(red_balls, blue_ball, prev_red, prev_blue)
            
            prev_red = red_balls
            prev_blue = blue_ball
        
        self._calculate_missing_values()
    
    def _reset_statistics(self):
        """重置所有统计数据"""
        self.red_frequency.clear()
        self.blue_frequency.clear()
        self.red_pairs.clear()
        self.red_triples.clear()
        self.red_consecutive.clear()
        self.red_zone_dist = []
        self.odd_even_ratio = []
        self.sum_values = []
        self.span_values = []
        self.markov_red = {}
        self.markov_blue = {}
        self.red_missing = {i: 0 for i in range(1, 34)}
        self.blue_missing = {i: 0 for i in range(1, 17)}
    
    def _analyze_frequency(self, red_balls: List[int], blue_ball: int):
        """分析频率"""
        for ball in red_balls:
            self.red_frequency[ball] += 1
        self.blue_frequency[blue_ball] += 1
    
    def _analyze_combinations(self, red_balls: List[int]):
        """分析组合（配对和三连）"""
        from itertools import combinations
        
        # 配对统计
        for pair in combinations(sorted(red_balls), 2):
            self.red_pairs[pair] += 1
        
        # 三连组合
        for triple in combinations(sorted(red_balls), 3):
            self.red_triples[triple] += 1
    
    def _analyze_patterns_detail(self, red_balls: List[int]):
        """分析详细模式"""
        sorted_balls = sorted(red_balls)
        
        # 连号统计
        consecutive_count = sum(
            1 for i in range(len(sorted_balls) - 1) 
            if sorted_balls[i + 1] - sorted_balls[i] == 1
        )
        self.red_consecutive[consecutive_count] += 1
        
        # 区间分布 (1-11, 12-22, 23-33)
        zone1 = sum(1 for b in red_balls if 1 <= b <= 11)
        zone2 = sum(1 for b in red_balls if 12 <= b <= 22)
        zone3 = sum(1 for b in red_balls if 23 <= b <= 33)
        self.red_zone_dist.append((zone1, zone2, zone3))
        
        # 奇偶比
        self.odd_even_ratio.append(sum(1 for b in red_balls if b % 2 == 1))
        
        # 和值和跨度
        self.sum_values.append(sum(red_balls))
        self.span_values.append(max(red_balls) - min(red_balls))
    
    def _analyze_markov(self, red_balls: List[int], blue_ball: int, 
                        prev_red: Optional[List[int]], prev_blue: Optional[int]):
        """分析马尔可夫转移"""
        if prev_red:
            for ball in red_balls:
                for prev_ball in prev_red:
                    if prev_ball not in self.markov_red:
                        self.markov_red[prev_ball] = Counter()
                    self.markov_red[prev_ball][ball] += 1
        
        if prev_blue is not None:
            if prev_blue not in self.markov_blue:
                self.markov_blue[prev_blue] = Counter()
            self.markov_blue[prev_blue][blue_ball] += 1
    
    def _calculate_missing_values(self):
        """计算遗漏值"""
        for ball in range(1, 34):
            self.red_missing[ball] = 0
            for record in reversed(self.history_data[-100:]):
                if ball in record['red_balls']:
                    break
                self.red_missing[ball] += 1
        
        for ball in range(1, 17):
            self.blue_missing[ball] = 0
            for record in reversed(self.history_data[-100:]):
                if ball == record['blue_ball']:
                    break
                self.blue_missing[ball] += 1
    
    def train(self) -> Dict:
        """训练模型"""
        if len(self.history_data) < 50:
            return {"status": "error", "message": "数据量不足，至少需要50期数据"}
        
        logger.info(f"开始训练模型，数据量: {len(self.history_data)}")
        start_time = datetime.now()
        
        try:
            # 训练加权模型
            self._train_weighted_model()
            
            # 完整评估
            evaluation = self._comprehensive_evaluation()
            
            self.metrics = evaluation.metrics
            self.is_trained = True
            train_duration = (datetime.now() - start_time).total_seconds()
            
            logger.info(f"模型训练完成，耗时{train_duration:.2f}秒，准确率{self.metrics.accuracy:.4f}")
            
            return {
                "status": "success",
                "message": f"模型训练完成，使用{len(self.history_data)}期数据",
                "data_count": len(self.history_data),
                "train_duration": round(train_duration, 2),
                "model_version": self.metrics.version,
                "evaluation": {
                    "accuracy": round(self.metrics.accuracy, 4),
                    "precision": round(self.metrics.precision, 4),
                    "recall": round(self.metrics.recall, 4),
                    "f1_score": round(self.metrics.f1_score, 4),
                    "cross_val_mean": round(self.metrics.cross_val_mean, 4),
                    "cross_val_std": round(self.metrics.cross_val_std, 4),
                    "red_ball_accuracy": round(self.metrics.red_ball_accuracy, 4),
                    "blue_ball_accuracy": round(self.metrics.blue_ball_accuracy, 4),
                    "top3_hit_rate": round(self.metrics.top3_hit_rate, 4),
                    "top5_hit_rate": round(self.metrics.top5_hit_rate, 4),
                    "mae": round(self.metrics.mae, 4),
                    "rmse": round(self.metrics.rmse, 4),
                    "coverage": round(self.metrics.coverage, 4),
                    "confidence_level": evaluation.confidence_level
                },
                "recommendations": evaluation.recommendations
            }
        except Exception as e:
            logger.error(f"模型训练失败: {e}")
            return {"status": "error", "message": str(e)}
    
    def _comprehensive_evaluation(self) -> EvaluationReport:
        """综合评估模型"""
        metrics = ModelMetrics(
            data_count=len(self.history_data),
            train_time=datetime.now().isoformat()
        )
        
        # 1. K折交叉验证
        cv_scores = self._cross_validate(folds=5)
        metrics.cross_val_scores = cv_scores
        metrics.cross_val_mean = np.mean(cv_scores) if cv_scores else 0.0
        metrics.cross_val_std = np.std(cv_scores) if cv_scores else 0.0
        
        # 2. 红球/蓝球分别评估
        red_acc, blue_acc = self._evaluate_ball_accuracy()
        metrics.red_ball_accuracy = red_acc
        metrics.blue_ball_accuracy = blue_acc
        
        # 3. 热门号命中率
        metrics.top3_hit_rate = self._evaluate_top_n_hit_rate(3)
        metrics.top5_hit_rate = self._evaluate_top_n_hit_rate(5)
        
        # 4. 计算精确率、召回率、F1
        precision, recall, f1, tp, fp, tn, fn = self._calculate_precision_recall()
        metrics.precision = precision
        metrics.recall = recall
        metrics.f1_score = f1
        metrics.true_positives = tp
        metrics.false_positives = fp
        metrics.true_negatives = tn
        metrics.false_negatives = fn
        
        # 5. 计算MAE和RMSE
        metrics.mae, metrics.rmse = self._calculate_error_metrics()
        
        # 6. 号码覆盖率
        metrics.coverage = self._calculate_coverage()
        
        # 7. 综合准确率
        metrics.accuracy = (metrics.cross_val_mean * 0.4 + 
                          metrics.red_ball_accuracy * 0.3 + 
                          metrics.blue_ball_accuracy * 0.2 +
                          metrics.top5_hit_rate * 0.1)
        
        # 生成评估报告
        recommendations = []
        confidence_level = "low"
        
        if len(self.history_data) < 100:
            recommendations.append("建议增加更多历史数据以提高预测准确性")
        if metrics.cross_val_std > 0.1:
            recommendations.append("模型稳定性较差，建议检查数据质量")
        if metrics.red_ball_accuracy < 0.2:
            recommendations.append("红球预测准确率较低，建议调整策略权重")
        if metrics.blue_ball_accuracy < 0.1:
            recommendations.append("蓝球预测准确率较低，建议增加蓝球分析维度")
        
        if metrics.accuracy >= 0.35:
            confidence_level = "high"
        elif metrics.accuracy >= 0.25:
            confidence_level = "medium"
        
        summary = f"模型评估完成: 准确率{metrics.accuracy:.2%}, 置信度{confidence_level}"
        
        return EvaluationReport(
            metrics=metrics,
            summary=summary,
            recommendations=recommendations,
            confidence_level=confidence_level
        )
    
    def _evaluate_ball_accuracy(self) -> Tuple[float, float]:
        """分别评估红球和蓝球准确率"""
        if len(self.history_data) < 20:
            return 0.0, 0.0
        
        test_size = min(20, len(self.history_data) // 5)
        test_data = self.history_data[-test_size:]
        train_data = self.history_data[:-test_size]
        
        # 基于训练数据计算频率
        train_red_freq = Counter()
        train_blue_freq = Counter()
        for r in train_data:
            for b in r['red_balls']:
                train_red_freq[b] += 1
            train_blue_freq[r['blue_ball']] += 1
        
        red_hits = 0
        blue_hits = 0
        total_red = 0
        total_blue = 0
        
        top_reds = [b for b, _ in train_red_freq.most_common(15)]
        top_blues = [b for b, _ in train_blue_freq.most_common(5)]
        
        for record in test_data:
            # 红球命中
            hits = len(set(record['red_balls']) & set(top_reds))
            red_hits += hits
            total_red += 6
            
            # 蓝球命中
            if record['blue_ball'] in top_blues:
                blue_hits += 1
            total_blue += 1
        
        red_acc = red_hits / total_red if total_red > 0 else 0
        blue_acc = blue_hits / total_blue if total_blue > 0 else 0
        
        return red_acc, blue_acc
    
    def _evaluate_top_n_hit_rate(self, n: int) -> float:
        """评估前N热门号命中率"""
        if len(self.history_data) < 30:
            return 0.0
        
        test_size = min(10, len(self.history_data) // 10)
        test_data = self.history_data[-test_size:]
        train_data = self.history_data[:-test_size]
        
        train_freq = Counter()
        for r in train_data:
            for b in r['red_balls']:
                train_freq[b] += 1
        
        top_n = [b for b, _ in train_freq.most_common(n)]
        
        hits = 0
        total = 0
        for record in test_data:
            hits += len(set(record['red_balls']) & set(top_n))
            total += n
        
        return hits / total if total > 0 else 0
    
    def _calculate_precision_recall(self) -> Tuple[float, float, float, int, int, int, int]:
        """计算精确率、召回率和F1分数"""
        if len(self.history_data) < 30:
            return 0.0, 0.0, 0.0, 0, 0, 0, 0
        
        test_size = min(10, len(self.history_data) // 10)
        test_data = self.history_data[-test_size:]
        train_data = self.history_data[:-test_size]
        
        # 基于训练数据预测
        train_freq = Counter()
        for r in train_data:
            for b in r['red_balls']:
                train_freq[b] += 1
        
        predicted_set = set(b for b, _ in train_freq.most_common(15))
        
        tp = fp = tn = fn = 0
        
        for record in test_data:
            actual_set = set(record['red_balls'])
            all_balls = set(range(1, 34))
            
            tp += len(predicted_set & actual_set)
            fp += len(predicted_set - actual_set)
            fn += len(actual_set - predicted_set)
            tn += len(all_balls - predicted_set - actual_set)
        
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0
        
        return precision, recall, f1, tp, fp, tn, fn
    
    def _calculate_error_metrics(self) -> Tuple[float, float]:
        """计算MAE和RMSE"""
        if len(self.history_data) < 30:
            return 0.0, 0.0
        
        test_size = min(10, len(self.history_data) // 10)
        test_data = self.history_data[-test_size:]
        train_data = self.history_data[:-test_size]
        
        # 计算预测值与实际值的差异
        train_freq = Counter()
        for r in train_data:
            for b in r['red_balls']:
                train_freq[b] += 1
        
        predicted = [b for b, _ in train_freq.most_common(6)]
        
        errors = []
        for record in test_data:
            actual = sorted(record['red_balls'])
            pred = sorted(predicted)
            for a, p in zip(actual, pred):
                errors.append(abs(a - p))
        
        mae = np.mean(errors) if errors else 0
        rmse = np.sqrt(np.mean([e**2 for e in errors])) if errors else 0
        
        return mae, rmse
    
    def _calculate_coverage(self) -> float:
        """计算号码覆盖率"""
        if not self.history_data:
            return 0.0
        
        all_reds = set()
        all_blues = set()
        
        for record in self.history_data:
            all_reds.update(record['red_balls'])
            all_blues.add(record['blue_ball'])
        
        red_coverage = len(all_reds) / 33
        blue_coverage = len(all_blues) / 16
        
        return (red_coverage + blue_coverage) / 2
    
    def _train_weighted_model(self):
        """训练加权统计模型"""
        self.weighted_red_freq = Counter()
        self.weighted_blue_freq = Counter()
        
        total = len(self.history_data)
        
        for idx, record in enumerate(self.history_data):
            # 指数衰减权重
            weight = np.exp((idx - total) / (total * 0.3))
            
            for ball in record['red_balls']:
                self.weighted_red_freq[ball] += weight
            self.weighted_blue_freq[record['blue_ball']] += weight
    
    def _cross_validate(self, folds: int = 5) -> List[float]:
        """K折交叉验证"""
        if len(self.history_data) < folds * 10:
            return [0.15]
        
        scores = []
        fold_size = len(self.history_data) // folds
        
        for i in range(folds):
            test_start = i * fold_size
            test_end = test_start + fold_size
            
            test_data = self.history_data[test_start:test_end]
            train_data = self.history_data[:test_start] + self.history_data[test_end:]
            
            if len(train_data) < 30:
                continue
            
            # 在训练集上计算频率
            train_freq = Counter()
            for record in train_data:
                for ball in record['red_balls']:
                    train_freq[ball] += 1
            
            # 在测试集上评估
            fold_score = 0
            for record in test_data:
                top_predicted = [b for b, _ in train_freq.most_common(15)]
                hits = len(set(record['red_balls']) & set(top_predicted))
                fold_score += hits / 6
            
            scores.append(fold_score / len(test_data))
        
        return scores
    
    def predict(self, num_predictions: int = 1) -> Dict:
        """生成预测"""
        if not self.is_trained and len(self.history_data) < 50:
            return {"status": "error", "message": "模型未训练或数据不足"}
        
        predictions = []
        for _ in range(num_predictions):
            red_balls = self._predict_red_balls()
            blue_ball = self._predict_blue_ball()
            confidence = self._calculate_confidence(red_balls, blue_ball)
            
            predictions.append({
                "red_balls": sorted(red_balls),
                "blue_ball": blue_ball,
                "confidence": round(confidence, 4)
            })
        
        next_period = self.history_data[-1]['period'] + 1 if self.history_data else 1
        
        logger.info(f"生成预测: 第{next_period}期")
        
        if num_predictions == 1:
            return {
                "status": "success",
                "prediction": {
                    **predictions[0],
                    "next_period": next_period
                }
            }
        
        return {
            "status": "success",
            "predictions": predictions,
            "next_period": next_period
        }
    
    def _predict_red_balls(self) -> List[int]:
        """预测红球（增强版 - 多策略融合）"""
        candidates = Counter()
        
        # 策略1: 加权频率 (30%)
        freq_balls = self._frequency_selection(10)
        for ball in freq_balls:
            candidates[ball] += self.strategy_weights["frequency"] * 10
        
        # 策略2: 冷热号 (20%)
        hot_cold = self._hot_cold_selection()
        for ball in hot_cold:
            candidates[ball] += self.strategy_weights["hot_cold"] * 10
        
        # 策略3: 遗漏值 (15%)
        missing_balls = self._missing_selection()
        for ball in missing_balls:
            candidates[ball] += self.strategy_weights["missing"] * 10
        
        # 策略4: 组合分析 (15%)
        combo_balls = self._combination_selection()
        for ball in combo_balls:
            candidates[ball] += self.strategy_weights["combination"] * 10
        
        # 策略5: 马尔可夫预测 (10%)
        markov_balls = self._markov_selection()
        for ball in markov_balls:
            candidates[ball] += self.strategy_weights["markov"] * 10
        
        # 策略6: 模式匹配 (10%)
        pattern_balls = self._pattern_selection()
        for ball in pattern_balls:
            candidates[ball] += self.strategy_weights["pattern"] * 10
        
        # 选择得分最高的号码
        selected = [ball for ball, _ in candidates.most_common(6)]
        
        # 确保选够6个
        while len(selected) < 6:
            for ball in range(1, 34):
                if ball not in selected:
                    selected.append(ball)
                    break
        
        # 应用约束优化
        selected = self._apply_constraints(selected[:6])
        
        return sorted(selected)
    
    def _markov_selection(self) -> List[int]:
        """马尔可夫链预测"""
        if not self.markov_red or not self.history_data:
            return random.sample(range(1, 34), 4)
        
        last_red = self.history_data[-1]['red_balls']
        predicted = Counter()
        
        for ball in last_red:
            if ball in self.markov_red:
                for next_ball, count in self.markov_red[ball].most_common(5):
                    predicted[next_ball] += count
        
        if not predicted:
            return random.sample(range(1, 34), 4)
        
        return [b for b, _ in predicted.most_common(4)]
    
    def _pattern_selection(self) -> List[int]:
        """模式匹配预测"""
        if len(self.history_data) < 30:
            return random.sample(range(1, 34), 4)
        
        # 分析最近的奇偶比和区间分布
        recent_odd = self.odd_even_ratio[-10:] if self.odd_even_ratio else []
        avg_odd = sum(recent_odd) / len(recent_odd) if recent_odd else 3
        
        recent_zones = self.red_zone_dist[-10:] if self.red_zone_dist else []
        if recent_zones:
            avg_zone1 = sum(z[0] for z in recent_zones) / len(recent_zones)
            avg_zone2 = sum(z[1] for z in recent_zones) / len(recent_zones)
            avg_zone3 = sum(z[2] for z in recent_zones) / len(recent_zones)
        else:
            avg_zone1 = avg_zone2 = avg_zone3 = 2
        
        # 根据模式选择号码
        selected = []
        
        # 从各区间选择
        zone1_balls = [b for b in range(1, 12) if b not in selected]
        zone2_balls = [b for b in range(12, 23) if b not in selected]
        zone3_balls = [b for b in range(23, 34) if b not in selected]
        
        # 按区间分布选择
        if zone1_balls:
            selected.extend(random.sample(zone1_balls, min(int(avg_zone1), len(zone1_balls))))
        if zone2_balls:
            selected.extend(random.sample(zone2_balls, min(int(avg_zone2), len(zone2_balls))))
        if zone3_balls:
            remaining = 4 - len(selected)
            if remaining > 0:
                selected.extend(random.sample(zone3_balls, min(remaining, len(zone3_balls))))
        
        return selected[:4]
    
    def _apply_constraints(self, balls: List[int]) -> List[int]:
        """应用约束优化"""
        balls = list(set(balls))
        
        # 确保奇偶平衡 (目标: 3:3 或 4:2)
        odd_count = sum(1 for b in balls if b % 2 == 1)
        
        if odd_count < 2:
            # 需要更多奇数
            odd_candidates = [b for b in range(1, 34, 2) if b not in balls]
            while odd_count < 3 and odd_candidates and len(balls) < 6:
                new_ball = random.choice(odd_candidates)
                balls.append(new_ball)
                odd_candidates.remove(new_ball)
                odd_count += 1
        elif odd_count > 4:
            # 需要更多偶数
            even_candidates = [b for b in range(2, 34, 2) if b not in balls]
            while odd_count > 4 and even_candidates and len(balls) < 6:
                new_ball = random.choice(even_candidates)
                balls.append(new_ball)
                even_candidates.remove(new_ball)
        
        # 确保区间分布
        zone1 = [b for b in balls if 1 <= b <= 11]
        zone2 = [b for b in balls if 12 <= b <= 22]
        zone3 = [b for b in balls if 23 <= b <= 33]
        
        # 每个区间至少1个
        if not zone1 and len(balls) < 6:
            candidates = [b for b in range(1, 12) if b not in balls]
            if candidates:
                balls.append(random.choice(candidates))
        if not zone2 and len(balls) < 6:
            candidates = [b for b in range(12, 23) if b not in balls]
            if candidates:
                balls.append(random.choice(candidates))
        if not zone3 and len(balls) < 6:
            candidates = [b for b in range(23, 34) if b not in balls]
            if candidates:
                balls.append(random.choice(candidates))
        
        # 补足6个
        while len(balls) < 6:
            candidate = random.randint(1, 33)
            if candidate not in balls:
                balls.append(candidate)
        
        return balls[:6]
    
    def _frequency_selection(self, count: int) -> List[int]:
        """频率选择"""
        if not self.weighted_red_freq:
            return random.sample(range(1, 34), min(count, 33))
        
        top_balls = [b for b, _ in self.weighted_red_freq.most_common(count + 5)]
        return random.sample(top_balls, min(count, len(top_balls)))
    
    def _hot_cold_selection(self) -> List[int]:
        """冷热号选择"""
        if len(self.history_data) < 10:
            return random.sample(range(1, 34), 6)
        
        recent = self.history_data[-15:]
        recent_freq = Counter()
        for r in recent:
            for b in r['red_balls']:
                recent_freq[b] += 1
        
        hot = [b for b, _ in recent_freq.most_common(3)]
        
        all_balls = set(range(1, 34))
        cold_candidates = list(all_balls - set(recent_freq.keys()))
        if len(cold_candidates) < 3:
            cold_candidates.extend([b for b, _ in recent_freq.most_common()[:-4:-1]])
        cold = random.sample(cold_candidates, min(3, len(cold_candidates)))
        
        return hot + cold
    
    def _missing_selection(self) -> List[int]:
        """遗漏值选择"""
        sorted_missing = sorted(self.red_missing.items(), key=lambda x: x[1])
        mid_start = len(sorted_missing) // 4
        mid_end = len(sorted_missing) * 3 // 4
        candidates = [b for b, _ in sorted_missing[mid_start:mid_end]]
        return random.sample(candidates, min(6, len(candidates)))
    
    def _combination_selection(self) -> List[int]:
        """组合选择"""
        if not self.red_pairs:
            return random.sample(range(1, 34), 4)
        
        top_pairs = self.red_pairs.most_common(20)
        pair_balls = Counter()
        for (b1, b2), count in top_pairs:
            pair_balls[b1] += count
            pair_balls[b2] += count
        
        return [b for b, _ in pair_balls.most_common(4)]
    
    def _predict_blue_ball(self) -> int:
        """预测蓝球"""
        if not self.weighted_blue_freq:
            return random.randint(1, 16)
        
        candidates = []
        candidates.extend([b for b, _ in self.weighted_blue_freq.most_common(5)])
        
        sorted_missing = sorted(self.blue_missing.items(), key=lambda x: x[1], reverse=True)
        candidates.extend([b for b, _ in sorted_missing[:3]])
        
        return random.choice(candidates) if candidates else random.randint(1, 16)
    
    def _calculate_confidence(self, red_balls: List[int], blue_ball: int) -> float:
        """计算置信度"""
        if not self.history_data:
            return 0.1
        
        score = 0.1
        
        # 红球频率得分
        if self.red_frequency:
            red_score = sum(self.red_frequency.get(b, 0) for b in red_balls)
            max_score = sum(c for _, c in self.red_frequency.most_common(6))
            if max_score > 0:
                score += 0.3 * (red_score / max_score)
        
        # 蓝球频率得分
        if self.blue_frequency:
            blue_score = self.blue_frequency.get(blue_ball, 0)
            max_blue = self.blue_frequency.most_common(1)[0][1] if self.blue_frequency else 1
            score += 0.15 * (blue_score / max_blue)
        
        # 配对得分
        if self.red_pairs:
            pair_score = 0
            for i in range(len(red_balls)):
                for j in range(i + 1, len(red_balls)):
                    pair = tuple(sorted([red_balls[i], red_balls[j]]))
                    pair_score += self.red_pairs.get(pair, 0)
            max_pair = sum(c for _, c in self.red_pairs.most_common(15))
            if max_pair > 0:
                score += 0.15 * min(pair_score / max_pair, 1)
        
        # 数据量加成
        score += min(len(self.history_data) / 500, 1) * 0.1
        
        return min(score, 0.85)
    
    def get_statistics(self) -> Dict:
        """获取统计信息（增强版）"""
        return {
            "total_records": len(self.history_data),
            "red_frequency": dict(self.red_frequency.most_common(10)),
            "blue_frequency": dict(self.blue_frequency.most_common(5)),
            "is_trained": self.is_trained,
            "latest_period": self.history_data[-1]['period'] if self.history_data else None,
            "model_metrics": {
                "accuracy": round(self.metrics.accuracy, 4),
                "precision": round(self.metrics.precision, 4),
                "recall": round(self.metrics.recall, 4),
                "f1_score": round(self.metrics.f1_score, 4),
                "cross_val_mean": round(self.metrics.cross_val_mean, 4),
                "cross_val_std": round(self.metrics.cross_val_std, 4),
                "red_ball_accuracy": round(self.metrics.red_ball_accuracy, 4),
                "blue_ball_accuracy": round(self.metrics.blue_ball_accuracy, 4),
                "top3_hit_rate": round(self.metrics.top3_hit_rate, 4),
                "top5_hit_rate": round(self.metrics.top5_hit_rate, 4),
                "mae": round(self.metrics.mae, 4),
                "rmse": round(self.metrics.rmse, 4),
                "coverage": round(self.metrics.coverage, 4),
                "train_time": self.metrics.train_time,
                "version": self.metrics.version
            },
            "red_missing_top5": dict(sorted(self.red_missing.items(), key=lambda x: x[1], reverse=True)[:5]),
            "blue_missing_top3": dict(sorted(self.blue_missing.items(), key=lambda x: x[1], reverse=True)[:3]),
            "strategy_weights": self.strategy_weights
        }
    
    def get_detailed_metrics(self) -> Dict:
        """获取详细评估指标"""
        return {
            "basic_metrics": {
                "accuracy": round(self.metrics.accuracy, 4),
                "precision": round(self.metrics.precision, 4),
                "recall": round(self.metrics.recall, 4),
                "f1_score": round(self.metrics.f1_score, 4)
            },
            "cross_validation": {
                "scores": [round(s, 4) for s in self.metrics.cross_val_scores],
                "mean": round(self.metrics.cross_val_mean, 4),
                "std": round(self.metrics.cross_val_std, 4),
                "method": self.metrics.evaluation_method
            },
            "ball_accuracy": {
                "red_ball": round(self.metrics.red_ball_accuracy, 4),
                "blue_ball": round(self.metrics.blue_ball_accuracy, 4),
                "top3_hit_rate": round(self.metrics.top3_hit_rate, 4),
                "top5_hit_rate": round(self.metrics.top5_hit_rate, 4)
            },
            "confusion_matrix": {
                "true_positives": self.metrics.true_positives,
                "false_positives": self.metrics.false_positives,
                "true_negatives": self.metrics.true_negatives,
                "false_negatives": self.metrics.false_negatives
            },
            "error_metrics": {
                "mae": round(self.metrics.mae, 4),
                "rmse": round(self.metrics.rmse, 4)
            },
            "coverage": round(self.metrics.coverage, 4),
            "metadata": {
                "data_count": self.metrics.data_count,
                "train_time": self.metrics.train_time,
                "version": self.metrics.version
            }
        }
    
    def get_analysis(self) -> Dict:
        """获取分析报告"""
        if not self.history_data:
            return {"status": "error", "message": "无数据"}
        
        recent = self.history_data[-30:] if len(self.history_data) >= 30 else self.history_data
        
        # 奇偶比
        odd_counts = [sum(1 for b in r['red_balls'] if b % 2 == 1) for r in recent]
        avg_odd = sum(odd_counts) / len(odd_counts)
        
        # 大小比
        big_counts = [sum(1 for b in r['red_balls'] if b > 16) for r in recent]
        avg_big = sum(big_counts) / len(big_counts)
        
        # 和值
        sum_values = [sum(r['red_balls']) for r in recent]
        avg_sum = sum(sum_values) / len(sum_values)
        
        return {
            "status": "success",
            "analysis": {
                "avg_odd_count": round(avg_odd, 2),
                "avg_big_count": round(avg_big, 2),
                "avg_sum_value": round(avg_sum, 2),
                "sum_range": [min(sum_values), max(sum_values)],
                "top_pairs": [{"pair": list(p), "count": c} for p, c in self.red_pairs.most_common(10)],
                "recent_trend": {
                    "hot_reds": [b for b, _ in Counter(b for r in recent for b in r['red_balls']).most_common(5)],
                    "hot_blues": [b for b, _ in Counter(r['blue_ball'] for r in recent).most_common(3)]
                },
                "strategy_weights": self.strategy_weights
            }
        }
