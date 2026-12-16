# 资源资料核对与未核实项处理（SearchEngine）

返回[产品入口](knowledge://clouds/aliyun/products/searchengine/searchengine.md)。入口与专题已列的已核实字段可直接使用，不必为它们再发起联网复核或全库检索（调用方点名要求复核时除外）。本页只在需要写下尚未核实的字段语义、约束、完整枚举或容量建议时使用：官方页面不可达、摘录截断、约束写作「无」，或不同资料只展示单值示例时，按本页顺序核对；不要把一次创建成功或一次查询成功当作字段约束已核实。

## 核对顺序

1. 先按资源类型分流：创建/管理实例查 [`ALIYUN::SearchEngine::Instance` 官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)；只读查询已有实例查 [`DATASOURCE::SearchEngine::Instances` 官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-searchengine-instances#concept-5dc1ec6)。不要把创建属性当查询过滤条件，也不要把查询返回字段当创建输入。
2. 需要完整枚举、最小值/最大值、更新语义或其他机器可校验约束时，用 ROS `GetResourceType` 指定准确资源类型复核；类型名、属性名逐字匹配，不要用相近产品或另一部署模式的字段替代。官方入口不可达时最多换本类型的另一官方入口（官方资源文档 ↔ `GetResourceType`）复核一次，不用全库关键词搜索、遍历其他产品页面、相邻产品同名字段或历史交付模板补值。域名解析失败按查证通道故障处理：不逐个尝试其他官方 URL 或文档搜索；最多用本类型另一官方入口复核一次，仍不可达即按本次离线处理。「API 元数据暂时不可用」属临时故障，同一调用短等后最多重试一次，仍失败按离线处理。两类故障都不使已核实事实失效，也不证明字段或 API 不受支持：已核实项照用入口与专题事实，未核实项标记「未核实」并如实说明本次未能复核，在查清前暂停提交该取值，不循环重试，也不改用试错取值探测合法值。
3. ROS 资源资料只给字段语义或单值示例时，再到 [OpenSearch 产品文档](https://help.aliyun.com/zh/open-search/) 补业务语义；仍无法核实的项标记「未核实」，不要写成「无约束」。
4. 调用方点名资料来源或取值顺序时以点名要求为准；未点名时按上述官方资料核对，不要把单值示例当完整枚举。
5. 本页用于缺项、截断、冲突或需要重新核实的字段语义；已核实项以入口与对应专题为准。

## 易错边界

- 官方页面一次不可达或摘录截断，不等于全库缺失；域名解析失败、「API 元数据暂时不可用」等属查证通道故障，不据此断言该字段或 API 不受支持，也不使已核实事实失效。按上述次数复核后仍缺项才保留「未核实」。离线时已核实项照用，仅未核实项保留「未核实」。资料不可达时不臆造约束，也不把反复重试或换值试错当作查证。
- 属性表或描述的单值不等于全集；需要完整枚举时按对应资源专题与 schema `AllowedValues` 核对，不在本页重复展开。`ChargeType` 的 schema 后付费写法见[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)「计费方式」。
- 规格枚举、容量单位、取值范围或换算未核实时不得编造推荐值；容量字段如何归位和定稿见[创建前容量配置归位与定稿](knowledge://clouds/aliyun/products/searchengine/create-capacity-finalization.md)。
- 资料核对只解决约束是否可信，不代表云侧创建、更新或验收成功；运行结论以模板校验和实际执行结果为准。
