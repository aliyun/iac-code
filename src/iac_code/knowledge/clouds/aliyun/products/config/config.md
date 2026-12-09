# 配置审计（Config）

配置审计（Config）持续采集阿里云资源的配置项与变更历史，按合规规则评估资源合规性，并标记不合规资源及其风险等级；跨账号场景用账号组把成员账号的审计数据聚合到统一视图。在原生 ROS 模板（`ROSTemplateFormatVersion: 2015-09-01`）中，用 `ALIYUN::Config::Rule` 声明合规审计规则、`ALIYUN::Config::Aggregator` 声明账号组（聚合器）。本页只给出选型、跨资源的关键约束和查询入口，具体配置判断见对应专题。

## 核心选型

- **只评估当前账号的资源**：声明 `ALIYUN::Config::Rule` 即可，不需要账号组。规则来源（托管还是自定义）、触发方式、评估范围与输入参数见[创建与调整合规审计规则](knowledge://clouds/aliyun/products/config/rule-audit.md)。
- **需要跨账号统一审计**：声明 `ALIYUN::Config::Aggregator`，先定成员账号来源——资源目录全部账号（`RD`）、指定文件夹（`FOLDER`）还是自定义账号清单（`CUSTOM`，服务默认值）；条件必填与成员结构见[组建多账号聚合审计账号组](knowledge://clouds/aliyun/products/config/account-group.md)。
- **复用已有账号组还是同栈新建**：账号组是账号级长期资源，可被多条规则、多个栈共享。已有账号组时不要在业务栈里再声明 `ALIYUN::Config::Aggregator`——声明该资源是创建新账号组，不会按 `AggregatorName` 复用已有账号组；已有账号组 ID 由调用方以参数传入。只有本次交付确实要新建时才声明。
- **两资源相互独立**：已核实的官方属性摘要中，Rule 与 Aggregator 的 schema 互不包含引用对方 ID 的属性，可在同一模板中独立声明，没有属性级引用或隐含创建顺序依赖；聚合是 Config 服务侧能力，不通过 ROS 属性引用表达。不得凭字段名、产品概念或 API/SDK 参数推断关联；确需显式关联或先后顺序时，先查官方 schema 确认，再考虑 `DependsOn` 等通用机制。

## 跨资源关键约束

- `Description` 在 `ALIYUN::Config::Aggregator` 必填，在 `ALIYUN::Config::Rule` 可选，跨资源沿用写法时容易混淆。
- `Fn::GetAtt` 只能取资源可用输出清单内的属性：规则 ID 的输出属性是 `ConfigRuleId`（不是 `RuleId`），账号组只有 `AggregatorId` 一个输出属性。完整输出清单见各专题。
- 只写调用方要求、必填或条件必填的属性，不主动补齐可选默认值；调用方明确指定的取值即使等于服务默认值，也必须显式写入 `Properties`。
- 资源按条件创建时，取其输出的栈输出要使用同一 `Condition`，避免条件为假时引用未创建的资源。

## 专题与官方定义

- [创建与调整合规审计规则](knowledge://clouds/aliyun/products/config/rule-audit.md)：来源与标识、触发与评估频率、范围裁剪、输入参数与输出边界。资源定义：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-config-rule#concept-5b574c6>。
- [组建多账号聚合审计账号组](knowledge://clouds/aliyun/products/config/account-group.md)：成员来源与类型选择、条件必填、复用与同栈新建、输出边界。资源定义：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-config-aggregator>。

## 字段查询顺序与临时故障处理

1. 本页与专题只记录已核对的判断，不是完整属性表；未列出的属性细节以官方资源文档为准。
2. 已知摘录截断或未覆盖、写值前必须查官方定义的位置：`SourceOwner` 完整枚举、`SourceIdentifier` 自定义规则 ARN 细节、`ConfigRuleTriggerTypes` 定时触发取值、`AggregatorAccounts` 列表项结构、`InputParameters` 的键、`TagKeyLogicScope` 语义、`MaximumExecutionFrequency` 与触发类型的配套条件、`FOLDER` 的完整条件句。文中给出的取值只是常见示例，不是完整枚举或校验白名单。
3. 查询入口：ROS `GetResourceType`（如 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`）→ 上方官方资源文档 URL。查不到就标注未核实，不写入模板。
4. 临时错误（`GetResourceType` 返回 “temporarily unavailable”、文档检索出现 `Temporary failure in name resolution` 等）：短暂等待后原样重试同一调用一次；仍失败就停止重试，报告临时故障并回退离线官方摘录，把受影响字段标记为待查。不得据此判定 API 或产品不支持，也不得凭空补值。

## 相关导航

- 产品选型导航：[产品导航](knowledge://clouds/aliyun/products/index.md)
- ROS 模板通用最佳实践：[ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)
- 参数规范（AssociationProperty、Label、NoEcho、分组等）：[template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)
