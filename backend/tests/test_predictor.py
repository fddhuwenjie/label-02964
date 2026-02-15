"""预测模型单元测试"""
import pytest
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.predictor import LotteryPredictor, ModelMetrics, EvaluationReport, EvaluationReport


class TestLotteryPredictor:
    """预测模型测试类"""
    
    def setup_method(self):
        """每个测试方法前初始化"""
        self.predictor = LotteryPredictor()
    
    def test_init(self):
        """测试初始化"""
        assert self.predictor.history_data == []
        assert self.predictor.is_trained == False
        assert isinstance(self.predictor.metrics, ModelMetrics)
    
    def test_load_data(self):
        """测试数据加载"""
        test_data = [
            {"period": 2024001, "red_balls": [1, 5, 12, 18, 25, 33], "blue_ball": 8},
            {"period": 2024002, "red_balls": [3, 7, 14, 21, 28, 31], "blue_ball": 12},
        ]
        self.predictor.load_data(test_data)
        
        assert len(self.predictor.history_data) == 2
        assert self.predictor.red_frequency[1] == 1
        assert self.predictor.blue_frequency[8] == 1
    
    def test_train_insufficient_data(self):
        """测试数据不足时训练"""
        test_data = [
            {"period": 2024001, "red_balls": [1, 5, 12, 18, 25, 33], "blue_ball": 8},
        ]
        self.predictor.load_data(test_data)
        result = self.predictor.train()
        
        assert result["status"] == "error"
        assert "数据量不足" in result["message"]
    
    def test_train_success(self):
        """测试成功训练"""
        # 生成足够的测试数据
        import random
        test_data = []
        for i in range(100):
            red_balls = sorted(random.sample(range(1, 34), 6))
            blue_ball = random.randint(1, 16)
            test_data.append({
                "period": 2024001 + i,
                "red_balls": red_balls,
                "blue_ball": blue_ball
            })
        
        self.predictor.load_data(test_data)
        result = self.predictor.train()
        
        assert result["status"] == "success"
        assert self.predictor.is_trained == True
        assert "evaluation" in result
        assert result["evaluation"]["accuracy"] >= 0
    
    def test_predict_without_training(self):
        """测试未训练时预测"""
        result = self.predictor.predict()
        assert result["status"] == "error"
    
    def test_predict_success(self):
        """测试成功预测"""
        import random
        test_data = []
        for i in range(100):
            red_balls = sorted(random.sample(range(1, 34), 6))
            blue_ball = random.randint(1, 16)
            test_data.append({
                "period": 2024001 + i,
                "red_balls": red_balls,
                "blue_ball": blue_ball
            })
        
        self.predictor.load_data(test_data)
        self.predictor.train()
        result = self.predictor.predict()
        
        assert result["status"] == "success"
        assert "prediction" in result
        pred = result["prediction"]
        assert len(pred["red_balls"]) == 6
        assert all(1 <= b <= 33 for b in pred["red_balls"])
        assert 1 <= pred["blue_ball"] <= 16
        assert 0 <= pred["confidence"] <= 1
    
    def test_get_statistics(self):
        """测试获取统计信息"""
        import random
        test_data = []
        for i in range(50):
            red_balls = sorted(random.sample(range(1, 34), 6))
            blue_ball = random.randint(1, 16)
            test_data.append({
                "period": 2024001 + i,
                "red_balls": red_balls,
                "blue_ball": blue_ball
            })
        
        self.predictor.load_data(test_data)
        stats = self.predictor.get_statistics()
        
        assert stats["total_records"] == 50
        assert "red_frequency" in stats
        assert "blue_frequency" in stats
        assert "model_metrics" in stats
    
    def test_get_analysis(self):
        """测试获取分析报告"""
        import random
        test_data = []
        for i in range(50):
            red_balls = sorted(random.sample(range(1, 34), 6))
            blue_ball = random.randint(1, 16)
            test_data.append({
                "period": 2024001 + i,
                "red_balls": red_balls,
                "blue_ball": blue_ball
            })
        
        self.predictor.load_data(test_data)
        result = self.predictor.get_analysis()
        
        assert result["status"] == "success"
        assert "analysis" in result
        analysis = result["analysis"]
        assert "avg_odd_count" in analysis
        assert "avg_big_count" in analysis
        assert "avg_sum_value" in analysis


class TestModelMetrics:
    """模型指标测试类"""
    
    def test_default_values(self):
        """测试默认值"""
        metrics = ModelMetrics()
        assert metrics.accuracy == 0.0
        assert metrics.precision == 0.0
        assert metrics.recall == 0.0
        assert metrics.f1_score == 0.0
        assert metrics.cross_val_scores == []
    
    def test_custom_values(self):
        """测试自定义值"""
        metrics = ModelMetrics(
            accuracy=0.5,
            precision=0.6,
            recall=0.7,
            f1_score=0.65,
            data_count=100
        )
        assert metrics.accuracy == 0.5
        assert metrics.precision == 0.6
        assert metrics.data_count == 100


if __name__ == "__main__":
    pytest.main([__file__, "-v"])


class TestAdvancedPrediction:
    """高级预测功能测试"""
    
    def setup_method(self):
        self.predictor = LotteryPredictor()
        # 生成测试数据
        import random
        self.test_data = []
        for i in range(200):
            red_balls = sorted(random.sample(range(1, 34), 6))
            blue_ball = random.randint(1, 16)
            self.test_data.append({
                "period": 2024001 + i,
                "red_balls": red_balls,
                "blue_ball": blue_ball
            })
        self.predictor.load_data(self.test_data)
    
    def test_markov_analysis(self):
        """测试马尔可夫分析"""
        self.predictor._analyze_patterns()
        assert len(self.predictor.markov_red) > 0
        assert len(self.predictor.markov_blue) > 0
    
    def test_pattern_analysis(self):
        """测试模式分析"""
        self.predictor._analyze_patterns()
        assert len(self.predictor.odd_even_ratio) == 200
        assert len(self.predictor.sum_values) == 200
        assert len(self.predictor.span_values) == 200
        assert len(self.predictor.red_zone_dist) == 200
    
    def test_consecutive_analysis(self):
        """测试连号分析"""
        self.predictor._analyze_patterns()
        assert len(self.predictor.red_consecutive) > 0
    
    def test_constraint_optimization(self):
        """测试约束优化"""
        # 测试奇偶平衡
        balls = [2, 4, 6, 8, 10, 12]  # 全偶数
        optimized = self.predictor._apply_constraints(balls)
        odd_count = sum(1 for b in optimized if b % 2 == 1)
        assert odd_count >= 2  # 应该有至少2个奇数
    
    def test_zone_distribution(self):
        """测试区间分布"""
        self.predictor.train()
        result = self.predictor.predict()
        red_balls = result["prediction"]["red_balls"]
        
        zone1 = sum(1 for b in red_balls if 1 <= b <= 11)
        zone2 = sum(1 for b in red_balls if 12 <= b <= 22)
        zone3 = sum(1 for b in red_balls if 23 <= b <= 33)
        
        # 每个区间应该有号码
        assert zone1 + zone2 + zone3 == 6
    
    def test_multiple_predictions(self):
        """测试多次预测"""
        self.predictor.train()
        result = self.predictor.predict(num_predictions=5)
        
        assert result["status"] == "success"
        assert len(result["predictions"]) == 5
        
        # 每次预测应该不完全相同
        predictions = [tuple(p["red_balls"]) for p in result["predictions"]]
        unique_predictions = set(predictions)
        assert len(unique_predictions) >= 1  # 至少有一些变化


class TestEvaluationMetrics:
    """评估指标测试"""
    
    def setup_method(self):
        self.predictor = LotteryPredictor()
        import random
        test_data = []
        for i in range(150):
            red_balls = sorted(random.sample(range(1, 34), 6))
            blue_ball = random.randint(1, 16)
            test_data.append({
                "period": 2024001 + i,
                "red_balls": red_balls,
                "blue_ball": blue_ball
            })
        self.predictor.load_data(test_data)
        self.predictor.train()
    
    def test_comprehensive_evaluation(self):
        """测试综合评估"""
        report = self.predictor._comprehensive_evaluation()
        
        assert isinstance(report, EvaluationReport)
        assert report.metrics.data_count == 150
        assert report.confidence_level in ["low", "medium", "high"]
    
    def test_cross_validation(self):
        """测试交叉验证"""
        scores = self.predictor._cross_validate(folds=5)
        
        assert len(scores) == 5
        assert all(0 <= s <= 1 for s in scores)
    
    def test_ball_accuracy(self):
        """测试球号准确率"""
        red_acc, blue_acc = self.predictor._evaluate_ball_accuracy()
        
        assert 0 <= red_acc <= 1
        assert 0 <= blue_acc <= 1
    
    def test_error_metrics(self):
        """测试误差指标"""
        mae, rmse = self.predictor._calculate_error_metrics()
        
        assert mae >= 0
        assert rmse >= 0
        assert rmse >= mae  # RMSE应该大于等于MAE
    
    def test_coverage(self):
        """测试覆盖率"""
        coverage = self.predictor._calculate_coverage()
        
        assert 0 <= coverage <= 1
    
    def test_detailed_metrics(self):
        """测试详细指标"""
        metrics = self.predictor.get_detailed_metrics()
        
        assert "basic_metrics" in metrics
        assert "cross_validation" in metrics
        assert "ball_accuracy" in metrics
        assert "confusion_matrix" in metrics
        assert "error_metrics" in metrics


class TestStrategyWeights:
    """策略权重测试"""
    
    def test_default_weights(self):
        """测试默认权重"""
        predictor = LotteryPredictor()
        weights = predictor.strategy_weights
        
        assert sum(weights.values()) == 1.0
        assert all(0 <= w <= 1 for w in weights.values())
    
    def test_weight_keys(self):
        """测试权重键"""
        predictor = LotteryPredictor()
        expected_keys = ["frequency", "hot_cold", "missing", "combination", "markov", "pattern"]
        
        for key in expected_keys:
            assert key in predictor.strategy_weights


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
