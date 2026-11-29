// ============================================================
// P001–P008 项目交付物工作台（简化版 V2）
// 对应《HIKROBOT 项目交付与出差标准业务流程》V1.2
//
// 简化依据：对照斯洛文尼亚 P001–P008 真实模板实测
//   · 8 份文档共 ~83 张表格、~530 个填写格 —— 网页 1:1 还原没人会填
//   · 项目基本信息在 5 份文档重复、版本记录 5 处、问题清单 3 处、接口 3 处
//   → 消除重复：项目信息填一次（从 Notion 项目带出）、版本记录自动生成、
//     问题/接口/配置只存一处多处引用
//
// 保留原则（流程 PPT 原话：目标不是增加文档，而是控制项目风险）：
//   · 每份文档只留 3–4 个核心字段，其余折叠
//   · 三处最易失守点保留强制校验：P001 非基线定制 / P003 不包含范围 / P005 当天提交
// ============================================================
import {useEffect, useMemo, useState} from 'react';
import {supabase} from './supabase';

export type DeliverableCode = 'P001'|'P002'|'P003'|'P004'|'P005'|'P006'|'P007'|'P008';

export type Field = {
  key: string;
  label: string;
  type: 'text'|'textarea'|'check';
  required?: boolean;   // 必填，空则不允许标记「已确认」
  hint?: string;        // 输入框下的白话提示
};

export type DeliverableMeta = {
  code: DeliverableCode;
  name: string;
  plain: string;        // 一句话白话：这是什么、干什么用
  stage: 1|2|3|4;
  owner: string;        // RACI 中的 A
  timing: string;       // 阶段短语（入场前/内部测试/…）
  when: string;         // 白话时机
  fields: Field[];      // 只留核心字段
  pitfall?: string;     // 仅三处最易失守点有
  gateCheck?: string;   // 这道门禁依赖的必答字段 key
};

// ---- 元数据：八份文件的定义（已按真实模板简化）----
export const DELIVERABLES: DeliverableMeta[] = [
  {
    code:'P001', name:'内部技术协议', stage:1, owner:'售前', timing:'入场前',
    plain:'开工前把「客户到底要什么」写清楚，避免做到一半发现理解错了。',
    when:'客户还没定方案、准备报价前',
    pitfall:'「是否有非基线定制」最容易被跳过，却是后期工期失控的最大来源',
    gateCheck:'non_baseline_detail',
    fields:[
      {key:'non_baseline', label:'是否存在非基线定制（改标准产品）', type:'check', required:true,
       hint:'有就说有，不确定也要写「待确认」。这一项是工期失控的头号来源'},
      {key:'non_baseline_detail', label:'非基线定制的具体内容', type:'textarea', required:true,
       hint:'没有就填「无」。有就写清改什么、谁改、大约多久'},
      {key:'devices', label:'设备与载具（车/桩/货架 型号×数量）', type:'textarea', required:true,
       hint:'例：LMR MR-Q7 ×3、充电桩 ×2、Trolley 1500×1400×1882 450kg ×3'},
      {key:'flow', label:'业务流与节拍（谁触发、走到哪、多久一次）', type:'textarea',
       hint:'例：产线 A/B 货架用完 → PDA 扫码 → 送到 C/D 交换区，约 120m，每小时 12 次'},
    ],
  },
  {
    code:'P002', name:'项目测试报告', stage:2, owner:'技术工程师', timing:'内部测试',
    plain:'把方案在内部先跑通一遍，证明这套逻辑真能跑，再带去客户现场。',
    when:'方案定了、出差前，在内部场地测完',
    fields:[
      {key:'logic', label:'方案逻辑（动作顺序、等待/释放条件）', type:'textarea', required:true,
       hint:'写清一串动作：谁先动、等什么、什么时候放行'},
      {key:'exception', label:'异常处理（无车/无货架/占位/超时怎么办）', type:'textarea', required:true,
       hint:'每种异常一行，写清系统怎么反应、要不要人工介入'},
      {key:'evidence', label:'验证证据（截图/日志/视频 链接或路径）', type:'text', required:true,
       hint:'放云盘路径或链接即可，别贴大图'},
      {key:'passed', label:'测试已通过', type:'check', required:true},
    ],
  },
  {
    code:'P003', name:'外部技术协议', stage:3, owner:'PM', timing:'范围冻结',
    plain:'和客户把「做到哪一步为止」签死。写清不做什么，比写清做什么更能防扯皮。',
    when:'出差前，和客户（或集成商）当面/邮件确认',
    pitfall:'写明「不含什么」比写明「含什么」更能防纠纷',
    gateCheck:'excluded',
    fields:[
      {key:'scope', label:'这次做哪些（范围与双方责任）', type:'textarea', required:true,
       hint:'一条一件事，用「谁负责」开头'},
      {key:'excluded', label:'明确不包含哪些（必答）', type:'textarea', required:true,
       hint:'没有就填「无」。常见：网络布线、PLC 侧改造、产线设备改造、额外工位'},
      {key:'acceptance', label:'验收标准（怎么算做完）', type:'textarea', required:true,
       hint:'要可量化：每小时多少趟、成功率多少、允许人工介入几次'},
      {key:'customer_confirmed', label:'客户已书面确认（邮件/签字）', type:'check', required:true},
    ],
  },
  {
    code:'P004', name:'项目维护档案', stage:3, owner:'PM', timing:'持续维护',
    plain:'项目的「户口本」：有哪些车、什么版本、网络怎么配、坏了找谁。',
    when:'从进场第一天开始建，一直更新到项目结束',
    fields:[
      {key:'note', label:'补充说明（选填）', type:'textarea',
       hint:'设备台账、版本升级、网络访问、备份联系人都在下面「明细记录」里加'},
    ],
  },
  {
    code:'P005', name:'现场实施日报', stage:4, owner:'技术工程师', timing:'每天离场前',
    plain:'每天收工前 10 分钟写一版，写今天干了啥、明天干啥、卡在哪。',
    when:'每天离场前 —— 不是每周补，当天不写第二天就忘',
    pitfall:'是「每天离场前」，不是「每周补」——当天不写，第二天记忆就模糊',
    fields:[
      {key:'note', label:'今日总体情况（选填，细节在下面按天记录）', type:'textarea'},
    ],
  },
  {
    code:'P006', name:'问题与变更清单', stage:4, owner:'技术 + PM', timing:'问题发生时',
    plain:'现场出的每个问题、客户提的每个新需求，都记一条，带责任人和截止时间。',
    when:'问题出现的那一刻、客户提新需求的那一刻',
    fields:[
      {key:'note', label:'总体说明（选填）', type:'textarea',
       hint:'具体问题和变更在下面「明细记录」里逐条加'},
    ],
  },
  {
    code:'P007', name:'现场配置记录', stage:4, owner:'技术工程师', timing:'配置变更后',
    plain:'把现场调到能跑的那些设置记下来：储位叫什么、任务模板怎么配、PDA 怎么扫。',
    when:'配置完成或每次改动后',
    pitfall:'这类配置最容易在交接时丢失——只存在于某一台机器里',
    fields:[
      {key:'note', label:'补充说明（选填）', type:'textarea',
       hint:'储位区域、任务模板、PDA/二维码规则都在下面「明细记录」里加'},
    ],
  },
  {
    code:'P008', name:'客户使用与异常处理指南', stage:4, owner:'PM', timing:'离场/投运前',
    plain:'给客户操作员看的说明书：怎么正常用、出异常怎么办、哪些绝对不许做。',
    when:'项目验收前、交付培训时',
    fields:[
      {key:'usage', label:'正常怎么用（3–5 步）', type:'textarea', required:true,
       hint:'从操作员视角写，一步一个动作'},
      {key:'exception', label:'出异常怎么办（现象 → 处理 → 升级）', type:'textarea', required:true,
       hint:'常见 3–5 种：报警、任务不动、取放失败'},
      {key:'forbidden', label:'绝对不能做的（安全红线）', type:'textarea', required:true,
       hint:'例：不许进运行区、不许手推车、不许改配置'},
      {key:'handed_over', label:'已培训客户并签收', type:'check', required:true},
    ],
  },
];

export const STAGES = [
  {n:1, name:'需求确认', codes:['P001' as DeliverableCode], owner:'售前'},
  {n:2, name:'方案验证', codes:['P002' as DeliverableCode], owner:'技术'},
  {n:3, name:'范围冻结与建档', codes:['P003' as DeliverableCode, 'P004' as DeliverableCode], owner:'PM'},
  {n:4, name:'现场实施与交付', codes:['P005' as DeliverableCode, 'P006' as DeliverableCode, 'P007' as DeliverableCode, 'P008' as DeliverableCode], owner:'技术 / PM'},
];

export type DeliverableRow = {
  id: string; notion_project_id: string; code: DeliverableCode;
  status: string; owner: string|null; content: Record<string, unknown>;
  evidence: unknown[]; confirmed_at: string|null;
};

export type EntryRow = {
  id: string; notion_project_id: string; code: string;
  category: string; payload: Record<string, unknown>; sort_order: number;
};

// ---- 必填校验：返回缺失的字段标签 ----
export function missingRequired(meta: DeliverableMeta, content: Record<string, unknown>): string[] {
  const out: string[] = [];
  for (const f of meta.fields) {
    if (!f.required) continue;
    const v = content[f.key];
    const empty = f.type === 'check' ? v !== true
      : !String(v ?? '').trim();
    if (empty) out.push(f.label);
  }
  return out;
}

// ---- 下一步建议：告诉用户"现在该做哪一份" ----
export type NextAction = { code: DeliverableCode; name: string; why: string };
export function nextAction(rows: DeliverableRow[]): NextAction | null {
  const st = (c: DeliverableCode) => rows.find(r => r.code === c)?.status ?? '未开始';
  const done = (c: DeliverableCode) => st(c) === '已确认';
  const meta = (c: DeliverableCode) => DELIVERABLES.find(d => d.code === c)!;

  // 按流程顺序找第一份没确认的
  const order: DeliverableCode[] = ['P001','P002','P003','P004','P005','P007','P008'];
  for (const c of order) {
    if (done(c)) continue;
    const why = st(c) === '未开始'
      ? `还没开始（当前「未开始」）`
      : `当前「${st(c)}」，还没确认`;
    return {code:c, name:meta(c).name, why};
  }
  if (!done('P006')) return {code:'P006', name:meta('P006').name, why:'问题清单需要持续维护'};
  return null;
}

// ---- GATE 计算（纯函数，便于验证逻辑）----
export type GateState = {gate:number; state:'pass'|'partial'|'fail'; label:string; reason:string};

export function computeGates(rows: DeliverableRow[]): GateState[] {
  const st = (c: DeliverableCode) => rows.find(r => r.code === c)?.status ?? '未开始';
  const done = (c: DeliverableCode) => st(c) === '已确认';

  const g1: GateState = done('P001')
    ? {gate:1, state:'pass', label:'可以开始内部测试', reason:'P001 内部技术协议已确认'}
    : {gate:1, state:'fail', label:'还不能开始内部测试', reason:`P001 当前「${st('P001')}」，需退回售前补充`};

  const p2 = done('P002'), p3 = done('P003');
  const g2: GateState = (p2 && p3)
    ? {gate:2, state:'pass', label:'可以安排出差 / 进客户现场', reason:'P002 已通过 且 P003 范围已确认'}
    : {gate:2, state:'partial', label:'PM 判断是否风险入场', reason:`P002「${st('P002')}」· P003「${st('P003')}」，按流程由 PM 判断风险`};

  const tail: DeliverableCode[] = ['P005','P006','P007'];
  const missing = tail.filter(c => !done(c));
  const p8 = done('P008');
  const g3: GateState = (missing.length === 0 && p8)
    ? {gate:3, state:'pass', label:'项目可正式关闭', reason:'P005–P007 完整 且 P008 已移交'}
    : {gate:3, state:'fail', label:'暂不可关闭', reason:`缺 ${[...missing, ...(p8?[]:['P008' as DeliverableCode])].join('、')}`};

  return [g1, g2, g3];
}

export function currentStage(rows: DeliverableRow[]): 1|2|3|4 {
  const st = (c: DeliverableCode) => rows.find(r => r.code === c)?.status ?? '未开始';
  if (st('P005') !== '未开始' || st('P007') !== '未开始') return 4;
  if (st('P003') !== '未开始' || st('P004') !== '未开始') return 3;
  if (st('P002') !== '未开始') return 2;
  return 1;
}
