"""Evidence-based checks, independent of the model's self-assessment."""
import math
import re

def verify(chart, query, prompt, meta):
    def state(code, reason):
        return {'status':code, 'reason':reason}
    indicator=meta.get('indicator')
    known=bool(indicator and meta.get('definition') and meta.get('original_name'))
    actual=query.get('indicator')
    declared=chart.get('indicator')
    if meta.get('value_field')=='value':
        return verify_retail(chart,query,prompt,meta)
    if not known or not actual or not declared:
        match=state('unknown','缺少指标元信息或查询字段绑定，暂无法验证。')
    elif actual!=indicator or declared!=actual:
        match=state('mismatch','查询指标、图表声明与元信息不一致。')
    elif re.search(r'增长率|增速|密度|出生率|死亡率|growth rate|density',prompt,re.I):
        match=state('mismatch','需求包含比率或密度指标，实际查询为人口总量，不能替代。')
    elif re.search(r'总人口|人口总数|人口总量|total population',prompt,re.I) and re.search(r'中国|China',prompt,re.I):
        years=[int(y) for y in re.findall(r'(?<!\d)(?:19|20)\d{2}(?!\d)',prompt)]
        selected=[r['year'] for r in chart.get('rows',[])]
        geography_conflict=bool(re.search(r'美国|日本|印度|全球|世界人口|各国|各省|北京|上海',prompt))
        if geography_conflict or (years and (not selected or min(selected)!=min(years) or max(selected)!=max(years))):
            match=state('confirm','指标为人口总数，但请求的地域或时间范围与查询范围可能不一致，请确认。')
        elif re.search(r'还是|或者|或是|人均|常住|户籍|城镇|农村|男性|女性',prompt):
            match=state('confirm','需求包含可选指标或更细统计口径，当前元信息不足以确认。')
        else:
            match=state('match','规则识别到中国人口总量需求，查询字段绑定至该指标；仅为受限规则核对，不代表通用语义证明。')
    else:
        match=state('confirm','无法可靠识别指标意图，请确认是否需要该地域的人口总量。')
    unit=chart.get('display_unit'); raw=meta.get('original_unit'); divisor=chart.get('divisor')
    expected=meta.get('units',{}).get(unit)
    rows=chart.get('rows',[])
    axis=chart.get('axis_unit')
    if not raw or expected is None or axis is None or not rows:
        unit_check=state('unknown','缺少原始单位、单位映射、坐标轴单位或有效数据。')
    else:
        valid=divisor==expected and axis==unit
        source={r['year']:r['population'] for r in query.get('rows',[])}
        for r in rows:
            try:
                valid=valid and source.get(r['year'])==r['population'] and math.isfinite(r['display']) and math.isclose(r['display'],r['population']/expected,rel_tol=1e-12,abs_tol=1e-12)
            except (KeyError,TypeError,ZeroDivisionError):
                valid=False
        axis_name=chart.get('options',{}).get('yAxis',{}).get('name','')
        mentioned=[u for u in meta.get('units',{}) if u!='人' and u in axis_name]
        if any(u!=unit for u in mentioned) or (axis_name=='人' and unit!='人'):
            valid=False
        unit_check=state('correct' if valid else 'inconsistent','已核对元信息单位、除数、逐点数值和坐标轴单位。' if valid else '单位映射、数值或坐标轴标注不一致。')
    name=meta.get('name') or '未提供名称的指标'
    rationale=f'原始需求：“{prompt}”。实际查询字段 {meta.get("value_field","未提供")} 对应{name}（{indicator or "编码未提供"}）。{match["reason"]}'
    if match['status']=='match':
        rationale+=' 人口总量用于观察人数变化；人口增长率描述相对变化，人口密度描述单位面积人数，不能互相替代。'
    return {'indicator':match,'unit':unit_check,'rationale':rationale,'request':prompt}


def verify_retail(chart,query,prompt,meta):
    from retail import METRICS
    selected=chart.get('indicator');expected=query.get('indicator')
    intended=[key for key,m in METRICS.items() if any(word.lower() in prompt.lower() for word in m['aliases'])]
    if not meta.get('definition') or not meta.get('original_unit'):
        status='unknown';reason='缺少必要指标元信息。'
    elif selected!=expected:
        status='mismatch';reason='图表声明指标与查询绑定不一致。'
    elif len(intended)==1 and intended[0]!=selected:
        status='mismatch';reason='用户明确要求的指标与实际查询指标不同。'
    elif len(intended)!=1 or re.search(r'净|退货|取消|退款|利润|人民币|美元|还是|或者',prompt):
        status='confirm';reason='指标意图或销售统计口径需要确认；当前仅支持正向销售。'
    else:
        status='match';reason='需求关键词与指标一致，查询已按声明范围和指标公式独立复算；国家及时间是否符合研究意图仍需核对。'
    unit=chart.get('display_unit');factor=meta.get('units',{}).get(unit)
    ok=factor is not None and factor==chart.get('divisor') and chart.get('axis_unit')==unit
    original={r['period']:r['value'] for r in query.get('rows',[])}
    for r in chart.get('rows',[]):
        ok=ok and original.get(r['period'])==r['value'] and math.isclose(r['display'],r['value']/factor,rel_tol=1e-12)
    axis=chart.get('options',{}).get('yAxis',{}).get('name','')
    for token in ['人民币','美元','亿元','万元','亿人','万人']:
        if token in axis and token not in unit:ok=False
    units=sorted(meta.get('units',{}),key=len,reverse=True)
    for token in units:
        if token in axis:
            if token!=unit:ok=False
            break
    return {'indicator':{'status':status,'reason':reason},'unit':{'status':'correct' if ok else 'inconsistent','reason':'已核对原始单位、换算除数、实际值与轴单位。' if ok else '数值换算或轴标注不一致。'},'rationale':f'用户原始需求：“{prompt}”。实际选用{meta.get("name")}。计算定义：{meta.get("definition")}。筛选口径：排除C开头取消单，仅数量>0且单价>0；不是扣除退货后的净值。{reason}','request':prompt}
