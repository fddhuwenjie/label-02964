"""安全模块单元测试"""
import pytest
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.security import (
    validate_period,
    validate_ball_numbers,
    sanitize_input,
    hash_password,
    verify_password,
    generate_session_token
)


class TestValidation:
    """验证函数测试类"""
    
    def test_validate_period_valid(self):
        """测试有效期号"""
        assert validate_period(2024001) == True
        assert validate_period(1) == True
        assert validate_period(9999999) == True
    
    def test_validate_period_invalid(self):
        """测试无效期号"""
        assert validate_period(0) == False
        assert validate_period(-1) == False
        assert validate_period(10000000) == False
        assert validate_period("2024001") == False
        assert validate_period(None) == False
    
    def test_validate_ball_numbers_valid(self):
        """测试有效号码"""
        is_valid, errors = validate_ball_numbers([1, 5, 12, 18, 25, 33], 8)
        assert is_valid == True
        assert errors == []
    
    def test_validate_ball_numbers_invalid_red_count(self):
        """测试红球数量错误"""
        is_valid, errors = validate_ball_numbers([1, 5, 12, 18, 25], 8)
        assert is_valid == False
        assert any("6个" in e for e in errors)
    
    def test_validate_ball_numbers_duplicate_red(self):
        """测试红球重复"""
        is_valid, errors = validate_ball_numbers([1, 1, 12, 18, 25, 33], 8)
        assert is_valid == False
        assert any("重复" in e for e in errors)
    
    def test_validate_ball_numbers_red_out_of_range(self):
        """测试红球超出范围"""
        is_valid, errors = validate_ball_numbers([0, 5, 12, 18, 25, 34], 8)
        assert is_valid == False
        assert any("1-33" in e for e in errors)
    
    def test_validate_ball_numbers_blue_out_of_range(self):
        """测试蓝球超出范围"""
        is_valid, errors = validate_ball_numbers([1, 5, 12, 18, 25, 33], 17)
        assert is_valid == False
        assert any("1-16" in e for e in errors)
    
    def test_validate_ball_numbers_invalid_types(self):
        """测试无效类型"""
        is_valid, errors = validate_ball_numbers("not a list", 8)
        assert is_valid == False
        
        is_valid, errors = validate_ball_numbers([1, 5, 12, 18, 25, 33], "8")
        assert is_valid == False


class TestSanitization:
    """输入清理测试类"""
    
    def test_sanitize_normal_input(self):
        """测试正常输入"""
        result = sanitize_input("hello world")
        assert result == "hello world"
    
    def test_sanitize_dangerous_chars(self):
        """测试危险字符"""
        result = sanitize_input("<script>alert('xss')</script>")
        assert "<" not in result
        assert ">" not in result
    
    def test_sanitize_max_length(self):
        """测试最大长度"""
        long_input = "a" * 2000
        result = sanitize_input(long_input, max_length=100)
        assert len(result) == 100
    
    def test_sanitize_empty_input(self):
        """测试空输入"""
        assert sanitize_input("") == ""
        assert sanitize_input(None) == ""
    
    def test_sanitize_whitespace(self):
        """测试空白字符"""
        result = sanitize_input("  hello  ")
        assert result == "hello"


class TestPassword:
    """密码处理测试类"""
    
    def test_hash_password(self):
        """测试密码哈希"""
        hashed = hash_password("test123")
        assert ":" in hashed
        assert len(hashed) > 50
    
    def test_verify_password_correct(self):
        """测试正确密码验证"""
        password = "test123"
        hashed = hash_password(password)
        assert verify_password(password, hashed) == True
    
    def test_verify_password_incorrect(self):
        """测试错误密码验证"""
        hashed = hash_password("test123")
        assert verify_password("wrong", hashed) == False
    
    def test_verify_password_invalid_hash(self):
        """测试无效哈希"""
        assert verify_password("test", "invalid_hash") == False


class TestSessionToken:
    """会话令牌测试类"""
    
    def test_generate_session_token(self):
        """测试生成会话令牌"""
        token = generate_session_token()
        assert len(token) > 20
        assert isinstance(token, str)
    
    def test_generate_unique_tokens(self):
        """测试令牌唯一性"""
        tokens = [generate_session_token() for _ in range(100)]
        assert len(set(tokens)) == 100


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
