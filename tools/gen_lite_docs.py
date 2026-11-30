# -*- coding: utf-8 -*-
r"""生成 lite 版 P001-P008 简化模板（docx），字段与网页交付物工作台一一对应
输出：OneDrive - HIKVISION B.V/HikWork/Projet/
"""
import os
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

OUT = r'C:\Users\dongqi.he\OneDrive - HIKVISION B.V\HikWork\Projet'
os.makedirs(OUT, exist_ok=True)

CN = '微软雅黑'

def set_font(run, size=10.5, bold=False, color=None):
    run.font.name = CN
    run._element.rPr.rFonts.set(qn('w:eastAsia'), CN)
    run.font.size = Pt(size)
    run.font.bold = bold
    if color: run.font.color.rgb = RGBColor(*color)

def para(doc, text, size=10.5, bold=False, color=None, space_after=4):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    set_font(p.add_run(text), size, bold, color)
    return p

def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear'); shd.set(qn('w:fill'), hexcolor)
    tcPr.append(shd)

def cell_text(cell, text, size=10, bold=False, color=None):
    cell.text = ''
    p = cell.paragraphs[0]
    set_font(p.add_run(text), size, bold, color)

def make(code, name, plain, when, owner, pitfall, fields, entries):
    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Cm(1.8); sec.bottom_margin = Cm(1.5)
        sec.left_margin = Cm(2.0); sec.right_margin = Cm(2.0)

    # 标题
    p = doc.add_paragraph()
    set_font(p.add_run(f'{code} · {name}'), 16, True, (15, 23, 42))
    para(doc, '简化版 · 与网页「P001–P008 交付物」工作台一一对应（必填带 *，没填网页不允许标记「已确认」）',
         9, False, (100, 116, 139), 10)

    # 项目信息（填一次，8 份共用）
    t = doc.add_table(rows=4, cols=4)
    t.style = 'Table Grid'
    info = [('项目名称', ''), ('项目编号', ''), ('客户 / 工厂', ''), ('项目阶段', ''),
            ('文档责任人', ''), ('状态', '□未开始 □草稿 □待确认 □已确认'),
            ('确认日期', ''), ('备注', '')]
    for i, (k, v) in enumerate(info):
        c1 = t.cell(i // 2, (i % 2) * 2)
        c2 = t.cell(i // 2, (i % 2) * 2 + 1)
        shade(c1, 'F1F5F9')
        cell_text(c1, k, 9.5, True)
        cell_text(c2, v, 9.5)
    para(doc, '项目信息填一次即可，8 份文档保持一致。', 8.5, False, (148, 163, 184), 8)

    # 白话说明
    para(doc, f'这是什么：{plain}', 10.5, True, (30, 64, 175), 2)
    para(doc, f'什么时候做：{when}    谁负责：{owner}', 9.5, False, (71, 85, 105), 2)
    if pitfall:
        para(doc, f'⚠ 最容易出问题：{pitfall}', 9.5, True, (180, 83, 9), 8)

    # 核心字段
    if fields:
        para(doc, '一、核心信息（必填带 *）', 11, True, (15, 23, 42), 4)
        t = doc.add_table(rows=len(fields), cols=2)
        t.style = 'Table Grid'
        for i, f in enumerate(fields):
            c1, c2 = t.cell(i, 0), t.cell(i, 1)
            shade(c1, 'F8FAFC')
            req = ' *' if f.get('required') else ''
            cell_text(c1, f['label'] + req, 9.5, True)
            if f['type'] == 'check':
                cell_text(c2, '□ 是 / 否', 10)
            else:
                cell_text(c2, '', 10)
            if f.get('hint'):
                p = c2.add_paragraph()
                set_font(p.add_run(f'提示：{f["hint"]}'), 8, False, (148, 163, 184))
        para(doc, '', 6)

    # 明细
    if entries:
        para(doc, '二、明细记录（逐条加，网页里可无限添加）', 11, True, (15, 23, 42), 4)
        for cat in entries:
            para(doc, cat['label'], 10, True, (30, 64, 175), 2)
            cols = cat['fields']
            t = doc.add_table(rows=4, cols=len(cols))
            t.style = 'Table Grid'
            for j, f in enumerate(cols):
                shade(t.cell(0, j), 'F1F5F9')
                cell_text(t.cell(0, j), f['l'], 9, True)
            para(doc, '', 6)

    # 页脚说明
    para(doc, '—— 填完本页后，把带 * 的内容同步到网页「项目 → 该项目 → P001–P008 交付物」对应卡片即可。——',
         8.5, False, (148, 163, 184), 0)
    doc.save(os.path.join(OUT, f'{code}_{name}_简化版.docx'))
    print('ok', code, name)

FIELDS = {
 'P001': dict(plain='开工前把「客户到底要什么」写清楚，避免做到一半发现理解错了。',
   when='客户还没定方案、准备报价前', owner='售前',
   pitfall='「是否有非基线定制」最容易被跳过，却是后期工期失控的最大来源',
   fields=[('是否存在非基线定制（改标准产品）','check',True,'有就说有，不确定也要写「待确认」——工期失控的头号来源'),
           ('非基线定制的具体内容','textarea',True,'没有就填「无」。有就写清改什么、谁改、大约多久'),
           ('设备与载具（车/桩/货架 型号×数量）','textarea',True,'例：LMR MR-Q7 ×3、充电桩 ×2、Trolley 1500×1400×1882 450kg ×3'),
           ('业务流与节拍（谁触发、走到哪、多久一次）','textarea',False,'例：产线 A/B 货架用完 → PDA 扫码 → 送 C/D 交换区，约 120m，每小时 12 次')],
   entries=[]),
 'P002': dict(plain='把方案在内部先跑通一遍，证明这套逻辑真能跑，再带去客户现场。',
   when='方案定了、出差前，在内部场地测完', owner='技术工程师', pitfall=None,
   fields=[('方案逻辑（动作顺序、等待/释放条件）','textarea',True,'写清一串动作：谁先动、等什么、什么时候放行'),
           ('异常处理（无车/无货架/占位/超时怎么办）','textarea',True,'每种异常一行，写清系统怎么反应、要不要人工介入'),
           ('验证证据（截图/日志/视频 链接或路径）','text',True,'放云盘路径或链接即可，别贴大图'),
           ('测试已通过','check',True,'')],
   entries=[]),
 'P003': dict(plain='和客户把「做到哪一步为止」签死。写清不做什么，比写清做什么更能防扯皮。',
   when='出差前，和客户（或集成商）当面/邮件确认', owner='PM',
   pitfall='写明「不含什么」比写明「含什么」更能防纠纷',
   fields=[('这次做哪些（范围与双方责任）','textarea',True,'一条一件事，用「谁负责」开头'),
           ('明确不包含哪些（必答）','textarea',True,'没有就填「无」。常见：网络布线、PLC 侧改造、产线设备改造、额外工位'),
           ('验收标准（怎么算做完）','textarea',True,'要可量化：每小时多少趟、成功率多少、允许人工介入几次'),
           ('客户已书面确认（邮件/签字）','check',True,'')],
   entries=[]),
 'P004': dict(plain='项目的「户口本」：有哪些车、什么版本、网络怎么配、坏了找谁。',
   when='从进场第一天开始建，一直更新到项目结束', owner='PM', pitfall=None,
   fields=[('补充说明（选填）','textarea',False,'台账 / 版本 / 网络 / 联系人在下面明细里记')],
   entries=[dict(label='设备台账', fields=[dict(l='型号'),dict(l='SN/车号'),dict(l='MAC'),dict(l='嵌入式版本')]),
            dict(label='版本与升级', fields=[dict(l='时间'),dict(l='升级包/版本'),dict(l='升级原因*'),dict(l='执行人')]),
            dict(label='网络与访问', fields=[dict(l='服务器 IP'),dict(l='RCS 地址'),dict(l='WiFi'),dict(l='空闲 IP 段')]),
            dict(label='备份与联系人', fields=[dict(l='备份项'),dict(l='存放位置'),dict(l='联系人')])]),
 'P005': dict(plain='每天收工前 10 分钟写一版：今天干了啥、明天干啥、卡在哪。',
   when='每天离场前 —— 不是每周补，当天不写第二天就忘', owner='技术工程师',
   pitfall='是「每天离场前」，不是「每周补」——当天不写，记忆就模糊',
   fields=[('今日总体情况（选填，细节在下面按天记）','textarea',False,'')],
   entries=[dict(label='每日记录', fields=[dict(l='日期'),dict(l='今日完成'),dict(l='明日计划'),dict(l='阻塞/需支持')])]),
 'P006': dict(plain='现场出的每个问题、客户提的每个新需求，都记一条，带责任人和截止时间。',
   when='问题出现的那一刻、客户提新需求的那一刻', owner='技术 + PM', pitfall=None,
   fields=[('总体说明（选填）','textarea',False,'')],
   entries=[dict(label='问题', fields=[dict(l='问题描述'),dict(l='证据/截图'),dict(l='责任人'),dict(l='截止时间'),dict(l='状态')]),
            dict(label='变更', fields=[dict(l='变更内容'),dict(l='工期/费用影响'),dict(l='客户确认'),dict(l='责任人')])]),
 'P007': dict(plain='把现场调到能跑的那些设置记下来：储位叫什么、任务模板怎么配、PDA 怎么扫。',
   when='配置完成或每次改动后', owner='技术工程师',
   pitfall='这类配置最容易在交接时丢失——只存在于某一台机器里',
   fields=[('补充说明（选填）','textarea',False,'')],
   entries=[dict(label='储位与区域', fields=[dict(l='区域'),dict(l='储位编号'),dict(l='support 值'),dict(l='说明')]),
            dict(label='任务模板', fields=[dict(l='模板名'),dict(l='对应程序'),dict(l='使用场景'),dict(l='参数说明')]),
            dict(label='PDA 扫码规则', fields=[dict(l='操作步骤'),dict(l='扫码内容'),dict(l='解析规则')]),
            dict(label='二维码规则', fields=[dict(l='位置参数'),dict(l='编码值'),dict(l='类型码'),dict(l='含义')])]),
 'P008': dict(plain='给客户操作员看的说明书：怎么正常用、出异常怎么办、哪些绝对不许做。',
   when='项目验收前、交付培训时', owner='PM', pitfall=None,
   fields=[('正常怎么用（3–5 步）','textarea',True,'从操作员视角写，一步一个动作'),
           ('出异常怎么办（现象 → 处理 → 升级）','textarea',True,'常见 3–5 种：报警、任务不动、取放失败'),
           ('绝对不能做的（安全红线）','textarea',True,'例：不许进运行区、不许手推车、不许改配置'),
           ('已培训客户并签收','check',True,'')],
   entries=[]),
}
NAMES = {'P001':'内部技术协议','P002':'项目测试报告','P003':'外部技术协议','P004':'项目维护档案',
         'P005':'现场实施日报','P006':'问题与变更清单','P007':'现场配置记录','P008':'客户使用与异常处理指南'}

for code in ['P001','P002','P003','P004','P005','P006','P007','P008']:
    d = FIELDS[code]
    make(code, NAMES[code], d['plain'], d['when'], d['owner'], d['pitfall'],
         [dict(label=l, type=t, required=r, hint=h) for l, t, r, h in d['fields']],
         d['entries'])

# 00 使用说明
doc = Document()
for sec in doc.sections:
    sec.top_margin = Cm(2); sec.bottom_margin = Cm(2)
para(doc, 'P001–P008 简化版模板 · 使用说明', 16, True, (15, 23, 42), 8)
para(doc, '1. 这套模板是网页「P001–P008 交付物」工作台的离线版：字段、必填项完全一致，现场没网/没电脑时打印或离线编辑，回来后把值填进网页即可。', 10.5)
para(doc, '2. 项目信息（项目名称/编号/客户/阶段/责任人）8 份文档只填一次，保持一致。', 10.5)
para(doc, '3. 带 * 的是必填项：网页上必填没填，「已确认」按钮会直接拦住并告诉你缺哪几项。', 10.5)
para(doc, '4. 原来 8 份模板约 83 张表、530 个填写格；简化后每份只留 3–4 个核心字段 + 明细表。重复的内容（项目基本信息、版本记录、问题清单）各只存一处。', 10.5)
para(doc, '5. 明细记录（P004 台账 / P005 日报 / P006 问题 / P007 配置）在网页里可以逐条添加，本模板里每类给了 3 行空行示意。', 10.5)
para(doc, '6. 三处最易失守点（P001 非基线定制 / P003 不包含范围 / P005 当天提交）保留了强制校验，别跳过。', 10.5)
para(doc, '7. 敏感信息（车机/服务器密码）不要写进网页，只留在离线维护表里。', 10.5, True, (180, 83, 9))
doc.save(os.path.join(OUT, '00_简化版使用说明.docx'))
print('ok 00 使用说明')
print('ALL DONE ->', OUT)
