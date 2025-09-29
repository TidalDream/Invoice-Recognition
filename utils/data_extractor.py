import datetime
import re

class InvoiceDataExtractor:
    def __init__(self):
        # 初始化正则表达式模式
        self.patterns = {
            # 发票号码模式
            'invoice_number': [
                re.compile(r'发票号码[:：]?\s*([A-Za-z0-9]{10,20})'),
                re.compile(r'([A-Za-z0-9]{10,20})\s*发票号码')
            ],
            
            # 开票日期
            'date': [
                re.compile(r'开票日期[:：]?\s*(\d{4}[-年/]\d{1,2}[-月/]\d{1,2}日?)'),
                re.compile(r'日期[:：]?\s*(\d{4}[-年/]\d{1,2}[-月/]\d{1,2}日?)'),
                re.compile(r'(\d{4}[-年/]\d{1,2}[-月/]\d{1,2}日?)')
            ],
            
            # 购买方信息
             'buyer_name': [
                re.compile(r'名称[:：]?\s*([^\n]+)')  # 匹配完整名称字段直至行尾
            ],
            'buyer_tax_id': [
                re.compile(r'纳税人识别号[:：]?\s*([A-Z0-9]{18})'),
                re.compile(r'税号[:：]?\s*([A-Z0-9]{18})')
            ],
            
            # 销售方信息
            'seller_name': [
                re.compile(r'(?:名称[:：]?\s*.*?){1}名称[:：]?\s*([^\n]+)', re.DOTALL)  # 优化匹配第二次出现的名称字段（忽略中间内容）
            ],
            'seller_tax_id': [
                re.compile(r'(?:纳税人识别号[:：]?\s*.*?){1}纳税人识别号[:：]?\s*([A-Z0-9]{18})', re.DOTALL)
            ],
            
            # 发票类型
            'invoice_type': [
                re.compile(r'(电子发票\s*[（(]?\s*普通发票\s*[）)]?)'),  # 匹配电子发票（普通发票）
            ],
            
            # 金额信息
            'amount': [
                re.compile(r'[¥￥]\s*(\d+\.?\d{0,2})'),  # 提取包含¥/￥符号的完整金额
                re.compile(r'金额[:：]?\s*([¥￥]?\s*\d+\.?\d{0,2})'),
                re.compile(r'金额[:：]?\s*(\d+\.?\d{0,2})\s*元')
            ],
            'tax_amount': [
                re.compile(r'(?:.*?[¥￥]\s*\d+\.?\d{0,2}.*?)[¥￥]\s*(\d+\.?\d{0,2})', re.DOTALL),  # 提取包含¥/￥符号的完整金额，支持跨行匹配
                re.compile(r'税额[:：]?\s*([¥￥]?\s*\d+\.?\d{0,2})'),
                re.compile(r'税额[:：]?\s*(\d+\.?\d{0,2})\s*元')
            ],
            'total_amount': [
                re.compile(r'[（(]小写[）)]\s*[¥￥]\s*(\d{1,3}(?:,?\d{3})*\.\d{2})')
            ],
            
            # 人员信息

            'issuer': [
                re.compile(r'开票人[:：]?\s*(.+)'),
                re.compile(r'开票人[:：]?\s*(.+)')
            ],
            'note': [
                re.compile(r'备注[:：]?\s*([^\n]+)')
            ]
        }

        
    def extract_date(self, date_str):
        """标准化日期格式为YYYY-MM-DD"""
        if not date_str:
            return None
        
        # 移除可能的"日"字
        date_str = date_str.replace('日', '')
        
        # 尝试多种日期格式
        date_formats = ['%Y-%m-%d', '%Y年%m月%d', '%Y/%m/%d', '%Y%m%d', '%Y-%m-%d']
        
        for fmt in date_formats:
            try:
                date_obj = datetime.datetime.strptime(date_str, fmt)
                return date_obj.strftime('%Y-%m-%d')
            except ValueError:
                continue
        
        # 如果都失败，尝试提取数字后重新组合
        digits = re.findall(r'\d+', date_str)
        if len(digits) == 3 and all(len(d) >= 2 for d in digits):
            return f"{digits[0]}-{digits[1].zfill(2)}-{digits[2].zfill(2)}"
        return None
    
    def extract_field(self, text, field_name):
        """从文本中提取特定字段的值"""
        if field_name not in self.patterns:
            return None
        
        for pattern in self.patterns[field_name]:
            match = pattern.search(text)
            if match:
                return match.group(1).strip()
        return None
    
    def extract_all_info(self, ocr_results):
        """从OCR结果中提取所有发票信息，已取消项目信息提取"""
        # 将OCR结果转换为纯文本
        full_text = '\n'.join([item['text'] for item in ocr_results if 'text' in item])
        # print(full_text)
        # 提取所有字段信息
        result = {
            'invoice_number': self.extract_field(full_text, 'invoice_number'),
            'date': self.extract_date(self.extract_field(full_text, 'date')),
            'buyer': {
                'name': self.extract_field(full_text, 'buyer_name'),
                'tax_id': self.extract_field(full_text, 'buyer_tax_id')
            },
            'seller': {
                'name': self.extract_field(full_text, 'seller_name'),
                'tax_id': self.extract_field(full_text, 'seller_tax_id')
            },
            'amount': "￥" + self.extract_field(full_text, 'amount'),
            'tax_amount': "￥" + self.extract_field(full_text, 'tax_amount'),
            'total_amount': "￥" + self.extract_field(full_text, 'total_amount'),
            'payee': self.extract_field(full_text, 'payee'),
            'checker': self.extract_field(full_text, 'checker'),
            'issuer': self.extract_field(full_text, 'issuer'),
            'invoice_type': self.extract_invoice_type(full_text)
        }
        
        return result
    
    def extract_invoice_type(self, text):
        """提取发票类型"""
        for pattern in self.patterns['invoice_type']:
            match = pattern.search(text)
            if match:
                return match.group(1)
        # 如果没有匹配到具体类型，返回默认值
        return '电子发票（增值税专用发票）'