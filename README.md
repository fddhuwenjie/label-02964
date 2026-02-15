# 彩票预测系统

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
```

## Services

| 服务 | 端口 | 说明 |
|------|------|------|
| frontend-admin | 8081 | 管理后台 - 数据管理、模型训练、统计分析 |
| frontend-user | 8082 | 用户端 - 查看预测结果、历史开奖 |
| backend | 8000 (内部) | API服务 - 数据爬取、模型训练、预测 |

## 测试账号

本系统无需登录，直接访问即可使用：
- 管理后台: http://localhost:8081
- 用户端: http://localhost:8082

## 题目内容

从数字1-33中选出6个数字作为第一部分，从1-16中选出一个数字做为第二部分，已有700组随机选出的组合，每个组合以第n期作为标签，使用python语言，设计一个系统，从网页页面中爬取指定第n至n+730期组合数据，使用已有数据进行训练，推导出下一个日期标签出现几率最大的组合打包docker规范1. 命名规范后端项目文件名叫backend 管理后台 frontend-admin 小程序 frontend-mp 用户端 frontend-user（以此类推）2. 每个子项目中编写一个Dodckerfile （需要包含编译过程、基础镜像要选用跨平台版本 同时支持 ARM 和 X86， 可以使用 ` docker pull --platform linux/arm64 镜像名:tag` 命令验证镜像是否可以在 arm 环境下使用，因为验收人员使用苹果电脑3. 根目录增加 docker-compose.yml 和 .gitignore 和 README.md4. 确保 docker-compose up --build -d 可以正确运行项目。5. 前端项目的对外映射端口为 8081 ，如有两个就是 8081、8082。6. .gitignore 中需要包含所有子项目需要忽略的文件。7. README.md 中除了要包含你的项目介绍，需要在最前面增加三个二级标题 1 How to Run 2 Services 3 测试账号 4 题目内容(填写原始prompt内容)

---

## 项目介绍

基于Python的双色球彩票数据分析与预测系统，包含数据爬取、统计分析、机器学习预测等功能。

### 技术栈

- 后端: FastAPI + SQLAlchemy + scikit-learn
- 前端: Vue 3 + Vite + Element Plus
- 部署: Docker + Nginx

### 功能特性

1. **数据爬取**: 从彩票网站自动爬取历史开奖数据
2. **统计分析**: 号码频率、冷热号、遗漏值等多维度分析
3. **智能预测**: 基于统计模型的号码推荐
4. **可视化**: 直观展示数据和预测结果

### API接口

| 接口 | 方法 | 说明 |
|------|------|------|
| /api/scrape | POST | 爬取指定期号范围数据 |
| /api/train | POST | 训练预测模型 |
| /api/predict | GET | 获取预测结果 |
| /api/history | GET | 获取历史开奖数据 |
| /api/statistics | GET | 获取统计信息 |

### 使用流程

1. 访问管理后台 (8081端口)
2. 输入期号范围，点击"爬取数据"
3. 数据加载完成后，点击"训练模型"
4. 前往"预测中心"获取推荐号码
5. 用户可通过用户端 (8082端口) 查看预测结果

### 注意事项

⚠️ 本系统仅供学习研究使用，彩票开奖为随机事件，任何预测都不能保证准确性，请理性对待，切勿沉迷。
