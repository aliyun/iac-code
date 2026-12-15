# 资源资料核对与未核实项处理（SearchEngine）

返回[产品入口](knowledge://clouds/aliyun/products/searchengine/searchengine.md)。本页承接入口的资料核对规则：写字段约束、完整枚举或容量建议前，如何按资源类型核对官方资料，以及仍缺项时如何处理。创建期容量字段的归位与定稿见[创建前容量配置归位与定稿](knowledge://clouds/aliyun/products/searchengine/create-capacity-finalization.md)，查询字段与输出引用见[查询与输出引用](knowledge://clouds/aliyun/products/searchengine/query-instances.md)。

## 何时采用

需要在模板或知识库中写下 `ALIYUN::SearchEngine::Instance`、`DATASOURCE::SearchEngine::Instances` 的字段语义、约束、完整枚举或容量建议，而官方页面不可达、摘录截断、约束写作「无」，或不同资料只展示单值示例时，先走本页核对；不要把一次创建成功或一次查询成功当作字段约束已核实。

## 核对顺序

1. 先按资源类型分流：创建/管理实例查 [`ALIYUN::SearchEngine::Instance` 官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)；只读查询已有实例查 [`DATASOURCE::SearchEngine::Instances` 官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-searchengine-instances#concept-5dc1ec6)。不要把创建属性当查询过滤条件，也不要把查询返回字段当创建输入。
2. 需要完整枚举、最小值/最大值、更新语义或其他机器可校验约束时，用 ROS `GetResourceType` 指定准确资源类型复核；类型名、属性名逐字匹配，不要用相近产品或另一部署模式的字段替代。
3. ROS 资源资料只给字段语义或单值示例时，再到 [OpenSearch 产品文档](https://help.aliyun.com/zh/open-search/) 补业务语义；仍无法核实的项标记「未核实」，不要写成「无约束」。
4. 调用方点名资料来源或取值顺序时，以点名要求为准；未点名时按上述官方资料核对，不要把单值示例当完整枚举。

## 易错边界

- 官方页面一次不可达或摘录截断，不等于全库缺失；重试或换准确入口后仍缺项才保留「未核实」。
- [`ChargeType` 官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)正文与示例各只展示一个后付费写法，而 schema `AllowedValues` 列出多个别名；要求覆盖官方完整枚举时以 schema 列表为准并按调用方要求排序。
- 规格枚举、容量单位、取值范围或换算未核实时，不得编造推荐值；容量字段如何归位和定稿见[创建前容量配置归位与定稿](knowledge://clouds/aliyun/products/searchengine/create-capacity-finalization.md)。
- 资料核对只解决约束是否可信，不代表云侧创建、更新或验收成功；运行结论以模板校验和实际执行结果为准。
