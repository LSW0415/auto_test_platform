import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk, ImageDraw, ImageFont
import pandas as pd
import os

class ReportPreview(object):
    def __init__(self):
        self.report_image = None # 存储图片对象的引用，防止被垃圾回收

    def excel_to_image(self, excel_path):
        """将Excel第一个工作表转换为图片并返回图片路径"""
        try:
            # 读取Excel内容
            df = pd.read_excel(excel_path, sheet_name=0, header=None)
            rows, cols = df.shape
            
            # 设置单元格大小和图片边距
            cell_width, cell_height = 120, 30
            margin = 20
            
            # 创建图片
            img_width = cols * cell_width + margin
            img_height = rows * cell_height + margin
            img = Image.new('RGB', (img_width, img_height), color='white')
            draw = ImageDraw.Draw(img)
            
            # 加载字体
            try:
                font = ImageFont.truetype("simhei.ttf", 12)  # 使用支持中文的字体
            except:
                font = ImageFont.load_default()
            
            # 绘制表头背景
            for j in range(cols):
                draw.rectangle(
                    [margin//2 + j*cell_width, margin//2, 
                     margin//2 + (j+1)*cell_width, margin//2 + cell_height],
                    fill="#f0f0f0"
                )
            
            # 绘制单元格和内容
            for i in range(rows):
                for j in range(cols):
                    x1 = margin//2 + j*cell_width
                    y1 = margin//2 + i*cell_height
                    x2 = x1 + cell_width
                    y2 = y1 + cell_height
                    
                    # 绘制边框
                    draw.rectangle([x1, y1, x2, y2], outline="black")
                    
                    # 绘制内容
                    value = df.iloc[i, j]
                    if pd.notna(value):
                        text = str(value)
                        bbox = draw.textbbox((0, 0), text, font=font)
                        text_x = x1 + (cell_width - (bbox[2]-bbox[0])) // 2
                        text_y = y1 + (cell_height - (bbox[3]-bbox[1])) // 2
                        draw.text((text_x, text_y), text, font=font, fill="black")
            
            # 保存临时图片  图片路径需要修改
            temp_path = "temp_excel_preview.png"
            img.save(temp_path)
            return temp_path
            
        except Exception as e:
            print(f"Excel转图片失败: {str(e)}")
            return None
  

    def show_excel_as_image(self, area,excel_path,excel_name):
        """将Excel生成的图片显示在预览区域，带滚动条支持"""
        # 清除现有内容
        for widget in area.winfo_children():
            widget.destroy()
        log_path = os.path.join(excel_path, excel_name)
        # 生成Excel图片
        img_path = self.excel_to_image(log_path)
        if not img_path:
            # 显示错误信息
            error_label = ttk.Label(
                area, 
                text="无法生成Excel预览，请检查文件是否存在",
                foreground="red",
                padding=10
            )
            error_label.pack(fill=tk.BOTH, expand=True)
            return
        
        try:
            # 打开图片
            img = Image.open(img_path)
            
            # 转换为Tkinter可用格式
            self.report_image = ImageTk.PhotoImage(img)
            
            # 创建画布用于放置图片和滚动条
            canvas = tk.Canvas(area)
            
            # 创建滚动条
            vscroll = ttk.Scrollbar(area, orient=tk.VERTICAL, command=canvas.yview)
            hscroll = ttk.Scrollbar(area, orient=tk.HORIZONTAL, command=canvas.xview)
            canvas.configure(yscrollcommand=vscroll.set, xscrollcommand=hscroll.set)
            
            # 布局滚动条和画布
            vscroll.pack(side=tk.RIGHT, fill=tk.Y)
            hscroll.pack(side=tk.BOTTOM, fill=tk.X)
            canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            
            # 在画布上放置图片
            img_id = canvas.create_image(0, 0, image=self.report_image, anchor=tk.NW)
            
            # 配置滚动区域
            def configure_scroll_region(event):
                canvas.configure(scrollregion=canvas.bbox("all"))
            
            # 当图片或画布大小变化时更新滚动区域
            canvas.bind("<Configure>", configure_scroll_region)
            
            # 支持鼠标滚轮缩放（可选功能）
            def on_mouse_wheel(event):
                if event.delta > 0:
                    canvas.yview_scroll(-1, "units")
                else:
                    canvas.yview_scroll(1, "units")
            
            canvas.bind_all("<MouseWheel>", on_mouse_wheel)  # Windows系统
            canvas.bind_all("<Button-4>", lambda e: canvas.yview_scroll(-1, "units"))  # Linux系统
            canvas.bind_all("<Button-5>", lambda e: canvas.yview_scroll(1, "units"))   # Linux系统
            
        except Exception as e:
            print(f"显示图片失败: {str(e)}")
            error_label = ttk.Label(
                area, 
                text="无法显示预览图片",
                foreground="red",
                padding=10
            )
            error_label.pack(fill=tk.BOTH, expand=True)    