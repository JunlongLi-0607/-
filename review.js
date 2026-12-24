function reviewNode(tag,text,cls){const n=document.createElement(tag);if(text!=null)n.textContent=text;if(cls)n.className=cls;return n;}
function reviewTable(parent, entries){const t=reviewNode('table',null,'review-table');for(const [label,value] of entries){const tr=reviewNode('tr');tr.append(reviewNode('th',label),reviewNode('td',value??'暂未提供'));t.append(tr);}parent.append(t);}
function renderReview(c,index=0){
 const root=$('review-content');root.replaceChildren();const m=c.metadata||{},v=c.verification||{},r=c.rows[index]||c.rows[0];
 const labels={match:'指标匹配',confirm:'需要确认',mismatch:'指标不匹配',unknown:'暂无法验证',correct:'单位正确',inconsistent:'单位不一致'};
 function section(title,status){const s=reviewNode('section',null,'review-section'),head=reviewNode('div',null,'review-head');head.append(reviewNode('h3',title));if(status)head.append(reviewNode('span',labels[status.status]||labels.unknown,'review-badge '+(status.status||'unknown')));s.append(head);root.append(s);return s;}
 const a=section('指标核对',v.indicator||{status:'unknown'});
 reviewTable(a,[['指标名称',m.name],['原始指标名称',m.original_name],['指标编码',c.indicator],['统计口径',m.definition],['地理范围',m.geography],['时间范围',c.range?`${c.range.start}—${c.range.end}`:(c.rows.length?`${c.rows[0].year}—${c.rows.at(-1).year}年`:null)],['数据来源',[m.provider,m.dataset].filter(Boolean).join(' · ')||null]]);
 a.append(reviewNode('p',v.indicator?.reason||'缺少核对依据。','hint'));
 const b=section('AI 指标选择依据');b.append(reviewNode('div',v.rationale||'未提供可验证的选择依据。','review-rationale'));
 const u=section('单位核对',v.unit||{status:'unknown'}),same=c.divisor===1;
 reviewTable(u,[['原始数据单位',m.original_unit],['图表展示单位',c.display_unit],['单位换算方式',same?'无需换算，使用原始单位':`原始数值 ÷ ${c.divisor.toLocaleString()}`],['换算目的',same?'保留原始计数':`将${m.original_unit||'原始单位'}转换为${c.display_unit}，便于阅读大数值`],['Y轴单位',c.axis_unit]]);
 u.append(reviewNode('p',v.unit?.reason||'缺少核对依据。','hint'));
 if(r){const fmt=x=>Number(x).toLocaleString(undefined,{maximumFractionDigits:10});u.append(reviewNode('div',`${(r.period??r.year)}年：${fmt((r.value??r.population))} ${m.original_unit||'单位未知'}${same?' = ':' ÷ '+fmt(c.divisor)+' = '}${fmt(r.display)} ${c.display_unit}`,'review-example'));}
 const d=section('原始数据来源');reviewTable(d,[['数据提供机构',m.provider],['数据集名称',m.dataset],['原始指标名称及编码',[m.original_name,m.indicator].filter(Boolean).join(' · ')||null],['原始指标定义',m.original_definition],['单位元信息说明',m.unit_provenance]]);
 try{const url=new URL(m.metadata);if(url.protocol!=='https:')throw Error();const link=reviewNode('a','查看原始指标定义 ↗');link.href=url.href;link.target='_blank';link.rel='noopener noreferrer';d.append(link);}catch{d.append(reviewNode('p','官方指标链接暂未提供。','hint'));}
}
