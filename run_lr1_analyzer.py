# -*- coding: utf-8 -*-
"""
LR(1)语法分析程序启动文件
"""

import sys
from PyQt5.QtWidgets import QApplication
from LR1_analyzer_ui import LR1AnalyzerWindow

if __name__ == '__main__':
    app = QApplication(sys.argv)
    
    # 设置应用样式
    app.setStyle('Fusion')
    
    window = LR1AnalyzerWindow()
    window.show()
    
    sys.exit(app.exec_())

