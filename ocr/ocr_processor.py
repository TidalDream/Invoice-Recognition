import sys
import time
from PIL import Image

class MockImghdr:
    @staticmethod
    def what(file):
        try:
            with Image.open(file) as img:
                return img.format.lower()
        except:
            return None

sys.modules['imghdr'] = MockImghdr()

from paddleocr import PaddleOCR
import cv2
import numpy as np
from PIL import Image
import os
import re
class OCRProcessor:
    def __init__(self):
        # 初始化PaddleOCR，使用中文模型
        self.ocr = PaddleOCR(
            use_angle_cls=True,
            lang='ch',
            enable_mkldnn=True,
            device='gpu',
        )
        
    def preprocess_image(self, image_path):
        """图像预处理，增强识别效果"""
        # 读取图像
        img = cv2.imread(image_path)
        if img is None:
            print(f"无法读取图像: {image_path}")
            return None
        
        # 转换为灰度图
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # 先应用对比度增强
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
        contrast_enhanced = clahe.apply(gray)

        # 再应用Otsu阈值处理
        # _, thresh = cv2.threshold(contrast_enhanced, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        
        # 确保data目录存在（使用绝对路径）
        data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data')
        os.makedirs(data_dir, exist_ok=True)
        
        # 保存预处理后的图像用于调试
        temp_path = os.path.join(data_dir, 'preprocessed_temp.jpg')
        if not cv2.imwrite(temp_path, contrast_enhanced):
            print(f"无法保存预处理图像到 {temp_path}")
            return None
        
        print(f"预处理图像已保存: {temp_path}, 大小: {contrast_enhanced.shape}")
        return temp_path
        
    def process_single_image(self, image_path):
        """处理单张图像或PDF文件并返回OCR结果"""
        if not os.path.exists(image_path):
            print(f"文件不存在: {image_path}")
            raise FileNotFoundError(f"文件不存在: {image_path}")

        # 检查是否为PDF文件
        if image_path.lower().endswith('.pdf'):
            return self._process_pdf_file(image_path)

        # 处理图像文件
        preprocessed_path = image_path
        if preprocessed_path is None:
            print(f"图像预处理失败: {image_path}")
            return None
        
        # 执行OCR识别
        try:
            print(f"开始OCR识别: {preprocessed_path}")
            start_time = time.time()
            result = self.ocr.predict(preprocessed_path)
            end_time = time.time()
            duration = end_time - start_time
            print(f"文件识别时长: {duration:.2f}秒")
            print(f"OCR识别完成，原始结果长度: {len(result) if result else 0}")
            if not result:
                print(f"OCR识别结果为空: {image_path}")
        except Exception as e:
            print(f"OCR识别出错: {str(e)}")
            result = []
        
        # 解析结果
        ocr_result = []
        try:
            print(f"原始OCR结果: {result}...")  # 打印前2个结果元素
            
            # 优先检查顶层rec_texts字段
            if isinstance(result, dict) and 'rec_texts' in result and isinstance(result['rec_texts'], list):
                print(f"从顶层结果提取rec_texts: {result['rec_texts'][:5]}")
                for text in result['rec_texts']:
                    if text and text.strip():
                        ocr_result.append({
                            'text': text.strip(),
                            'confidence': 0.9,
                            'coordinates': []
                        })
                print(f"处理顶层rec_texts后提取到{len(ocr_result)}个文本块")
                return ocr_result
            
            # 检查结果列表中是否包含rec_texts
            for item in result:
                if isinstance(item, dict) and 'rec_texts' in item and isinstance(item['rec_texts'], list):
                    print(f"从列表项提取rec_texts: {item['rec_texts'][:5]}")
                    for text in item['rec_texts']:
                        if text and text.strip():
                            ocr_result.append({
                                'text': text.strip(),
                                'confidence': 0.9,
                                'coordinates': []
                            })
                    # 移除提前返回，继续处理其他项
            
            # 确保result是列表类型
            if not isinstance(result, list):
                print("OCR结果不是预期的列表类型")
                return ocr_result
            
            # 检查PaddleOCR返回的结果结构
            for line_idx, line in enumerate(result):
                # 优先检查行对象中的rec_texts字段
                if hasattr(line, 'rec_texts') and isinstance(line.rec_texts, list):
                    print(f"从行{line_idx}的rec_texts提取文本: {line.rec_texts[:5]}")
                    for text in line.rec_texts:
                        if text and text.strip():
                            ocr_result.append({
                                'text': text.strip(),
                                'confidence': 0.9,
                                'coordinates': []
                            })
                    continue
                
                # 检查行是否为字典且包含rec_texts
                if isinstance(line, dict) and 'rec_texts' in line and isinstance(line['rec_texts'], list):
                    print(f"从行{line_idx}的字典rec_texts提取文本: {line['rec_texts'][:5]}")
                    for text in line['rec_texts']:
                        if text and text.strip():
                            ocr_result.append({
                                'text': text.strip(),
                                'confidence': 0.9,
                                'coordinates': []
                            })
                    print(f"处理行{line_idx}的rec_texts后提取到{len(ocr_result)}个文本块")
                    continue
                
                # 处理可能的OCRResult对象
                parsed_line = line if isinstance(line, list) else line.data if hasattr(line, 'data') and isinstance(line.data, (list, str)) else line.text if hasattr(line, 'text') and isinstance(line.text, (list, str)) else []
                # 确保parsed_line是列表类型
                if isinstance(parsed_line, str):
                    parsed_line = [parsed_line]
                # 添加调试信息查看解析后的行结构
                print(f"解析行结构 (行{line_idx}): 类型={type(parsed_line)}, 长度={len(parsed_line) if isinstance(parsed_line, list) else '非列表'}, 内容={str(parsed_line)[:100]}")
                    
                if isinstance(parsed_line, list):
                    for word_idx, word_info in enumerate(parsed_line):
                        if isinstance(word_info, list) and len(word_info) >= 2:
                            coords, text_conf = word_info
                            if isinstance(text_conf, tuple) and len(text_conf) >= 2:
                                text, confidence = text_conf
                        elif hasattr(word_info, 'text') and hasattr(word_info, 'score'):
                            text = word_info.text
                            confidence = word_info.score
                            coords = word_info.coordinates if hasattr(word_info, 'coordinates') else []
                            # 确保文本和置信度有效
                            if isinstance(text, str) and text.strip() and isinstance(confidence, (int, float)):
                                ocr_result.append({
                                    'text': text,
                                    'confidence': confidence,
                                    'coordinates': coords
                                })
                        elif hasattr(word_info, 'text') and hasattr(word_info, 'confidence'):
                            # 处理直接包含text和confidence属性的OCRResult对象
                            text = word_info.text
                            confidence = word_info.confidence
                            coords = word_info.coordinates if hasattr(word_info, 'coordinates') else []
                            if isinstance(text, str) and text.strip() and isinstance(confidence, (int, float)):
                                ocr_result.append({
                                    'text': text,
                                    'confidence': confidence,
                                    'coordinates': coords
                                })
                            # 添加调试信息跟踪识别到的文本
                            if confidence < 0.5:
                                print(f"低置信度文本(置信度{confidence:.2f}): {text[:30]}...")
                        elif isinstance(word_info, str) and word_info.strip():
                            print(f"处理字符串类型word_info: {word_info[:50]}")
                            text = word_info.strip()
                            confidence = 0.8  # 默认置信度
                            coords = []
                            ocr_result.append({
                                'text': text,
                                'confidence': confidence,
                                'coordinates': coords
                            })
                        else:
                            print(f"非预期的word_info结构 (行{line_idx}, 词{word_idx}): {type(word_info)}, 内容: {str(word_info)[:50]}")
                else:
                    print(f"非预期的行结构 (行{line_idx}): {type(line)}")
                     
            print(f"OCR结果解析完成，提取到{len(ocr_result)}个文本块")
        except Exception as e:
            print(f"解析OCR结果出错: {str(e)}")
        
        # 删除临时预处理图像
        if os.path.exists(preprocessed_path):
            try:
                # os.remove(preprocessed_path)
                print(f"已删除临时预处理图像: {preprocessed_path}")
            except Exception as e:
                print(f"删除临时文件失败: {str(e)}")
        
        return ocr_result

    def _process_pdf_file(self, pdf_path):
        """处理PDF文件，将每一页转换为图像并进行OCR识别"""
        try:
            from pdf2image import convert_from_path
        except ImportError:
            print("缺少pdf2image依赖，请安装：pip install pdf2image")
            raise ImportError("需要pdf2image库来处理PDF文件")

        # 创建临时目录存储PDF转换的图像
        data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data')
        temp_dir = os.path.join(data_dir, 'pdf_temp')
        os.makedirs(temp_dir, exist_ok=True)

        try:
            # 将PDF转换为图像
            print(f"开始转换PDF文件: {pdf_path}")
            pages = convert_from_path(pdf_path)
            print(f"PDF转换完成，共{len(pages)}页")

            ocr_results = []
            for page_num, page in enumerate(pages, 1):
                # 保存为临时图像
                temp_img_path = os.path.join(temp_dir, f'page_{page_num}.jpg')
                page.save(temp_img_path, 'JPEG')
                print(f"已保存PDF页图像: {temp_img_path}")

                # 处理单页图像
                try:
                    page_result = self.process_single_image(temp_img_path)
                    ocr_results.extend(page_result)
                    print(f"完成第{page_num}页OCR识别，提取文本块: {len(page_result)}")
                except Exception as e:
                    print(f"处理第{page_num}页出错: {str(e)}")

            return ocr_results
        except Exception as e:
            print(f"PDF处理出错: {str(e)}")
            raise
        finally:
            # 清理临时目录
            if os.path.exists(temp_dir):
                for file in os.listdir(temp_dir):
                    os.remove(os.path.join(temp_dir, file))
                os.rmdir(temp_dir)
                print(f"已清理PDF临时目录: {temp_dir}")

    def batch_process(self, image_paths):
        """批量处理图像"""
        results = []
        for path in image_paths:
            try:
                result = self.process_single_image(path)
                results.append({
                    'file_path': path,
                    'success': True,
                    'data': result,
                    'structured_data': self.extract_structured_data(result)
                })
            except Exception as e:
                results.append({
                    'file_path': path,
                    'success': False,
                    'error': str(e)
                })
        return results
    
    def extract_structured_data(self, ocr_result):
        # 初始化结构化数据字典，确保所有字段都存在
        structured_data = {
            'invoice_number': '',
            'date': '',
            'amount': '',
            'buyer': '',
            'seller': ''
        }
    
        # 添加调试信息
        print(f"开始提取结构化数据，OCR文本块数量: {len(ocr_result)}")
        
        # 合并所有OCR文本以提高跨条目匹配能力
        full_text = '\n'.join([entry.get('text', '') for entry in ocr_result])
        
        # 添加调试信息
        print(f"合并后的OCR文本长度: {len(full_text)}字符")
        print(f"合并后的OCR文本前300字符: {full_text[:300]}...")
        if not full_text.strip():
            print("合并后的OCR文本为空，无法提取结构化数据")
            return structured_data
    
        # 定义正则表达式模式匹配发票关键信息
        patterns = {
            'invoice_number': re.compile(r'(?:发票|Invoice|票号|发票代码)\W*[:：]?\s*[\s\S]*?([A-Z0-9\-]{5,})', re.IGNORECASE),
            'date': re.compile(r'(?:日期|Date|开票日期)\W*[:：]?\s*[\s\S]*?(\d{4}[年\-\/.]?\s*\d{1,2}[月\-\/.]?\s*\d{1,2}|\d{1,2}[月\-\/.]?\s*\d{1,2}[日号\-\/.]?\s*\d{4}|\d{8})', re.IGNORECASE),
            'amount': re.compile(r'(?:金额|合计|总计|Amount|Total)\W*[:：]?\s*[\s\S]*?([\d,]+\.?\d{0,2})', re.IGNORECASE),
            'buyer': re.compile(r'(?:购买方|购方|买方|客户|Buyer|Customer)\W*[:：]?\s*[\s\S]*?([^\n]+?)', re.IGNORECASE),
            'seller': re.compile(r'(?:销售方|销方|卖方|公司|Seller|Company)\W*[:：]?\s*[\s\S]*?([^\n]+?)', re.IGNORECASE)
        }
    
        # 提取并填充发票信息
        for field, pattern in patterns.items():
            print(f"尝试匹配{field}，正则表达式: {pattern.pattern[:100]}...")
            match = pattern.search(full_text)
            if match and match.group(1):
                structured_data[field] = match.group(1).strip()
                print(f"成功匹配{field}: {structured_data[field]}")
            else:
                print(f"未匹配到{field}")
        
        # 确保返回非空字典
        print("结构化数据提取结果:", structured_data)
        return structured_data

# 单例模式确保OCR模型只初始化一次
ocr_processor = OCRProcessor()