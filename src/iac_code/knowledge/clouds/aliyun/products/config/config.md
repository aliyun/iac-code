# 配置审计（Config）

配置审计（Config）持续记录阿里云资源的配置，按合规规则评估资源是否合规，并标记不合规项的风险等级；多账号企业用账号组把成员账号的审计数据聚合到统一范围。ROS 中合规规则对应 `ALIYUN::Config::Rule`（[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-config-rule#concept-5b574c6)），账号组对应 `ALIYUN::Config::Aggregator`（[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-config-aggregator)）。

## 核心选型

- 审计范围：只审计当前账号，声明 Rule 即可；跨账号统一审计，先规划账号组（Aggregator），聚合由 Config 服务侧完成。Rule 与 Aggregator 相互独立、无内在创建顺序。账号组类型（`RD`/`CUSTOM`/`FOLDER`）按成员管理方式选，类型语义、成员写法与条件必填见[管理多账号聚合审计的账号组](knowledge://clouds/aliyun/products/config/config-aggregator.md)。
- 规则来源二选一：托管规则由阿里云维护评估逻辑，自定义规则由自有函数实现。触发方式在“资源配置变更时评估”与“按计划定时评估”之间选择，定时评估要配套评估频率。`SourceOwner`/`SourceIdentifier` 写法、触发与频率取值、范围过滤限制与更新约束见[配置合规审计规则](knowledge://clouds/aliyun/products/config/config-rule.md)。

## 关键约束与查询

- 必填面：Rule 为 `RuleName`、`ConfigRuleTriggerTypes`、`SourceOwner`、`SourceIdentifier`、`ResourceTypesScope`、`RiskLevel` 六项；Aggregator 为 `AggregatorName`、`Description`。`Description` 在 Rule 可选、在 Aggregator 必填，跨资源复制属性时易漏。
- 列表/映射属性（`ResourceTypesScope`、`AggregatorAccounts`、`InputParameters`）需要参数化时，可用 Json 类型参数经 `Ref` 传入完整值；嵌套结构以官方 schema 为准，不得凭字段名或 Config API/SDK 参数推断 ROS 属性层级与取值。
- 字段类型、枚举与输出以 ROS `GetResourceType` 元数据（用 `aliyun_api_doc` 查询，参数如 `{"product": "ros", "action": "GetResourceType", "detail": "full"}`）和官方资源文档为准；文档与 schema 不一致时以 GetResourceType 为准。遇 “temporarily unavailable”、名称解析失败等临时错误，短暂等待后原样重试同一调用一次；仍失败则不要反复重试，回退本页与专题已核实的约束，把未核实字段标记为待查官方 schema，不据此判定产品不支持，也不凭空补值。

## 通用导航

- ROS 模板通用规则（逻辑 ID 与引用保留、`Ref`/`Fn::GetAtt` 合法目标、条件与输出一致性）：[ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)；参数规范（NoEcho、AllowedValues、AssociationProperty 等）：[template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)；产品选型：[产品导航](knowledge://clouds/aliyun/products/index.md)。
