# 监测系统自动化说明

## 目录位置

项目目录：

`/Users/zyn/Projects/监测系统自动化`

## 主要文件

- `scripts/run_and_open_reports.sh`
- `tests/selenium/test_new_feature_suite.py`
- `tests/selenium/conftest.py`
- `tests/conftest.py`
- `pytest.ini`
- `SKILL.md`

## 一键运行

进入目录后执行：

```bash
cd /Users/zyn/Projects/监测系统自动化
./scripts/run_and_open_reports.sh
```

执行后会自动：

- 运行 Selenium + pytest 主套件
- 生成 Pytest HTML 报告
- 生成 Allure 静态报告
- 启动 Allure 本地服务
- 自动打开进度页、Pytest HTML 和 Allure 页面

## 可选参数

指定 Allure 端口：

```bash
./scripts/run_and_open_reports.sh --port 8770
```

只执行，不自动打开浏览器：

```bash
./scripts/run_and_open_reports.sh --no-open
```

## 报告位置

- 进度页：`reports/progress.html`
- Pytest HTML：`reports/selenium_new_feature_final.html`
- Allure 结果目录：`reports/allure-results-selenium-final`
- Allure 静态报告目录：`reports/allure-report-selenium-final`

## Allure 打不开的原因

不要直接双击：

`reports/allure-report-selenium-final/index.html`

原因是 Allure 页面会继续读取 `data/`、`widgets/` 里的 JSON 文件，浏览器在 `file://` 模式下经常会拦截这些资源，所以页面会空白或者加载失败。

## 正确打开 Allure

方法 1：直接用一键脚本，它会自动起服务并打开。

方法 2：手工启动本地 HTTP 服务：

```bash
cd /Users/zyn/Projects/监测系统自动化
python3 -m http.server 8768 --bind 127.0.0.1 --directory reports/allure-report-selenium-final
open http://127.0.0.1:8768/
```

## 当前自动化范围

当前已实现两组可执行套件：

- 新增功能回归：23 条，覆盖登录、服务器 IP、系统设置、修改密码、管理员设置与退出登录。
- 核心监测冒烟/回归：11 条，覆盖首页、患者信息、监测记录、床位、网关、设备、参数设置与入院必填校验。

完整的 218 条需求追溯与实施状态见 `测试用例/监测系统_UI自动化测试用例.xlsx` 和 `测试用例/自动化实施状态.md`。

## 管理员用例规则

- `ADMIN-008` 会新增管理员并保留数据
- `ADMIN-018` 会删除它自己单独创建的 `autodel...` 测试账号
- 删除用例不会删除 `ADMIN-008` 新增保留的数据

## 常用手工命令

只跑主套件：

```bash
python3 -m pytest tests/selenium/test_new_feature_suite.py --headed --html=reports/selenium_new_feature_final.html --self-contained-html --alluredir=reports/allure-results-selenium-final
```

只生成 Allure：

```bash
allure generate reports/allure-results-selenium-final -o reports/allure-report-selenium-final --clean
```

打开 Pytest HTML：

```bash
open reports/selenium_new_feature_final.html
```

打开进度页：

```bash
open reports/progress.html
```

## 依赖

本机需要具备：

- `python3`
- `pytest`
- `allure`
- `open`
- `curl`
- `lsof`

## 当前日期

本文档更新日期：`2026-07-28`
