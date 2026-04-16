# Python API Automation Demo

一个用于学习和展示的 Python 接口自动化测试项目，基于：

- `Requests`
- `Pytest`
- `YAML`
- `Allure`
- `PyMySQL`

项目当前覆盖三类场景：

- 登录接口测试
- Session / Cookie 保持测试
- User 查询接口测试

## Main Features

- YAML 数据驱动用例管理
- 通用 `ApiClient` 请求封装
- 通用响应断言规则
- Allure 报告输出
- MySQL 测试结果落库
- 支持 `requests.Session()` 会话复用

## Project Structure

```text
.
|-- common/             # 请求封装、断言、配置、数据库、结果记录
|-- config/             # 环境与数据库配置
|-- data/               # 示例 YAML 测试数据
|-- sql/                # 数据库初始化脚本
|-- testcases/          # pytest 测试入口
|-- pyproject.toml
`-- README.md
```

## Local Setup

仓库中提交的是脱敏后的示例文件：

- `data/login_cases.example.yaml`
- `data/session_cases.example.yaml`
- `data/user_cases.example.yaml`

本地运行前，请先复制为真实文件：

```powershell
Copy-Item data\login_cases.example.yaml data\login_cases.yaml
Copy-Item data\session_cases.example.yaml data\session_cases.yaml
Copy-Item data\user_cases.example.yaml data\user_cases.yaml
```

然后把下面的占位内容替换成你自己的 ReqRes API key：

```yaml
x-api-key: "use your own key here"
```

需要替换的文件：

- `data/login_cases.yaml`
- `data/user_cases.yaml`

说明：

- `data/session_cases.yaml` 使用的是 `httpbin` cookie 演示接口，不需要 API key
- 真实 `data/*.yaml` 文件已被 `.gitignore` 忽略，不会上传到 GitHub

## Install

```powershell
uv sync
```

## Run Tests

```powershell
.venv\Scripts\pytest testcases --alluredir=reports\allure-results
```

## View Allure Report

建议先清理旧结果，再生成最新报告：

```powershell
Remove-Item -Recurse -Force reports\allure-results\*
.venv\Scripts\pytest testcases --alluredir=reports\allure-results
allure serve reports\allure-results
```

## Notes

- ReqRes 用于登录和用户查询演示
- httpbin 用于 Session / Cookie 场景演示
- MySQL 未启动时，测试仍可运行，只会跳过结果落库

