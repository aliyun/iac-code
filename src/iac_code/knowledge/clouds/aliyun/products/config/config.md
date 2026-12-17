# 配置审计（Config）

配置审计（Config）持续采集阿里云资源的配置项与变更历史，按合规规则评估资源合规性，并标记不合规资源及其风险等级；跨账号场景用账号组把成员账号的审计数据聚合到统一视图。在原生 ROS 模板（`ROSTemplateFormatVersion: 2015-09-01`）中，用 `ALIYUN::Config::Rule` 声明合规审计规则、用 `ALIYUN::Config::Aggregator` 声明账号组（聚合器）。本页只保留产品用途、核心选型、跨资源关键约束与专题导航；具体配置判断、字段查证与操作边界见对应专题。

## 核心选型

- **只评估当前账号的资源**：声明 `ALIYUN::Config::Rule` 即可，不需要账号组。规则来源（托管还是自定义）、触发方式、评估范围与输入参数见[创建与调整合规审计规则](knowledge://clouds/aliyun/products/config/rule-audit.md)。
- **需要跨账号统一审计**：声明 `ALIYUN::Config::Aggregator`，先定成员账号来源——资源目录全部账号（`RD`）、指定文件夹（`FOLDER`）还是自定义账号清单（`CUSTOM`，服务默认值）；条件必填与成员结构见[组建多账号聚合审计账号组](knowledge://clouds/aliyun/products/config/account-group.md)。
- **调整已有规则还是新建/替换**：规则名称、来源类字段与标签键逻辑类型（`TagKeyLogicScope`）均不允许更新，重命名规则或托管/自定义来源切换不能按普通栈更新直接改，应先与调用方确认新建或替换策略；其余属性可原地更新。范围字段的来源适用性与两类场景处置见[创建与调整合规审计规则](knowledge://clouds/aliyun/products/config/rule-audit.md)的「调整已有规则的生效条件」。
- **复用已有账号组还是同栈新建**：账号组是账号级长期资源，可被多条规则、多个栈共享。已有账号组时不要在业务栈里再声明 `ALIYUN::Config::Aggregator`——声明该资源是创建新账号组，不会按 `AggregatorName` 复用已有账号组；已有账号组 ID 由调用方以参数传入。只有本次交付确实要新建时才声明。
- **更新已有账号组还是新建/替换**：`AggregatorName`、`Description` 与成员清单 `AggregatorAccounts`（含嵌套成员字段）允许原地更新；`AggregatorType` 与 `FolderId` 不允许更新，普通更新必须原样保留、不补默认值，未请求的资源、参数与输出逐项不动。确需改类型或换绑资源夹时先与调用方确认新建/替换策略——替换会改变唯一输出 `AggregatorId`，下游对该 ID 的引用需同步迁移。最小差异保留规则与复核方式见[组建多账号聚合审计账号组](knowledge://clouds/aliyun/products/config/account-group.md)的「更新时的保留规则与引用影响」。
- **两资源相互独立**：已核实的官方属性摘要中，Rule 与 Aggregator 的 schema 互不包含引用对方 ID 的属性，可在同一模板中独立声明，没有属性级引用或隐含创建顺序依赖；聚合是 Config 服务侧能力，不通过 ROS 属性引用表达。不得凭字段名、产品概念或 API/SDK 参数推断关联；确需显式关联或先后顺序时，先查官方 schema，再考虑 `DependsOn` 等通用机制。

## 跨资源关键约束

- `Description` 在 `ALIYUN::Config::Aggregator` 必填，在 `ALIYUN::Config::Rule` 可选，跨资源沿用写法时容易混淆。两资源的描述属性原名都是 `Description`；按「逻辑 ID 拼接属性原名」约定参数化时逐字拼接 schema 属性键名，勿插入资源短名（如 Aggregator），拼接与引用核对见[组建多账号聚合审计账号组](knowledge://clouds/aliyun/products/config/account-group.md)的「参数化时的命名与类型对应」。
- `Fn::GetAtt` 只能取资源可用输出清单内的属性：规则 ID 的输出属性是 `ConfigRuleId`（不是 `RuleId`），账号组只有 `AggregatorId` 一个输出属性。完整输出清单见各专题。
- 只写调用方要求、必填或条件必填的属性，不主动补齐可选默认值；调用方明确指定的取值即使等于服务默认值，也必须显式写入 `Properties`。参数元数据同理：`Parameters` 下的 `Description`、`Label`、`AssociationProperty` 等只按调用方明确要求写入，未要求就不补；必填性以不设 `Default` 表达，不要顺手补仅作控制台前端展示、不影响校验的 `Required`（判据见[组建多账号聚合审计账号组](knowledge://clouds/aliyun/products/config/account-group.md)的「参数化时的命名与类型对应」）。
- 资源按条件创建时，取其输出的栈输出要使用同一 `Condition`，避免条件为假时引用未创建的资源。调用方要求切换启用条件时，复用模板中已有的语义一致的条件定义，不新造重复条件；资源与其输出的 `Condition` 一并改指该条件，被换下及其余未涉及的条件定义原样保留，不删除、不改写（未请求变更逐项保留的完整规则见账号组专题的最小差异保留规则）。
- 不要凭字段名、产品概念或 Config API/SDK 参数推断 ROS 属性层级；嵌套字段以官方资源定义为准。
- 查证顺序：本页与专题已核对的属性、类型与取值（含必填性与默认值）可直接写入，已核实信息覆盖本次所需字段时直接落模板，不为「保险起见」再联网或调用 schema 接口重复确认；只对本页/专题明确标注未核实或摘录截断的字段、以及与调用方要求冲突之处查官方定义，查不到就标注待查，不凭空补值。

## 专题与官方定义

- [创建与调整合规审计规则](knowledge://clouds/aliyun/products/config/rule-audit.md)：来源与标识、触发与评估频率、范围裁剪、输入参数、参数化时的类型对应、调整已有规则的生效条件（原地更新与新建/替换决策）、输出边界、字段查证四步流程与临时故障处理。资源定义：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-config-rule#concept-5b574c6>。
- [组建多账号聚合审计账号组](knowledge://clouds/aliyun/products/config/account-group.md)：成员来源与类型选择、条件必填、成员账号结构、参数化时的命名与类型对应、复用与同栈新建、更新时的保留规则与引用影响、输出边界。资源定义：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-config-aggregator>。

## 相关导航

- 产品选型导航：[产品导航](knowledge://clouds/aliyun/products/index.md)
- ROS 模板通用最佳实践：[ROS 模板通用规范](knowledge://clouds/aliyun/products/ros/ros-template.md)
- 参数规范（AssociationProperty、Label、NoEcho、分组等）：[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)
