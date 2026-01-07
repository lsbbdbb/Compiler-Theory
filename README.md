# LR(1)语法分析器

一个功能完整的LR(1)语法分析器实现，包含GUI界面、测试工具和完整的文档。

## ✨ 功能特性

- ✅ **完整的LR(1)算法实现**：闭包计算、GOTO函数、项目集构造、分析表生成
- ✅ **图形化界面**：基于PyQt5的友好用户界面
- ✅ **多种输入方式**：支持直接输入分析表、项目集或文法
- ✅ **智能错误处理**：精准定位错误行、高亮显示、详细错误提示
- ✅ **空产生式支持**：正确处理空串（ε/none）
- ✅ **测试工具**：自动生成测试用的分析表和项目集文件
- ✅ **AI辅助功能**：智能生成文法规则
- ✅ **语义分析**：符号表管理和类型检查
- ✅ **自动机可视化**：NFA/DFA/MFA图形化显示

## 🚀 快速开始

### 安装依赖

```bash
pip install PyQt5
```

完整功能（包含AI和可视化）：
```bash
pip install PyQt5 zhipuai requests graphviz
```

### 运行程序

#### 方式一：一键启动（推荐）
```bash
python start_all.py
```

#### 方式二：分别启动
```bash
# 启动LR(1)分析器
python run_lr1_analyzer.py

# 启动测试文件生成工具
python create_test_files.py
```

## 📁 项目结构

```
Sample-Compiler/
├── LR1.py                    # LR(1)核心算法
├── LR1_analyzer.py           # LR(1)分析器类
├── LR1_analyzer_ui.py        # GUI主界面
├── create_test_files.py      # 测试文件生成工具
├── run_lr1_analyzer.py      # 分析器启动文件
├── start_all.py              # 一键启动脚本
├── utils.py                  # First/Follow集计算
├── extract_word.py           # 词法分析器
└── ...
```

详细结构请查看项目文件。

## 📖 文档

- [核心代码部分说明.md](核心代码部分说明.md) - 10个核心代码部分详解
- [create_test_files_测试案例.md](create_test_files_测试案例.md) - 测试工具使用案例
- [LR1_analyzer_测试案例.md](LR1_analyzer_测试案例.md) - 分析器使用案例

## 🎯 主要功能

### 1. LR(1)文法分析
- 自动构造项目集规范族
- 生成LR(1)分析表
- 检测移进-归约冲突和归约-归约冲突
- 支持空产生式

### 2. 语法分析
- 对输入串进行语法分析
- 显示详细的分析过程
- 错误定位和提示

### 3. 测试工具
- 文法格式验证
- 自动生成分析表和项目集文件
- 错误行高亮显示

## 💻 系统要求

- Python 3.7+
- PyQt5 >= 5.15.0
- Windows / Linux / macOS

## 📦 打包为exe

```bash
pip install pyinstaller
pyinstaller -F -w start_all.py
```

生成的exe位于 `dist/start_all.exe`

## 🔧 技术栈

- **GUI框架**: PyQt5
- **算法**: LR(1)语法分析
- **数据存储**: Pickle
- **可视化**: Graphviz（可选）

## 📝 使用示例

### 输入文法示例

```
S_ → E
E → E + T
E → T
T → T * F
T → F
F → ( E )
F → id
```

### 分析输入串

```
id + id * id
```

## 🤝 贡献

欢迎提交Issue和Pull Request！

## 📄 许可证

本项目仅供学习使用。

## 👨‍💻 作者

编译原理课程设计项目

---

**注意**：本项目是编译原理课程设计，实现了完整的LR(1)语法分析器功能。

