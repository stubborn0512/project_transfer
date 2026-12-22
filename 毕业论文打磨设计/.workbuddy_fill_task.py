# -*- coding: utf-8 -*-
"""基于模板填充任务书，保留模板全部格式。"""
import shutil
from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

SRC = "G:/ZB计科257-22-徐果/毕业设计/毕业设计（论文）相关模板/毕业设计（论文）相关模板/2.郑州经贸学院本科毕业设计（论文）任务书.docx"
DST = "G:/ZB计科257-22-徐果/毕业设计/已完成/2.郑州经贸学院本科毕业设计（论文）任务书.docx"
shutil.copy(SRC, DST)

doc = Document(DST)
t = doc.tables[0]

def set_cell_text(cell, text, align=None, size=None, bold=None, font=None, indent=False):
    """清空单元格并写入文本，尽量复用模板已有 run 的格式。"""
    # 取第一个段落作为模板样式
    p0 = cell.paragraphs[0]
    # 记录模板 run 的字体属性
    tmpl = None
    for r in p0.runs:
        if r.text.strip():
            tmpl = r
            break
    # 删除所有段落
    for p in list(cell.paragraphs):
        p._element.getparent().remove(p._element)
    p = cell.add_paragraph()
    if align is not None:
        p.alignment = align
    if indent:
        p.paragraph_format.first_line_indent = Pt(size*2 if size else 21)
    run = p.add_run(text)
    # 继承模板字体
    name = font or (tmpl.font.name if tmpl else None)
    sz = size or (tmpl.font.size.pt if tmpl and tmpl.font.size else 10.5)
    run.font.size = Pt(sz)
    run.font.name = name
    run.font.bold = bold if bold is not None else (tmpl.font.bold if tmpl else None)
    if name:
        rPr = run._element.get_or_add_rPr()
        rFonts = rPr.find(qn('w:rFonts'))
        if rFonts is None:
            from docx.oxml import OxmlElement
            rFonts = OxmlElement('w:rFonts')
            rPr.append(rFonts)
        rFonts.set(qn('w:eastAsia'), name)
    # 行距1.5倍
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    return p

def append_lines(cell, lines, size=10.5, font='宋体', indent=True, align=None):
    """在单元格已有内容基础上，逐段追加文本。"""
    for i, line in enumerate(lines):
        p = cell.add_paragraph()
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        if indent:
            p.paragraph_format.first_line_indent = Pt(size*2)
        if align is not None:
            p.alignment = align
        run = p.add_run(line)
        run.font.size = Pt(size)
        run.font.name = font
        rPr = run._element.get_or_add_rPr()
        from docx.oxml import OxmlElement
        rFonts = rPr.find(qn('w:rFonts'))
        if rFonts is None:
            rFonts = OxmlElement('w:rFonts')
            rPr.append(rFonts)
        rFonts.set(qn('w:eastAsia'), font)
    return

# ===== 基本信息行 =====
# R0 col1: 题目（居中）
set_cell_text(t.rows[0].cells[1], '基于uni-app的家庭生活助手系统设计实现', align=WD_ALIGN_PARAGRAPH.CENTER)
# R1: 姓名/学院/专业班级/学号
set_cell_text(t.rows[1].cells[1], '徐果')
set_cell_text(t.rows[1].cells[4], '大数据与人工智能学院')
set_cell_text(t.rows[1].cells[8], '计算机科学与技术\nZB计科257班')
set_cell_text(t.rows[1].cells[10], '20252090120722')

# ===== 设计任务 R2 col1 =====
cell = t.rows[2].cells[1]
# 删除原有占位段落（保留第一个作为内容起点）
first = cell.paragraphs[0]
# 清空所有段落
for p in list(cell.paragraphs):
    p._element.getparent().remove(p._element)
tasks = [
    '1. 了解课题研究背景、现状和所用到的技术；',
    '2. 完成系统总体设计方案；',
    '3. 数据库的设计和实现；',
    '4. 完成系统功能设计，主要功能包括：家庭物品管理、日常待办管理、生活提醒、历史记录查询、数据统计、用户信息管理、物品分类管理、系统数据管理、基础信息维护及接入DeepSeek API的智能问答与智能录入等；',
    '5. 完成系统程序的开发与测试；',
    '6. 完成毕业论文的撰写。',
]
for i, line in enumerate(tasks):
    p = cell.add_paragraph()
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.first_line_indent = Pt(21)
    run = p.add_run(line)
    run.font.size = Pt(10.5)
    run.font.name = '宋体'
    rPr = run._element.get_or_add_rPr()
    from docx.oxml import OxmlElement
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = OxmlElement('w:rFonts'); rPr.append(rFonts)
    rFonts.set(qn('w:eastAsia'), '宋体')

# ===== 进度安排 R4-R8 =====
times = ['251009—251115', '251116—251215', '251216—260330', '260331—260420', '260421—260523']
for ri, tm in zip(range(4,9), times):
    set_cell_text(t.rows[ri].cells[5], tm, align=WD_ALIGN_PARAGRAPH.CENTER)

# 主要任务微调（R4 选题去掉"开题、定题"，贴合实际）
set_cell_text(t.rows[4].cells[7], '毕业设计（论文）师生见面会、选题、审题、定题。')
set_cell_text(t.rows[5].cells[7], '填写并提交选题审批表、任务书、开题报告等毕业设计前期文件，参加开题答辩。')
set_cell_text(t.rows[6].cells[7], '完成系统开发与测试，编制论文大纲，形成论文初稿，参加中期检查。')
set_cell_text(t.rows[7].cells[7], '联系导师进行论文修改，完成系统定稿与论文定稿打印。')
set_cell_text(t.rows[8].cells[7], '静心思考，精心准备，积极参加毕业设计（论文）答辩。')

# ===== 参考文献 R9 col1 =====
cell = t.rows[9].cells[1]
for p in list(cell.paragraphs):
    p._element.getparent().remove(p._element)
refs = [
    '[1] 高霞. 基于uni-app+Express的亲子系统的设计与实现[J]. 电脑与信息技术, 2023, 31(2): 49-52,58.',
    '[2] 李金忠, 胡志明, 陈建钢, 等. 基于SpringBoot和Uni-App框架的自习室平台的设计与实现[J]. 河北水利电力学院学报, 2024, 34(2): 77-82.',
    '[3] 丁玲, 戚伟. Uni-APP移动应用开发技术分析[J]. 电子技术与软件工程, 2023(3): 41-44.',
    '[4] 张玮, 廖若飞. 基于uni-App的小程序开发技术路线及系统研究[J]. 无线互联科技, 2024, 21(22): 41-44.',
    '[5] 章靓, 程欣玲, 江川, 等. 基于uni-app的慢病管理系统设计与开发[J]. 中国现代应用药学, 2026, 43(13): 2303-2310.',
    '[6] 张强, 高颖, 任豆豆, 等. 融合DeepSeek-R1和RAG技术的先秦文化元典智能问答研究[J]. 现代情报, 2025, 46(1): 173-186.',
    '[7] Zhang Q, Yang S, Ren R. Research on Uni-app Based Cross-platform Digital Textbook System[C]//Proceedings of the 3rd International Conference on Computer Science and Software Engineering (CSSE 2020). New York: ACM, 2020: 1-5.',
]
for line in refs:
    p = cell.add_paragraph()
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    run = p.add_run(line)
    run.font.size = Pt(10.5)
    run.font.name = 'Times New Roman'
    rPr = run._element.get_or_add_rPr()
    from docx.oxml import OxmlElement
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = OxmlElement('w:rFonts'); rPr.append(rFonts)
    rFonts.set(qn('w:eastAsia'), '宋体')

doc.save(DST)
print('任务书已生成:', DST)
