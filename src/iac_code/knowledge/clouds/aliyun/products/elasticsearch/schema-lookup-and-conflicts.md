# Elasticsearch ROS 字段核实与冲突处理

本页处理 `ALIYUN::ElasticSearch::Instance` 与 `ALIYUN::ElasticSearchServerless::App` 的字段核实、来源冲突和证据不足边界。它不替代官方 schema，只给出查找顺序与决策规则。

## 何时核实

- 需要写入嵌套 map/list，例如 `DataNode`、`MasterNode`、`KibanaNode`、`YMLConfig`、`Authentication`、`QuotaInfo`、`Network`、`PrivateNetwork`、`LogProConfiguration`。
- 需要确认版本、付费时长、磁盘类型、性能级别、配额单位、白名单分组、可用区或更新行为等枚举、范围和条件。
- 公开资源文档、schema 摘要与目标环境 schema 不一致；已记录的常见冲突包括 `AppVersion`、`Period`、`Description`、`InstanceCategory`、`Scenario`、`LogProConfiguration` 和 Serverless 输出是否包含 `Username`。
- 涉及删除保护、公网暴露、白名单、私网终端节点、认证等会改变安全或可用性结论的配置。

## 查找顺序与证据规则

1. 先确定用户指定的 ROS 类型和业务目标，不要在两类资源之间混用字段。
2. 查对应官方 ROS 资源定义：[Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-elasticsearch-instance#concept-xsc-jmm-4fb)、[Serverless App](https://help.aliyun.com/zh/ros/developer-reference/aliyun-elasticsearchserverless-app)。
3. 对枚举、嵌套路径、更新行为或新版本，继续查目标环境资源 schema；公开页面示例可能滞后。
4. 产品能力、使用场景、控制台语义和安全影响查 [阿里云 Elasticsearch 产品文档](https://help.aliyun.com/zh/es/)；不要用产品概念页覆盖 ROS 属性约束，也不要用 ROS schema 推断产品能力。

采用规则：ROS 属性名、路径、必填性、AllowedValues 和 `Fn::GetAtt` 返回值以目标环境资源 schema 为准；产品文档用于解释用途与运维影响。摘录只给部分取值时，只能称为常见示例，链接完整定义，不写成完整枚举或校验白名单。

## 冲突与不足处理

- 公开页面与当前 schema 摘要不一致时，记录差异并以目标环境 schema 为准；不要静默合并相互矛盾的约束。
- 无法确认的字段显式标注“待核实”，并给出官方查询入口；不要根据同义 API 参数、开源 Elasticsearch 配置、控制台字段名或另一资源结构推断 ROS 层级。
- 对安全相关字段，宁可保留待核实，也不要用猜测值扩大公网、白名单、删除保护或认证范围。
- 无法实时查询时，继续使用已核实的官方来源并保留未知项；查询失败不代表资源类型或字段不存在，也不代表产品能力不支持。
- 核实字段结构不需要提交真实密码；只使用字段路径、官方定义或调用方参数名。
