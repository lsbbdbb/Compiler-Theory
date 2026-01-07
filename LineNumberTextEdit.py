# -*- coding: utf-8 -*-
"""
带行号的文本编辑器组件
"""

from PyQt5.QtWidgets import QWidget, QTextEdit, QVBoxLayout, QHBoxLayout
from PyQt5.QtCore import Qt, QRect, QSize, QPoint
from PyQt5.QtGui import QColor, QPainter, QFont, QTextCharFormat, QTextCursor, QFontMetrics


class LineNumberArea(QWidget):
    """行号区域"""
    
    def __init__(self, editor):
        super().__init__(editor)
        self.editor = editor
        
    def sizeHint(self):
        return QSize(self.editor.line_number_area_width(), 0)
    
    def paintEvent(self, event):
        self.editor.line_number_area_paint_event(event)


class LineNumberTextEdit(QWidget):
    """带行号的文本编辑器"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.text_edit = QTextEdit()
        self.line_number_area = LineNumberArea(self)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.line_number_area)
        layout.addWidget(self.text_edit)
        
        # 错误行标记 - 先初始化
        self.error_lines = set()
        self.error_format = QTextCharFormat()
        self.error_format.setBackground(QColor(255, 200, 200))  # 浅红色背景
        
        # 连接信号 - QTextEdit使用文档信号
        self.text_edit.document().contentsChanged.connect(self.update_line_number_area_width)
        self.text_edit.verticalScrollBar().valueChanged.connect(self.line_number_area.update)
        self.text_edit.cursorPositionChanged.connect(self.highlight_current_line)
        self.text_edit.textChanged.connect(self.line_number_area.update)
        
        self.update_line_number_area_width()
        self.highlight_current_line()
        
    def line_number_area_width(self):
        """计算行号区域宽度"""
        digits = 1
        # QTextEdit使用document().blockCount()
        max_num = max(1, self.text_edit.document().blockCount())
        while max_num >= 10:
            max_num /= 10
            digits += 1
        
        font_metrics = self.fontMetrics()
        space = 10 + font_metrics.width('9') * digits
        return max(30, space)  # 最小宽度30
    
    def update_line_number_area_width(self, *args):
        """更新行号区域宽度"""
        width = self.line_number_area_width()
        self.line_number_area.setFixedWidth(width)
    
    def line_number_area_paint_event(self, event):
        """绘制行号"""
        painter = QPainter(self.line_number_area)
        painter.fillRect(event.rect(), QColor(240, 240, 240))
        
        # 获取文档
        document = self.text_edit.document()
        block = document.firstBlock()
        block_number = 0
        
        # 获取滚动位置
        scroll_bar = self.text_edit.verticalScrollBar()
        scroll_value = scroll_bar.value() if scroll_bar else 0
        
        font_metrics = self.fontMetrics()
        line_height = font_metrics.height()
        
        # 计算可见区域
        viewport_height = self.text_edit.viewport().height()
        start_line = max(0, scroll_value // line_height - 1)
        end_line = start_line + (viewport_height // line_height) + 2
        
        # 跳过前面的块
        current_line = 0
        while block.isValid() and current_line < start_line:
            block = block.next()
            current_line += 1
        
        # 绘制可见的行号
        y_pos = -(scroll_value % line_height)
        while block.isValid() and current_line <= end_line:
            number = str(block_number + 1)
            
            # 如果是错误行，用红色显示
            if block_number in self.error_lines:
                painter.setPen(QColor(200, 0, 0))
                painter.setFont(QFont("Courier", 9, QFont.Bold))
            else:
                painter.setPen(QColor(100, 100, 100))
                painter.setFont(QFont("Courier", 9))
            
            painter.drawText(
                0, int(y_pos),
                self.line_number_area.width() - 5, line_height,
                Qt.AlignRight, number
            )
            
            block = block.next()
            block_number += 1
            current_line += 1
            y_pos += line_height
            
            if y_pos > viewport_height:
                break
    
    def highlight_current_line(self):
        """高亮当前行和错误行"""
        extra_selections = []
        
        if not self.text_edit.isReadOnly():
            # 高亮当前行
            selection = QTextEdit.ExtraSelection()
            line_color = QColor(240, 240, 255)
            selection.format.setBackground(line_color)
            selection.format.setProperty(QTextCharFormat.FullWidthSelection, True)
            selection.cursor = self.text_edit.textCursor()
            selection.cursor.clearSelection()
            extra_selections.append(selection)
        
        # 高亮错误行
        for line_num in self.error_lines:
            document = self.text_edit.document()
            block = document.findBlockByNumber(line_num)
            if block.isValid():
                cursor = QTextCursor(block)
                selection = QTextEdit.ExtraSelection()
                selection.format = self.error_format
                selection.format.setProperty(QTextCharFormat.FullWidthSelection, True)
                selection.cursor = cursor
                selection.cursor.clearSelection()
                extra_selections.append(selection)
        
        self.text_edit.setExtraSelections(extra_selections)
    
    def set_error_line(self, line_number):
        """标记错误行（从0开始）"""
        self.error_lines.add(line_number)
        self.highlight_current_line()
        self.line_number_area.update()
    
    def highlight_symbol(self, symbol):
        """高亮显示特定的符号（用于语法错误）
        
        Args:
            symbol: 要高亮的符号（带引号或不带引号）
        """
        # 移除引号
        clean_symbol = symbol.strip("'\"")
        if not clean_symbol:
            return
        
        # 获取文档内容
        document = self.text_edit.document()
        text = document.toPlainText()
        
        if not text:
            return
        
        # 创建错误格式
        error_format = QTextCharFormat()
        error_format.setBackground(QColor(255, 150, 150))  # 更明显的红色背景
        error_format.setForeground(QColor(200, 0, 0))  # 深红色文字
        error_format.setFontWeight(75)  # 加粗
        
        # 使用QTextCursor的find方法来查找和高亮
        cursor = QTextCursor(document)
        cursor.movePosition(QTextCursor.Start)
        
        # 查找所有匹配的符号
        while True:
            # 使用find方法查找符号
            cursor = document.find(clean_symbol, cursor)
            if cursor.isNull():
                break
            
            # 检查是否是独立的符号（前后是空格、运算符或边界）
            start_pos = cursor.selectionStart()
            end_pos = cursor.selectionEnd()
            
            # 获取前后字符
            prev_char = ''
            next_char = ''
            if start_pos > 0:
                prev_cursor = QTextCursor(document)
                prev_cursor.setPosition(start_pos - 1)
                prev_cursor.setPosition(start_pos, QTextCursor.KeepAnchor)
                prev_char = prev_cursor.selectedText()
            if end_pos < document.characterCount():
                next_cursor = QTextCursor(document)
                next_cursor.setPosition(end_pos)
                next_cursor.setPosition(end_pos + 1, QTextCursor.KeepAnchor)
                next_char = next_cursor.selectedText()
            
            # 检查边界
            char_count = document.characterCount()
            is_word_boundary = (
                start_pos == 0 or 
                end_pos >= char_count - 1 or
                (prev_char and prev_char in [' ', '\t', '\n', '+', '-', '*', '/', '(', ')', '=', ',', ';']) or
                (next_char and next_char in [' ', '\t', '\n', '+', '-', '*', '/', '(', ')', '=', ',', ';'])
            )
            
            if is_word_boundary:
                cursor.mergeCharFormat(error_format)
            
            # 移动到下一个位置继续查找（避免重复查找同一个位置）
            cursor.setPosition(end_pos)
    
    def clear_errors(self):
        """清除所有错误标记"""
        self.error_lines.clear()
        # 清除所有字符格式（但保留基本格式）
        document = self.text_edit.document()
        cursor = QTextCursor(document)
        cursor.movePosition(QTextCursor.Start)
        cursor.movePosition(QTextCursor.End, QTextCursor.KeepAnchor)
        default_format = QTextCharFormat()
        default_format.setBackground(QColor(255, 255, 255))  # 白色背景
        default_format.setForeground(QColor(0, 0, 0))  # 黑色文字
        default_format.setFontWeight(50)  # 正常粗细
        cursor.setCharFormat(default_format)
        self.highlight_current_line()
        self.line_number_area.update()
    
    def setText(self, text):
        """设置文本"""
        self.text_edit.setText(text)
        self.clear_errors()
    
    def toPlainText(self):
        """获取纯文本"""
        return self.text_edit.toPlainText()
    
    def setPlaceholderText(self, text):
        """设置占位符文本"""
        self.text_edit.setPlaceholderText(text)
    
    def setReadOnly(self, readonly):
        """设置只读"""
        self.text_edit.setReadOnly(readonly)
    
    def setFont(self, font):
        """设置字体"""
        self.text_edit.setFont(font)
    
    def textCursor(self):
        """获取文本光标"""
        return self.text_edit.textCursor()
    
    def document(self):
        """获取文档"""
        return self.text_edit.document()
    
    def setMaximumHeight(self, height):
        """设置最大高度"""
        self.text_edit.setMaximumHeight(height)
