"""API集成测试"""
import pytest
from fastapi.testclient import TestClient
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.main import app


@pytest.fixture
def client():
    """创建测试客户端"""
    return TestClient(app)


class TestHealthEndpoint:
    """健康检查端点测试"""
    
    def test_health_check(self, client):
        """测试健康检查"""
        response = client.get("/api/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "timestamp" in data


class TestRootEndpoint:
    """根端点测试"""
    
    def test_root(self, client):
        """测试根端点"""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "version" in data


class TestStatisticsEndpoint:
    """统计端点测试"""
    
    def test_get_statistics(self, client):
        """测试获取统计信息"""
        response = client.get("/api/statistics")
        assert response.status_code == 200
        data = response.json()
        assert "total_records" in data
        assert "is_trained" in data


class TestHistoryEndpoint:
    """历史数据端点测试"""
    
    def test_get_history(self, client):
        """测试获取历史数据"""
        response = client.get("/api/history?limit=10")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    def test_get_history_default_limit(self, client):
        """测试默认限制"""
        response = client.get("/api/history")
        assert response.status_code == 200


class TestPredictionsEndpoint:
    """预测历史端点测试"""
    
    def test_get_predictions(self, client):
        """测试获取预测历史"""
        response = client.get("/api/predictions?limit=10")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)


class TestGenerateSampleEndpoint:
    """生成示例数据端点测试"""
    
    def test_generate_sample_valid(self, client):
        """测试生成有效示例数据"""
        response = client.post("/api/generate-sample?start_period=2024001&count=50")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert data["generated"] == 50
    
    def test_generate_sample_invalid_count(self, client):
        """测试无效数量"""
        response = client.post("/api/generate-sample?count=0")
        assert response.status_code == 400
        
        response = client.post("/api/generate-sample?count=2000")
        assert response.status_code == 400


class TestInit700Endpoint:
    """初始化700组数据端点测试"""
    
    def test_init_700(self, client):
        """测试初始化700组数据"""
        response = client.post("/api/init-700")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert data["saved"] == 700
        assert data["model_trained"] == True


class TestTrainEndpoint:
    """训练端点测试"""
    
    def test_train_with_data(self, client):
        """测试有数据时训练"""
        # 先初始化数据
        client.post("/api/generate-sample?count=100")
        
        response = client.post("/api/train")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"


class TestPredictEndpoint:
    """预测端点测试"""
    
    def test_predict_after_training(self, client):
        """测试训练后预测"""
        # 初始化并训练
        client.post("/api/init-700")
        
        response = client.get("/api/predict")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert "prediction" in data
        
        pred = data["prediction"]
        assert len(pred["red_balls"]) == 6
        assert 1 <= pred["blue_ball"] <= 16


class TestAnalysisEndpoint:
    """分析端点测试"""
    
    def test_get_analysis_with_data(self, client):
        """测试有数据时获取分析"""
        # 先初始化数据
        client.post("/api/generate-sample?count=100")
        
        response = client.get("/api/analysis")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert "analysis" in data


class TestScrapeEndpoint:
    """爬取端点测试"""
    
    def test_scrape_invalid_params(self, client):
        """测试无效参数"""
        # 结束期号小于起始期号
        response = client.post("/api/scrape?start_period=2024100&end_period=2024001")
        assert response.status_code == 400
    
    def test_scrape_too_many(self, client):
        """测试爬取过多"""
        response = client.post("/api/scrape?start_period=2024001&end_period=2026000")
        assert response.status_code == 400


class TestImportEndpoint:
    """导入端点测试"""
    
    def test_import_valid_data(self, client):
        """测试导入有效数据"""
        records = [
            {"period": 2024001, "red_balls": [1, 5, 12, 18, 25, 33], "blue_ball": 8},
            {"period": 2024002, "red_balls": [3, 7, 14, 21, 28, 31], "blue_ball": 12},
        ]
        response = client.post("/api/import", json=records)
        assert response.status_code == 200
        data = response.json()
        assert data["imported"] >= 0


class TestBackupRestoreEndpoint:
    """备份恢复端点测试"""
    
    def test_backup(self, client):
        """测试备份"""
        # 先生成数据
        client.post("/api/generate-sample?count=10")
        
        response = client.get("/api/backup")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert "data" in data
    
    def test_restore_invalid(self, client):
        """测试无效恢复"""
        response = client.post("/api/restore", json={"invalid": "data"})
        assert response.status_code == 400


class TestClearDataEndpoint:
    """清空数据端点测试"""
    
    def test_clear_data(self, client):
        """测试清空数据"""
        response = client.delete("/api/data")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
