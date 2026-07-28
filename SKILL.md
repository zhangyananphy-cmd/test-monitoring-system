# 监测系统自动化 Skill

## 目标

这个目录用于运行监测系统的 Selenium + pytest 自动化，并生成进度页、Pytest HTML 报告和 Allure 报告。

## 目录

- 项目根目录：`/Users/zyn/Projects/监测系统自动化`
- 一键脚本：`scripts/run_and_open_reports.sh`
- 主用例：`tests/selenium/test_new_feature_suite.py`
- 公共报告钩子：`tests/conftest.py`
- Selenium 固件：`tests/selenium/conftest.py`

## 一键运行

进入目录后执行：

```bash
cd /Users/zyn/Projects/监测系统自动化
./scripts/run_and_open_reports.sh
```

可选参数：

```bash
./scripts/run_and_open_reports.sh --port 8770
./scripts/run_and_open_reports.sh --no-open
```

## 执行结果

运行后会生成：

- 进度页：`reports/progress.html`
- Pytest HTML：`reports/selenium_new_feature_final.html`
- Allure 结果：`reports/allure-results-selenium-final`
- Allure 静态报告：`reports/allure-report-selenium-final`

## Allure 打开方式

不要直接双击 `index.html`。

原因：

- Allure 页面会读取本地 JSON 数据
- 浏览器在 `file://` 模式下经常拦截这些资源

正确方式是通过本地 HTTP 服务打开。一键脚本会自动启动服务并打开浏览器。

如果手工打开，可执行：

```bash
python3 -m http.server 8768 --bind 127.0.0.1 --directory reports/allure-report-selenium-final
open http://127.0.0.1:8768/
```

## 当前测试范围

当前主套件共 23 条，覆盖：

- 登录
- 服务器 IP 配置
- 系统设置
- 修改密码
- 管理员设置
- 退出登录确认

## 管理员设置用例规则

- `ADMIN-008 新增管理员成功`：新增后保留数据，不自动删除
- `ADMIN-018 删除管理员成功`：只删除用例自己创建的 `autodel...` 测试账号
- 删除用例不会删除 `ADMIN-008` 新增保留的数据

## 依赖

需要本机具备以下命令：

- `python3`
- `pytest`
- `allure`
- `open`
- `curl`
- `lsof`

## 常用命令

只跑主套件：

```bash
python3 -m pytest tests/selenium/test_new_feature_suite.py --headed --html=reports/selenium_new_feature_final.html --self-contained-html --alluredir=reports/allure-results-selenium-final
```

生成 Allure：

```bash
allure generate reports/allure-results-selenium-final -o reports/allure-report-selenium-final --clean
```
