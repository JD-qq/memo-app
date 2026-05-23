# 备忘录应用 (Memo App)

一个功能完整的Windows备忘录应用程序，使用Python + Tkinter + SQLite构建。

## 功能特性

- 📝 创建、编辑、删除备忘录
- 📌 置顶重要备忘录
- ⭐ 优先级标记（普通/重要/紧急）
- 🏷️ 分类管理（自定义分类和颜色）
- 🔍 全文搜索
- 🎨 自定义背景颜色
- 🗄️ 图形化数据库管理器
- 💾 本地SQLite数据库存储

## 安装依赖

```bash
pip install -r requirements.txt
```

## 运行应用

### 方式一：直接运行可执行文件

双击 `dist/备忘录.exe` 启动（无需安装Python）

### 方式二：Python运行

```bash
python main.py
```

或双击 `start.bat` 启动。

## 打包为Windows可执行文件

```bash
pip install pyinstaller
pyinstaller --onefile --noconsole --name "备忘录" main.py
```

生成的可执行文件在 `dist/备忘录.exe`

或双击 `build.bat` 自动打包。

## 运行测试

```bash
python test_app.py
```

## 文件结构

```
memo_app/
├── main.py           # 主应用程序
├── database.py       # 数据库模块
├── test_app.py       # 测试脚本
├── requirements.txt  # 依赖列表
├── start.bat         # 启动脚本
└── memos.db          # 数据库文件（运行后自动创建）
```

## 使用说明

1. **新建备忘录**: 点击左侧"新建备忘录"按钮
2. **编辑备忘录**: 点击备忘录卡片上的编辑按钮
3. **置顶备忘录**: 点击📌按钮切换置顶状态
4. **删除备忘录**: 点击🗑️按钮删除
5. **搜索**: 在搜索框输入关键词
6. **分类筛选**: 点击左侧分类按钮
7. **背景颜色**: 点击"背景颜色"按钮自定义
8. **数据库管理**: 点击"数据库管理"查看和管理数据

## 技术栈

- Python 3.x
- CustomTkinter (现代UI组件)
- SQLite3 (本地数据库)
