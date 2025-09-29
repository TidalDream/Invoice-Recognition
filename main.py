import sys
import sys
import os
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QFileDialog, QTableWidget, QTableWidgetItem,
    QLabel, QProgressBar, QMessageBox, QDialog, QHeaderView, QCheckBox, QStyle
)
from PyQt5.QtGui import QIcon, QFont
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from ocr.ocr_processor import ocr_processor
from utils.data_extractor import InvoiceDataExtractor
import pandas as pd

class ProcessingThread(QThread):
    progress_updated = pyqtSignal(int)
    processing_finished = pyqtSignal(list)
    
    def __init__(self, file_paths):
        super().__init__()
        self.file_paths = file_paths
        
    def run(self):
        total_files = len(self.file_paths)
        results = []
        
        for i, file_path in enumerate(self.file_paths):
            try:
                # 处理单个文件
                result = ocr_processor.process_single_image(file_path)
                # 提取结构化发票信息
                extractor = InvoiceDataExtractor()
                structured_data = extractor.extract_all_info(result) if result else None
                results.append({
                    'file_path': file_path,
                    'success': True,
                    'data': result,
                    'structured_data': structured_data,
                    'raw_text': '\n'.join([item['text'] for item in result]) if result else ''
                })
            except Exception as e:
                results.append({
                    'file_path': file_path,
                    'success': False,
                    'error': str(e)
                })
            
            # 更新进度
            progress = int((i + 1) / total_files * 100)
            self.progress_updated.emit(progress)
        
        self.processing_finished.emit(results)

class InvoiceRecognizer(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("中文发票识别系统")
        self.setGeometry(100, 100, 1200, 800)
        self.selected_files = []
        self.ocr_results = []
        
        # 设置中心部件
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        
        # 创建主布局
        self.main_layout = QVBoxLayout(self.central_widget)
        
        # 添加UI组件
        self._init_ui()
        
    def _init_ui(self):
        # 创建标题
        title_label = QLabel("中文发票识别系统")
        title_font = QFont("SimHei", 16, QFont.Bold)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignCenter)
        self.main_layout.addWidget(title_label)
        
        # 创建按钮布局
        button_layout = QHBoxLayout()
        
        # 添加文件按钮
        self.add_files_btn = QPushButton("添加文件")
        self.add_files_btn.clicked.connect(self.add_files)
        self.add_files_btn.setFont(QFont("SimHei", 10))
        button_layout.addWidget(self.add_files_btn)
        
        # 开始处理按钮
        self.process_btn = QPushButton("开始识别")
        self.process_btn.clicked.connect(self.start_processing)
        self.process_btn.setFont(QFont("SimHei", 10))
        self.process_btn.setEnabled(False)
        button_layout.addWidget(self.process_btn)
        
        # 导出按钮
        self.export_btn = QPushButton("导出结果")
        self.export_btn.clicked.connect(self.export_results)
        self.export_btn.setFont(QFont("SimHei", 10))
        self.export_btn.setEnabled(False)
        button_layout.addWidget(self.export_btn)
        
        self.main_layout.addLayout(button_layout)
        
        # 文件列表标签
        self.file_list_label = QLabel("已选择文件: 0个")
        self.file_list_label.setFont(QFont("SimHei", 10))
        self.main_layout.addWidget(self.file_list_label)
        
        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(False)
        self.main_layout.addWidget(self.progress_bar)
        
        # 结果表格
        self.results_table = QTableWidget()
        self.results_table.setColumnCount(7)
        self.results_table.setHorizontalHeaderLabels(["文件名", "状态", "开票日期", "购买方", "销售方", "总金额", "开票人"])
        self.results_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.results_table.setFont(QFont("SimHei", 10))
        self.main_layout.addWidget(self.results_table)
        
        # 状态栏
        self.statusBar().showMessage("就绪")
        
    def add_files(self):
        file_paths, _ = QFileDialog.getOpenFileNames(
            self, "选择图像文件", ".", 
            "图像文件 (*.png *.jpg *.jpeg *.bmp *.tiff *.pdf)"
        )
        
        if file_paths:
            self.selected_files.extend(file_paths)
            self.update_file_list_display()
            self.process_btn.setEnabled(True)
            
    def update_file_list_display(self):
        self.file_list_label.setText(f"已选择文件: {len(self.selected_files)}个")
        
        # 更新表格
        self.results_table.setRowCount(len(self.selected_files))
        for i, file_path in enumerate(self.selected_files):
            file_name = os.path.basename(file_path)
            
            # 文件名
            name_item = QTableWidgetItem(file_name)
            name_item.setFlags(name_item.flags() & ~Qt.ItemIsEditable)
            self.results_table.setItem(i, 0, name_item)
            
            # 状态
            status_item = QTableWidgetItem("等待处理")
            status_item.setFlags(status_item.flags() & ~Qt.ItemIsEditable)
            status_item.setTextAlignment(Qt.AlignCenter)
            self.results_table.setItem(i, 1, status_item)
            
            # 开票日期
            date_item = QTableWidgetItem("")
            date_item.setFlags(date_item.flags() & ~Qt.ItemIsEditable)
            self.results_table.setItem(i, 2, date_item)
            
            # 购买方
            buyer_item = QTableWidgetItem("")
            buyer_item.setFlags(buyer_item.flags() & ~Qt.ItemIsEditable)
            self.results_table.setItem(i, 3, buyer_item)
            
            # 销售方
            seller_item = QTableWidgetItem("")
            seller_item.setFlags(seller_item.flags() & ~Qt.ItemIsEditable)
            self.results_table.setItem(i, 4, seller_item)
            
            # 总金额
            amount_item = QTableWidgetItem("")
            amount_item.setFlags(amount_item.flags() & ~Qt.ItemIsEditable)
            self.results_table.setItem(i, 5, amount_item)
            
            # 开票人
            issuer_item = QTableWidgetItem("")
            issuer_item.setFlags(issuer_item.flags() & ~Qt.ItemIsEditable)
            self.results_table.setItem(i, 6, issuer_item)
        
    def start_processing(self):
        if not self.selected_files:
            QMessageBox.information(self, "提示", "请先添加文件")
            return
        
        self.process_btn.setEnabled(False)
        self.add_files_btn.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.statusBar().showMessage("正在处理...")
        
        # 创建处理线程
        self.processing_thread = ProcessingThread(self.selected_files)
        self.processing_thread.progress_updated.connect(self.update_progress)
        self.processing_thread.processing_finished.connect(self.processing_complete)
        self.processing_thread.start()
        
    def update_progress(self, value):
        self.progress_bar.setValue(value)
        
    def processing_complete(self, results):
        self.ocr_results = results
        self.progress_bar.setValue(100)
        
        # 更新表格显示结果
        for i, result in enumerate(results):
            file_name = os.path.basename(result['file_path'])
            
            # 更新状态
            status_item = QTableWidgetItem("成功" if result['success'] else "失败")
            status_item.setFlags(status_item.flags() & ~Qt.ItemIsEditable)
            status_item.setTextAlignment(Qt.AlignCenter)
            
            if result['success']:
                status_item.setBackground(Qt.green)
                status_item.setForeground(Qt.white)
                
                # 获取结构化数据
                structured_data = result.get('structured_data') or {}
                
                # 开票日期
                date_item = QTableWidgetItem(structured_data.get('date', ''))
                date_item.setFlags(date_item.flags() & ~Qt.ItemIsEditable)
                self.results_table.setItem(i, 2, date_item)
                
                # 购买方
                buyer_name = structured_data.get('buyer', {}).get('name', '')
                buyer_item = QTableWidgetItem(buyer_name)
                buyer_item.setFlags(buyer_item.flags() & ~Qt.ItemIsEditable)
                self.results_table.setItem(i, 3, buyer_item)
                
                # 销售方
                seller_name = structured_data.get('seller', {}).get('name', '')
                seller_item = QTableWidgetItem(seller_name)
                seller_item.setFlags(seller_item.flags() & ~Qt.ItemIsEditable)
                self.results_table.setItem(i, 4, seller_item)
                
                # 总金额
                total_amount = structured_data.get('total_amount', '')
                amount_item = QTableWidgetItem(total_amount)
                amount_item.setFlags(amount_item.flags() & ~Qt.ItemIsEditable)
                self.results_table.setItem(i, 5, amount_item)
                
                # 开票人
                issuer = structured_data.get('issuer', '')
                issuer_item = QTableWidgetItem(issuer)
                issuer_item.setFlags(issuer_item.flags() & ~Qt.ItemIsEditable)
                self.results_table.setItem(i, 6, issuer_item)
            else:
                status_item.setBackground(Qt.red)
                status_item.setForeground(Qt.white)
                # 清空错误行的其他列
                for col in range(2, 6):
                    empty_item = QTableWidgetItem("")
                    empty_item.setFlags(empty_item.flags() & ~Qt.ItemIsEditable)
                    self.results_table.setItem(i, col, empty_item)
        
        self.statusBar().showMessage(f"处理完成: {len(results)}个文件，{sum(1 for r in results if r['success'])}个成功")
        self.add_files_btn.setEnabled(True)
        self.export_btn.setEnabled(True)
        
    def export_results(self):
        if not self.ocr_results or not any(r['success'] for r in self.ocr_results):
            QMessageBox.information(self, "提示", "没有可导出的结果")
            return
        
        # 创建导出对话框
        export_dialog = QDialog()
        export_dialog.setWindowTitle("导出设置")
        export_dialog.setGeometry(200, 200, 400, 300)
        layout = QVBoxLayout(export_dialog)
        
        # 选择导出格式
        format_label = QLabel("选择导出格式:")
        layout.addWidget(format_label)
        
        format_layout = QHBoxLayout()
        excel_check = QCheckBox("Excel (.xlsx)")
        excel_check.setChecked(True)
        csv_check = QCheckBox("CSV (.csv)")
        format_layout.addWidget(excel_check)
        format_layout.addWidget(csv_check)
        layout.addLayout(format_layout)
        
        # 选择导出字段
        fields_label = QLabel("选择导出字段:")
        layout.addWidget(fields_label)
        
        fields_layout = QVBoxLayout()
        field_checkboxes = {
            'invoice_type': QCheckBox("发票类型"),
            'invoice_number': QCheckBox("发票号码"),
            'date': QCheckBox("开票日期"),
            'buyer_name': QCheckBox("购买方名称"),
            'buyer_tax_id': QCheckBox("购买方税号"),
            'seller_name': QCheckBox("销售方名称"),
            'seller_tax_id': QCheckBox("销售方税号"),
            'tax_rate': QCheckBox("合计金额"),
            'tax_amount': QCheckBox("合计税额"),
            'total_amount': QCheckBox("价税合计"),
            'issuer': QCheckBox("开票人"),
            'note': QCheckBox("备注")
        }
        
        # 默认全选
        for checkbox in field_checkboxes.values():
            checkbox.setChecked(True)
            fields_layout.addWidget(checkbox)
        
        layout.addLayout(fields_layout)
        
        # 选择保存位置
        save_btn = QPushButton("选择保存位置")
        save_path = [""]
        
        def choose_save_path():
            path = QFileDialog.getSaveFileName(
                export_dialog, "保存文件", ".", "Excel文件 (*.xlsx);;CSV文件 (*.csv)"
            )[0]
            save_path[0] = path
            save_btn.setText(f"已选择: {os.path.basename(path)}" if path else "选择保存位置")
        
        save_btn.clicked.connect(choose_save_path)
        layout.addWidget(save_btn)
        
        # 确认按钮
        confirm_btn = QPushButton("确认导出")
        
        def do_export():
            if not save_path[0]:
                QMessageBox.information(export_dialog, "提示", "请选择保存位置")
                return
            
            try:
                # 准备数据
                data = []
                for result in self.ocr_results:
                    if result['success']:
                        structured_data = result.get('structured_data', {})
                        buyer_data = structured_data.get('buyer', {})
                        seller_data = structured_data.get('seller', {})
                        data.append({
                    '文件名': os.path.basename(result['file_path']),
                    '发票类型': structured_data.get('invoice_type', ''),
                    '发票号码': structured_data.get('invoice_number', ''),
                    '开票日期': structured_data.get('date', ''),
                    '购买方名称': buyer_data.get('name', ''),
                    '购买方税号': buyer_data.get('tax_id', ''),
                    '销售方名称': seller_data.get('name', ''),
                    '销售方税号': seller_data.get('tax_id', ''),
                    '合计金额': structured_data.get('amount', ''),
                    '合计税额': structured_data.get('tax_amount', ''),
                    '价税合计': structured_data.get('total_amount', ''),
                    '开票人': structured_data.get('issuer', ''),
                    '备注': structured_data.get('note', '')
                })
                
                # 根据选择的字段过滤数据
                selected_fields = []
                if field_checkboxes['invoice_type'].isChecked():
                    selected_fields.append('发票类型')
                if field_checkboxes['invoice_number'].isChecked():
                    selected_fields.append('发票号码')
                if field_checkboxes['date'].isChecked():
                    selected_fields.append('开票日期')
                if field_checkboxes['buyer_name'].isChecked():
                    selected_fields.append('购买方名称')
                if field_checkboxes['buyer_tax_id'].isChecked():
                    selected_fields.append('购买方税号')
                if field_checkboxes['seller_name'].isChecked():
                    selected_fields.append('销售方名称')
                if field_checkboxes['seller_tax_id'].isChecked():
                    selected_fields.append('销售方税号')
                if field_checkboxes['tax_rate'].isChecked():
                    selected_fields.append('合计金额')
                if field_checkboxes['tax_amount'].isChecked():
                    selected_fields.append('合计税额')
                if field_checkboxes['total_amount'].isChecked():
                    selected_fields.append('价税合计')
                if field_checkboxes['issuer'].isChecked():
                    selected_fields.append('开票人')
                if field_checkboxes['note'].isChecked():
                    selected_fields.append('备注')
                
                # 确保至少选择一个字段
                if not selected_fields:
                    QMessageBox.warning(export_dialog, '警告', '请至少选择一个导出字段')
                    return
                
                # 添加文件名作为必选字段
                selected_columns = ['文件名'] + selected_fields
                
                # 创建只包含所选字段的数据
                filtered_data = []
                for item in data:
                    filtered_item = {'文件名': item['文件名']}
                    for field in selected_fields:
                        filtered_item[field] = item[field]
                    filtered_data.append(filtered_item)
                
                df = pd.DataFrame(filtered_data)
                
                # 保存文件
                if excel_check.isChecked() or (not csv_check.isChecked()):
                    if not save_path[0].endswith('.xlsx'):
                        save_path[0] += '.xlsx'
                    from openpyxl import load_workbook
                    from openpyxl.styles import Alignment

                    # 保存DataFrame到Excel
                    with pd.ExcelWriter(save_path[0], engine='openpyxl') as writer:
                        df.to_excel(writer, index=False, sheet_name='Sheet1')

                    # 加载工作簿并调整列宽
                    wb = load_workbook(save_path[0])
                    ws = wb['Sheet1']

                    # 增强中文适配：调整列宽为内容宽度的2.5倍并确保至少12个字符宽度
                    for column_cells in ws.columns:
                        # 显式遍历所有单元格计算最大宽度，确保包含内容行
                        max_length = 0
                        for cell in column_cells:
                              if cell.value is not None:
                                  text = str(cell.value)
                                  current_length = 0
                                  for char in text:
                                      # 中文按2个字符宽度计算
                                      if '\u4e00' <= char <= '\u9fff':
                                          current_length += 2
                                      else:
                                          current_length += 1
                                  if current_length > max_length:
                                      max_length = current_length
                        # 增加中文适配系数(2.5)并扩大最小宽度
                        adjusted_width = max((max_length + 2) * 1.2, 12)
                        ws.column_dimensions[column_cells[0].column_letter].width = adjusted_width

                    # 保存调整后的文件
                    wb.save(save_path[0])
                elif csv_check.isChecked():
                    if not save_path[0].endswith('.csv'):
                        save_path[0] += '.csv'
                    df.to_csv(save_path[0], index=False, encoding='utf-8-sig')
                
                QMessageBox.information(self, "成功", f"导出成功: {save_path[0]}")
                export_dialog.close()
            except Exception as e:
                QMessageBox.critical(self, "导出失败", f"导出过程中出错: {str(e)}")
        
        confirm_btn.clicked.connect(do_export)
        layout.addWidget(confirm_btn)
        
        export_dialog.setLayout(layout)
        export_dialog.exec_()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    # 设置全局字体，确保中文显示正常
    font = QFont("SimHei")
    app.setFont(font)
    window = InvoiceRecognizer()
    # 将窗口居中显示
    window.setGeometry(
        QStyle.alignedRect(
            Qt.LeftToRight,
            Qt.AlignCenter,
            window.size(),
            app.desktop().availableGeometry()
        )
    )
    window.show()
    sys.exit(app.exec_())