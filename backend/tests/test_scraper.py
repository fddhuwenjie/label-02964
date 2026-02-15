"""爬虫模块单元测试"""
import pytest
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.scraper import (
    LotteryScraper,
    ScrapeResult,
    ScrapeStats,
    generate_sample_data,
    get_default_700_data
)


class TestScrapeResult:
    """爬取结果测试类"""
    
    def test_success_result(self):
        """测试成功结果"""
        result = ScrapeResult(
            success=True,
            data=[{"period": 2024001}],
            source="test"
        )
        assert result.success == True
        assert len(result.data) == 1
        assert result.error_message == ""
    
    def test_failure_result(self):
        """测试失败结果"""
        result = ScrapeResult(
            success=False,
            data=[],
            error_message="Connection failed",
            source="test"
        )
        assert result.success == False
        assert result.data == []
        assert "Connection" in result.error_message


class TestScrapeStats:
    """爬取统计测试类"""
    
    def test_default_stats(self):
        """测试默认统计"""
        stats = ScrapeStats()
        assert stats.total_attempts == 0
        assert stats.successful_attempts == 0
        assert stats.failed_attempts == 0
        assert stats.sources_tried == []


class TestGenerateSampleData:
    """生成示例数据测试类"""
    
    def test_generate_sample_data_count(self):
        """测试生成数据数量"""
        data = generate_sample_data(2024001, 100)
        assert len(data) == 100
    
    def test_generate_sample_data_period(self):
        """测试期号连续性"""
        data = generate_sample_data(2024001, 10)
        periods = [d["period"] for d in data]
        assert periods == list(range(2024001, 2024011))
    
    def test_generate_sample_data_red_balls(self):
        """测试红球有效性"""
        data = generate_sample_data(2024001, 50)
        for record in data:
            red_balls = record["red_balls"]
            assert len(red_balls) == 6
            assert len(set(red_balls)) == 6  # 无重复
            assert all(1 <= b <= 33 for b in red_balls)
            assert red_balls == sorted(red_balls)  # 已排序
    
    def test_generate_sample_data_blue_ball(self):
        """测试蓝球有效性"""
        data = generate_sample_data(2024001, 50)
        for record in data:
            blue_ball = record["blue_ball"]
            assert 1 <= blue_ball <= 16
    
    def test_generate_sample_data_draw_date(self):
        """测试开奖日期"""
        data = generate_sample_data(2024001, 10)
        for record in data:
            assert "draw_date" in record
            assert record["draw_date"]  # 非空


class TestGetDefault700Data:
    """获取默认700组数据测试类"""
    
    def test_get_default_700_data_count(self):
        """测试数据数量"""
        data = get_default_700_data()
        assert len(data) == 700
    
    def test_get_default_700_data_validity(self):
        """测试数据有效性"""
        data = get_default_700_data()
        for record in data:
            assert "period" in record
            assert "red_balls" in record
            assert "blue_ball" in record
            assert len(record["red_balls"]) == 6


class TestLotteryScraper:
    """爬虫类测试"""
    
    def setup_method(self):
        """每个测试方法前初始化"""
        self.scraper = LotteryScraper()
    
    def test_init(self):
        """测试初始化"""
        assert self.scraper._cache == {}
        assert self.scraper._last_error == ""
        assert isinstance(self.scraper._stats, ScrapeStats)
    
    def test_last_error_property(self):
        """测试last_error属性"""
        self.scraper._last_error = "test error"
        assert self.scraper.last_error == "test error"
    
    def test_stats_property(self):
        """测试stats属性"""
        stats = self.scraper.stats
        assert isinstance(stats, ScrapeStats)
    
    def test_get_headers(self):
        """测试获取请求头"""
        headers = self.scraper._get_headers()
        assert "User-Agent" in headers
        assert "Accept" in headers
    
    def test_clear_cache(self):
        """测试清空缓存"""
        self.scraper._cache["test"] = ("time", [])
        self.scraper.clear_cache()
        assert self.scraper._cache == {}


class TestParseFunctions:
    """解析函数测试类"""
    
    def setup_method(self):
        self.scraper = LotteryScraper()
    
    def test_parse_cwl_response_valid(self):
        """测试解析福彩官网响应"""
        items = [
            {
                "code": "2024001",
                "red": "01,05,12,18,25,33",
                "blue": "08",
                "date": "2024-01-02"
            }
        ]
        result = self.scraper._parse_cwl_response(items)
        assert len(result) == 1
        assert result[0]["period"] == 2024001
        assert result[0]["red_balls"] == [1, 5, 12, 18, 25, 33]
        assert result[0]["blue_ball"] == 8
    
    def test_parse_cwl_response_invalid(self):
        """测试解析无效响应"""
        items = [
            {"code": "invalid", "red": "", "blue": ""},
            {"code": "2024001", "red": "1,2,3", "blue": "8"},  # 红球不足
        ]
        result = self.scraper._parse_cwl_response(items)
        assert len(result) == 0
    
    def test_parse_generic_response_list(self):
        """测试解析通用列表响应"""
        data = [
            {"code": 2024001, "red": "01,05,12,18,25,33", "blue": 8}
        ]
        result = self.scraper._parse_generic_response(data)
        assert len(result) == 1
    
    def test_parse_generic_response_dict(self):
        """测试解析通用字典响应"""
        data = {
            "result": [
                {"code": 2024001, "red": "01,05,12,18,25,33", "blue": 8}
            ]
        }
        result = self.scraper._parse_generic_response(data)
        assert len(result) == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
