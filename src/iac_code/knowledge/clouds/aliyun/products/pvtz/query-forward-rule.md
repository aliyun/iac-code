# 查询与复用既有转发规则（DATASOURCE::PVTZ::Rule）

返回[云解析 PrivateZone 入口](knowledge://clouds/aliyun/products/pvtz/pvtz.md)。

## 何时采用

转发规则已存在（栈外、其他栈创建，或本栈先行创建），模板只需读取其属性——典型如取 `EndpointId` 供输出或其他资源引用。数据源只读，不创建、不修改规则；规则尚不存在时查询会失败，不能靠它补齐规则，创建改用[创建解析转发规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)。需要把栈外既有规则纳入栈全生命周期管理（而非只读）时，导入支持核实与保留保护见[创建解析转发规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)“迁移与既有资源保护”。

按环境或开关决定是否执行查询时，用 ROS `Conditions` 控制，数据源与引用其结果的输出使用同一条件（通用规则见主入口“核心选型”，写法见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)）。

## 依赖与输入

- `RuleId`（String）必填且是唯一查询条件，目标规则须已存在；schema 未提供其他过滤属性。以参数传入时，存在性由调用方保证。
- 查询本栈新建规则时：创建资源的输出列表不含 `RuleId`，其 `Ref` 返回值未核实，规则 ID 的获取方式见[创建专题](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)“变更与删除”，先确认再写引用。
- `RefreshOptions`（String，可选）：资源栈更新时数据源的刷新策略，schema 枚举为 `Always`、`Never`；`Never` 表示更新栈时不重新查询、保留原结果，`Always` 表示更新时重新查询。默认值在可用来源中被截断、未能核实，以[资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rule)或 `GetResourceType` 为准；行为敏感时显式设置，未被要求时不主动补写默认值。

## 输出与引用

两类资源（`ALIYUN::PVTZ::Rule` 与 `DATASOURCE::PVTZ::Rule`）的 `Fn::GetAtt` 输出属性相同，共八项：`CreateTime`、`EndpointId`、`EndpointName`、`ForwardIp`、`RuleName`、`Type`、`Vpcs`、`ZoneName`（[数据源资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rule)、[创建资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-rule#concept-3180cf4)）。列表不含 `RuleId`：它只是数据源的必填输入，不是输出，不能用 `Fn::GetAtt` 反过来获取，也不得对未列出的属性编写 `Fn::GetAtt`。常用 `EndpointId` 取规则关联的端点 ID（`RuleLookup` 为示例逻辑 ID，实际以模板声明为准）：

```json
{"Fn::GetAtt": ["RuleLookup", "EndpointId"]}
```

`Vpcs`、`ForwardIp` 等输出的嵌套结构未在已核实来源中给出，引用其子字段前查官方 schema。

## 易错边界

- 数据源查询失败时，先确认规则确已存在且 ID 正确，再排查模板引用。
- 栈更新后想拿到规则的最新状态，需确认 `RefreshOptions` 的刷新行为；沿用旧结果可能读到过期属性。

## 官方来源

- [DATASOURCE::PVTZ::Rule 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rule)：`RuleId`、`RefreshOptions`、返回值。
- [ALIYUN::PVTZ::Rule 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-rule#concept-3180cf4)：创建资源的共享输出属性。
- [内网域名解析转发管理](https://help.aliyun.com/zh/dns/pvtz-forwarding-management)：规则与生效范围操作。
