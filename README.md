# 彩票预测系统

基于统计分析与机器学习的双色球智能预测系统

## How to Run

```bash
# 构建并启动所有服务
docker-compose up --build -d

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down

# 运行单元测试
docker-compose exec backend pytest tests/ -v
```

## Services

| 服务 | 端口 | 说明 |
|------|------|------|
| frontend-admin | 8081 | 管理后台 - 数据管理、模型训练、统计分析 |
| frontend-user | 8082 | 用户端 - 预测查询、历史数据、统计分析、趋势报告 |
| backend | 8000 (内部) | API服务 - 数据爬取、模型训练、预测 |

## 测试账号

本系统无需登录，直接访问即可使用：
- 管理后台: http://localhost:8081
- 用户端: http://localhost:8082

API认证（可选）：
- 设置环境变量 `API_KEY` 启用API密钥验证
- 设置环境变量 `ADMIN_KEY` 配置管理员密钥（默认: lottery-admin-2024）

## 题目内容

### 功能需求

从数字1-33中选出6个数字作为第一部分，从1-16中选出一个数字做为第二部分，已有700组随机选出的组合，每个组合以第n期作为标签，使用python语言，设计一个系统，从网页页面中爬取指定第n至n+730期组合数据，使用已有数据进行训练，推导出下一个日期标签出现几率最大的组合。

### Docker规范要求

1. **命名规范**
   - 后端项目：`backend`
   - 管理后台：`frontend-admin`
   - 用户端：`frontend-user`

2. **Dockerfile要求**
   - 每个子项目中编写一个Dockerfile
   - 需要包含编译过程
   - 基础镜像要选用跨平台版本，同时支持ARM和X86
   - 可使用 `docker pull --platform linux/arm64 镜像名:tag` 命令验证镜像是否可以在ARM环境下使用（验收人员使用苹果电脑）

3. **项目结构**
   - 根目录增加 `docker-compose.yml`
   - 根目录增加 `.gitignore`
   - 根目录增加 `README.md`

4. **运行要求**
   - 确保 `docker-compose up --build -d` 可以正确运行项目

5. **端口映射**
   - 前端项目的对外映射端口为8081
   - 如有两个前端则为8081、8082

6. **忽略文件**
   - `.gitignore` 中需要包含所有子项目需要忽略的文件

7. **文档要求**
   - `README.md` 中除了项目介绍，需要包含以下二级标题：
     - How to Run
     - Services
     - 测试账号
     - 题目内容

---

## 项目介绍

基于Python的双色球彩票数据分析与预测系统，采用多策略融合的统计模型进行智能预测。

### 主要功能

- 🎯 智能预测：多策略融合算法，综合频率、冷热、遗漏、组合分析
- � 数据可视化：热门号码图表、遗漏值分析、趋势展示
- 🌐 多源爬取：支持福彩官网、500彩票网、彩票2元网等多个数据源
- 📈 完整评估：准确率、精确率、召回率、F1分数、交叉验证等指标
- 🔒 安全防护：速率限制、IP封禁、输入验证、API认证

## 快速开始

### 1. 启动服务

```bash
docker-compose up --build -d
```

### 2. 初始化700组数据

访问管理后台 http://localhost:8081，点击「📦 初始化700组数据」按钮，系统将自动：
- 生成700组符合规则的示例数据
- 自动训练预测模型
- 完成后即可使用预测功能

### 3. 获取预测

- 管理后台：进入「预测中心」页面
- 用户端：访问 http://localhost:8082

## API文档

### 核心接口

#### 健康检查
```http
GET /api/health

响应:
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00",
  "database": "connected",
  "data_count": 700,
  "model_trained": true
}
```

#### 初始化700组数据
```http
POST /api/init-700

响应:
{
  "status": "success",
  "saved": 700,
  "model_trained": true,
  "message": "成功初始化700期数据并完成模型训练"
}
```

#### 爬取730期数据
```http
POST /api/scrape-730?start_period=2024001

参数:
- start_period: 起始期号（默认2024001）

响应:
{
  "status": "success",
  "fetched": 730,
  "saved": 730,
  "model_trained": true,
  "message": "成功获取730期数据并完成模型训练"
}
```

#### 训练模型
```http
POST /api/train

响应:
{
  "status": "success",
  "message": "模型训练完成，使用700期数据",
  "data_count": 700,
  "train_duration": 1.25,
  "model_version": "2.2",
  "evaluation": {
    "accuracy": 0.3521,
    "precision": 0.2845,
    "recall": 0.3156,
    "f1_score": 0.2992,
    "cross_val_mean": 0.3245,
    "cross_val_std": 0.0523,
    "red_ball_accuracy": 0.4125,
    "blue_ball_accuracy": 0.1850,
    "top3_hit_rate": 0.5234,
    "top5_hit_rate": 0.6521,
    "mae": 8.234,
    "rmse": 10.521,
    "coverage": 0.9545,
    "confidence_level": "medium"
  },
  "recommendations": []
}
```

#### 获取预测
```http
GET /api/predict

响应:
{
  "status": "success",
  "prediction": {
    "red_balls": [3, 8, 15, 22, 27, 31],
    "blue_ball": 9,
    "confidence": 0.4523,
    "next_period": 2024101,
    "predict_date": "2024-05-21",
    "predict_time": "2024-01-15T10:30:00"
  }
}
```

#### 获取统计信息
```http
GET /api/statistics

响应:
{
  "total_records": 700,
  "red_frequency": {"5": 45, "12": 42, ...},
  "blue_frequency": {"8": 52, "3": 48, ...},
  "is_trained": true,
  "latest_period": 2022700,
  "model_metrics": {
    "accuracy": 0.3521,
    "precision": 0.2845,
    "recall": 0.3156,
    "f1_score": 0.2992,
    "cross_val_mean": 0.3245,
    "cross_val_std": 0.0523,
    "red_ball_accuracy": 0.4125,
    "blue_ball_accuracy": 0.1850,
    "top3_hit_rate": 0.5234,
    "top5_hit_rate": 0.6521,
    "mae": 8.234,
    "rmse": 10.521,
    "coverage": 0.9545,
    "train_time": "2024-01-15T10:30:00",
    "version": "2.2"
  },
  "red_missing_top5": {"28": 15, "33": 12, ...},
  "blue_missing_top3": {"16": 8, "1": 7, ...},
  "strategy_weights": {
    "frequency": 0.4,
    "hot_cold": 0.25,
    "missing": 0.2,
    "combination": 0.15
  }
}
```

#### 获取详细模型指标
```http
GET /api/metrics

响应:
{
  "basic_metrics": {
    "accuracy": 0.3521,
    "precision": 0.2845,
    "recall": 0.3156,
    "f1_score": 0.2992
  },
  "cross_validation": {
    "scores": [0.32, 0.35, 0.31, 0.34, 0.30],
    "mean": 0.3245,
    "std": 0.0523,
    "method": "5-fold cross-validation"
  },
  "ball_accuracy": {
    "red_ball": 0.4125,
    "blue_ball": 0.1850,
    "top3_hit_rate": 0.5234,
    "top5_hit_rate": 0.6521
  },
  "confusion_matrix": {
    "true_positives": 245,
    "false_positives": 615,
    "true_negatives": 1890,
    "false_negatives": 115
  },
  "error_metrics": {
    "mae": 8.234,
    "rmse": 10.521
  },
  "coverage": 0.9545,
  "metadata": {
    "data_count": 700,
    "train_time": "2024-01-15T10:30:00",
    "version": "2.2"
  }
}
```

#### 获取分析报告
```http
GET /api/analysis

响应:
{
  "status": "success",
  "analysis": {
    "avg_odd_count": 3.12,
    "avg_big_count": 2.85,
    "avg_sum_value": 98.5,
    "sum_range": [45, 156],
    "top_pairs": [
      {"pair": [5, 12], "count": 15},
      {"pair": [8, 25], "count": 12}
    ],
    "recent_trend": {
      "hot_reds": [5, 12, 18, 25, 31],
      "hot_blues": [8, 3, 12]
    },
    "strategy_weights": {
      "frequency": 0.4,
      "hot_cold": 0.25,
      "missing": 0.2,
      "combination": 0.15
    }
  }
}
```

### 数据管理接口

#### 获取历史数据
```http
GET /api/history?limit=50

响应: [
  {
    "period": 2022700,
    "red_balls": [1, 5, 12, 18, 25, 33],
    "blue_ball": 8,
    "draw_date": "2024-05-19"
  },
  ...
]
```

#### 获取预测历史
```http
GET /api/predictions?limit=20

响应: [
  {
    "period": 2022701,
    "red_balls": [3, 8, 15, 22, 27, 31],
    "blue_ball": 9,
    "confidence": 0.4523,
    "predict_date": "2024-05-21",
    "created_at": "2024-01-15T10:30:00"
  },
  ...
]
```

#### 导入数据
```http
POST /api/import
Content-Type: application/json

请求体: [
  {"period": 2022001, "red_balls": [1,5,12,18,25,33], "blue_ball": 8},
  ...
]

响应:
{
  "status": "success",
  "imported": 100,
  "errors": []
}
```

#### 导入700组数据
```http
POST /api/import-700
Content-Type: application/json

请求体: [
  {"period": 2022001, "red_balls": [1,5,12,18,25,33], "blue_ball": 8},
  ...
]

响应:
{
  "status": "success",
  "imported": 700,
  "model_trained": true,
  "message": "成功导入700条数据并完成模型训练"
}
```

#### 数据备份
```http
GET /api/backup

响应:
{
  "status": "success",
  "backup_time": "2024-01-15T10:30:00",
  "total_records": 700,
  "data": [...]
}
```

#### 数据恢复
```http
POST /api/restore
Content-Type: application/json

请求体: {上述备份接口返回的完整JSON}

响应:
{
  "status": "success",
  "restored": 700
}
```

#### 生成示例数据
```http
POST /api/generate-sample?start_period=2024001&count=100

参数:
- start_period: 起始期号
- count: 生成数量（1-1000）

响应:
{
  "status": "success",
  "generated": 100,
  "saved": 100,
  "message": "成功生成100期示例数据"
}
```

#### 清空数据
```http
DELETE /api/data

响应:
{
  "status": "success",
  "message": "数据已清空"
}
```

#### 爬取指定范围数据
```http
POST /api/scrape?start_period=2024001&end_period=2024100

参数:
- start_period: 起始期号
- end_period: 结束期号（单次最多1000期）

响应:
{
  "status": "success",
  "fetched": 100,
  "saved": 95,
  "skipped": 5,
  "message": "成功爬取100期数据，新增95期"
}
```

## 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                        用户层                                │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────────┐              ┌─────────────────┐       │
│  │  管理后台 (8081) │              │  用户端 (8082)   │       │
│  │  Vue3 + Vite    │              │  Vue3 + Vite    │       │
│  └────────┬────────┘              └────────┬────────┘       │
│           └────────────┬───────────────────┘                │
│                        ▼                                    │
│  ┌─────────────────────────────────────────────────────┐   │
│  │                   Nginx 反向代理                      │   │
│  └─────────────────────────────────────────────────────┘   │
├────────────────────────┼────────────────────────────────────┤
│                        ▼                                    │
│  ┌─────────────────────────────────────────────────────┐   │
│  │              Backend API (FastAPI)                   │   │
│  │  ┌───────────┐ ┌───────────┐ ┌───────────────────┐  │   │
│  │  │  Scraper  │ │ Predictor │ │    Security       │  │   │
│  │  │  多源爬虫  │ │  预测模型  │ │  安全/认证/限流   │  │   │
│  │  └───────────┘ └───────────┘ └───────────────────┘  │   │
│  └─────────────────────────────────────────────────────┘   │
│                        │                                    │
│                        ▼                                    │
│  ┌─────────────────────────────────────────────────────┐   │
│  │              SQLite Database                         │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

## 预测模型说明

### 多策略融合算法

| 策略 | 权重 | 说明 |
|------|------|------|
| 加权频率分析 | 40% | 指数衰减权重，近期数据权重更高 |
| 冷热号分析 | 25% | 3热号 + 3冷号组合 |
| 遗漏值分析 | 20% | 选择遗漏值适中的号码 |
| 组合分析 | 15% | 基于历史高频配对 |

### 模型评估指标

| 指标 | 说明 |
|------|------|
| accuracy | 综合准确率 |
| precision | 精确率（预测正确/预测总数） |
| recall | 召回率（预测正确/实际总数） |
| f1_score | F1分数（精确率和召回率的调和平均） |
| cross_val_mean | 5折交叉验证平均分 |
| cross_val_std | 交叉验证标准差 |
| red_ball_accuracy | 红球命中率 |
| blue_ball_accuracy | 蓝球命中率 |
| top3_hit_rate | 前3热门号命中率 |
| top5_hit_rate | 前5热门号命中率 |
| mae | 平均绝对误差 |
| rmse | 均方根误差 |
| coverage | 号码覆盖率 |

### 日期标签说明

系统根据期号自动计算开奖日期（双色球每周二、四、日开奖）：
- 预测结果包含 `predict_date` 字段
- 历史数据包含 `draw_date` 字段

## 数据源说明

系统支持多个数据源，按优先级依次尝试：

1. **福彩官网** - 官方数据源，最准确
2. **500彩票网** - 备用数据源
3. **彩票2元网** - 备用数据源
4. **开奖啦** - 备用数据源
5. **本地生成** - 所有网络源失败时的最后备选

每个数据源支持3次重试，采用指数退避策略。

### Fallback 机制详解

当爬取数据失败时，系统会按以下流程自动处理：

```
┌─────────────────┐
│   开始爬取       │
└────────┬────────┘
         ▼
┌─────────────────┐     失败      ┌─────────────────┐
│   福彩官网       │─────────────▶│   500彩票网      │
│   (3次重试)      │              │   (3次重试)      │
└────────┬────────┘              └────────┬────────┘
         │成功                            │失败
         ▼                               ▼
┌─────────────────┐              ┌─────────────────┐
│   返回数据       │              │   彩票2元网      │
└─────────────────┘              │   (3次重试)      │
                                 └────────┬────────┘
                                          │失败
                                          ▼
                                 ┌─────────────────┐
                                 │   开奖啦         │
                                 │   (3次重试)      │
                                 └────────┬────────┘
                                          │失败
                                          ▼
                                 ┌─────────────────┐
                                 │   本地生成数据    │
                                 │   (始终成功)     │
                                 └─────────────────┘
```

#### 重试策略

- 每个数据源最多重试3次
- 采用指数退避：第1次失败等待2秒，第2次等待4秒，第3次等待8秒
- 多User-Agent轮换，降低被封禁风险
- 请求超时设置为30秒

#### 本地生成数据说明

当所有网络数据源都失败时，系统会自动生成符合规则的随机数据：
- 红球：从1-33中随机选6个不重复的数字
- 蓝球：从1-16中随机选1个数字
- 数据分布模拟真实开奖的统计特征

#### 手动处理

如果需要手动处理爬取失败的情况：

```bash
# 方式1：使用初始化700组数据（推荐）
curl -X POST http://localhost:8081/api/init-700

# 方式2：生成指定数量的示例数据
curl -X POST "http://localhost:8081/api/generate-sample?count=500"

# 方式3：导入自己的数据
curl -X POST http://localhost:8081/api/import \
  -H "Content-Type: application/json" \
  -d '[{"period": 2024001, "red_balls": [1,5,12,18,25,33], "blue_ball": 8}, ...]'
```

## 数据备份与恢复

### 备份数据

```bash
# 通过API备份
curl http://localhost:8081/api/backup > backup_$(date +%Y%m%d).json

# 或在管理后台操作
# 访问 http://localhost:8081 -> 数据概览 -> 数据备份
```

备份文件格式：
```json
{
  "status": "success",
  "backup_time": "2024-01-15T10:30:00",
  "total_records": 700,
  "data": [
    {
      "period": 2022001,
      "red_balls": [1, 5, 12, 18, 25, 33],
      "blue_ball": 8,
      "draw_date": "2022-01-02"
    },
    ...
  ]
}
```

### 恢复数据

```bash
# 通过API恢复
curl -X POST http://localhost:8081/api/restore \
  -H "Content-Type: application/json" \
  -d @backup_20240115.json
```

### 定期备份建议

建议设置定时任务进行自动备份：

```bash
# Linux/Mac crontab
0 2 * * * curl http://localhost:8081/api/backup > /backup/lottery_$(date +\%Y\%m\%d).json

# Windows 任务计划程序
# 创建批处理文件 backup.bat:
# curl http://localhost:8081/api/backup > C:\backup\lottery_%date:~0,4%%date:~5,2%%date:~8,2%.json
```

### 数据迁移

从旧系统迁移数据：

```bash
# 1. 从旧系统导出数据
curl http://old-server:8081/api/backup > migration_data.json

# 2. 在新系统恢复
curl -X POST http://new-server:8081/api/restore \
  -H "Content-Type: application/json" \
  -d @migration_data.json

# 3. 重新训练模型
curl -X POST http://new-server:8081/api/train
```

## 安全特性

### 速率限制
- 每分钟最多100次请求（可配置）
- 突发请求限制：5秒内最多20次
- 超限IP临时封禁5分钟

### API认证（可选）
```bash
# 启用API密钥验证
export API_KEY=your-secret-key

# 配置管理员密钥
export ADMIN_KEY=your-admin-key
```

### 安全响应头
- X-Content-Type-Options: nosniff
- X-Frame-Options: DENY
- X-XSS-Protection: 1; mode=block
- Referrer-Policy: strict-origin-when-cross-origin

## 单元测试

```bash
# 进入后端容器运行测试
docker-compose exec backend pytest tests/ -v

# 运行特定测试文件
docker-compose exec backend pytest tests/test_predictor.py -v

# 运行带覆盖率的测试
docker-compose exec backend pytest tests/ -v --cov=app
```

### 测试覆盖

- `test_predictor.py` - 预测模型测试
- `test_security.py` - 安全模块测试
- `test_scraper.py` - 爬虫模块测试
- `test_api.py` - API集成测试

## 项目结构

```
├── backend/                    # 后端服务
│   ├── app/
│   │   ├── main.py            # FastAPI 主程序
│   │   ├── scraper.py         # 多源数据爬虫
│   │   ├── predictor.py       # 预测模型（完整评估）
│   │   ├── database.py        # 数据库配置
│   │   ├── models.py          # 数据模型
│   │   ├── security.py        # 安全模块（认证/限流）
│   │   └── logger.py          # 日志系统
│   ├── tests/                 # 单元测试
│   │   ├── test_predictor.py
│   │   ├── test_security.py
│   │   ├── test_scraper.py
│   │   └── test_api.py
│   ├── Dockerfile
│   └── requirements.txt
├── frontend-admin/             # 管理后台
├── frontend-user/              # 用户端（增强版）
├── docker-compose.yml
├── .gitignore
└── README.md
```

## 日志说明

系统使用Python logging模块记录日志，日志文件位于 `/app/data/lottery.log`。

查看日志：
```bash
docker-compose logs -f backend
```

## 环境变量

| 变量 | 默认值 | 说明 |
|------|--------|------|
| DATABASE_URL | sqlite+aiosqlite:///./data/lottery.db | 数据库连接 |
| API_KEY | (空) | API密钥，空则不启用 |
| ADMIN_KEY | lottery-admin-2024 | 管理员密钥 |
| RATE_LIMIT_REQUESTS | 100 | 每分钟最大请求数 |
| RATE_LIMIT_BURST | 20 | 突发请求限制 |

## 注意事项

⚠️ **免责声明**：本系统仅供学习研究使用，彩票开奖为随机事件，任何预测都不能保证准确性，请理性对待，切勿沉迷。

## 版本历史

- v2.2.0 - 增强安全模块、完整模型评估、多数据源爬取、单元测试、用户端功能增强
- v2.1.0 - 增加700组数据初始化、730期爬取、日志系统
- v2.0.0 - 增强预测模型，添加数据验证和备份功能
- v1.0.0 - 初始版本
