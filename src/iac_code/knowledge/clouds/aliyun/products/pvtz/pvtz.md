# 云解析 PrivateZone（PVTZ）

云解析 PrivateZone 提供阿里云 VPC 内的内网域名解析；转发管理把命中指定域名的 DNS 请求经出站终端节点转发到外部 DNS 系统，配合入站终端节点实现云上云下互通；主机名同步把所选地域 ECS 主机名自动维护为解析记录。本页是产品入口：先按场景选资源，再读对应专题；只处理一种能力时不必读其他专题。

## 核心选型

- **主机名同步还是手工记录**：多地域 ECS 主机名需自动维护为解析记录，用 `ALIYUN::PVTZ::SyncEcsHost`；固定记录、非 ECS 主机名或需精确控制单条记录，选手工记录。任务依赖既有 `ZoneId` 且域名已关联目标 VPC；条件只决定是否创建任务，任务仍须写 `Status`。直达[同步 ECS 主机名专题](knowledge://clouds/aliyun/products/pvtz/sync-ecs-hostname.md)。
- **存量同步任务迁移**：只改 `Status`/`Regions`→原地更新；改 `ZoneId`→替换；条件翻假/删声明→可能移除；暂停=`Status: OFF`。现网任务先读[迁移专题](knowledge://clouds/aliyun/products/pvtz/migrate-sync-task.md)（核导入支持、`Retain`+更改集、纳管现值接管、停同步先 `OFF`）；未部署草稿按同步专题。
- **域名生效范围**：内网域名要在一组 VPC 内可解析、关联随栈维护，用 `ALIYUN::PVTZ::ZoneVpcBinder`。条件启用、输入层级与输出边界见[VPC 关联专题](knowledge://clouds/aliyun/products/pvtz/bind-zone-vpcs.md)。
- **新建、复用还是盘点转发规则**：随栈维护转发配置用 `ALIYUN::PVTZ::Rule`（[创建专题](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)）；只读引用一条已知规则用 `DATASOURCE::PVTZ::Rule`（[查询专题](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)）；只读盘点出站终端节点下规则 ID 清单或详情列表用 `DATASOURCE::PVTZ::Rules`（[列表查询专题](knowledge://clouds/aliyun/products/pvtz/list-forward-rules.md)）。数据源只读、不接管生命周期，输入契约见“关键约束”。
- **端点复用与同栈创建**：转发规则依赖已有出站终端节点，优先复用，存在性由调用方保证；同栈引用与排序见创建专题。
- **查询成功但转发仍异常**：先排除查错对象与栈更新未重查，再查生效范围与转发配置，分流见[查询专题](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)。
- **条件化部署**：已声明条件直接复用。单分支按环境启用（只读复用规则、盘点规则列表、VPC 关联、主机名同步）时，资源与直接引用它的输出挂同一 `Condition`，不必 `Fn::If`；仅转发规则“随栈新建/只读复用”二选一才读[条件化选型专题](knowledge://clouds/aliyun/products/pvtz/conditional-rule-selection.md)。
- **新建切复用或迁出栈**：栈内 `ALIYUN::PVTZ::Rule` 改只读复用或移出栈管理，先按[管理模式切换专题](knowledge://clouds/aliyun/products/pvtz/switch-rule-management.md)核实 `Retain`、更改集与导入支持。

## 关键约束

- `ALIYUN::PVTZ::Rule` 的 `EndpointId`、`ForwardIp`、`RuleName`、`Type`、`ZoneName` 均必填，除 `ForwardIp`（对象列表）外均为 String；`Type` 唯一合法取值 `OUTBOUND`；`ZoneName`、`Type`、`EndpointId` 创建后不可改，变更与删除见创建专题。
- `ForwardIp` 是必填对象列表；`Vpcs` 在规则资源只是输出或 `Rules` 子字段，不是 VPC 绑定可写输入；域名关联 VPC 用 `ZoneVpcBinder` 的 `Vpcs`，层级见 VPC 专题。
- 创建资源与单条数据源 `Fn::GetAtt` 输出相同：`CreateTime`、`EndpointId`、`EndpointName`、`ForwardIp`、`RuleName`、`Type`、`Vpcs`、`ZoneName`；不含 `RuleId`，指向资源逻辑 ID 与属性名、不是参数名。
- `DATASOURCE::PVTZ::Rules` 仅 `EndpointId`、`RefreshOptions` 可选可更新；返回 `RuleIds`、`Rules` 列表，按列表消费，条件资源与引用输出同挂 `Condition`。省略端点范围、排序与空结果未核实，子字段见[列表查询专题](knowledge://clouds/aliyun/products/pvtz/list-forward-rules.md)。
- `RuleId`、`RefreshOptions` 仅数据源可写（`RuleId` 只属单条）；创建必填属性仅 `EndpointId` 可作列表过滤，其余四项不能写数据源；`CreateTime`、`EndpointName`、`Vpcs` 只是输出。
- `RuleId` 必须绑定目标转发规则 ID，不得用业务开关、枚举参数或其他对象 ID 代替。
- `ALIYUN::PVTZ::SyncEcsHost` 无 `Fn::GetAtt` 返回值；引用资源自身用 `Ref` 逻辑 ID。字段准入、开关、换绑、跨账号与输出边界见[同步专题](knowledge://clouds/aliyun/products/pvtz/sync-ecs-hostname.md)；存量任务保护见[迁移专题](knowledge://clouds/aliyun/products/pvtz/migrate-sync-task.md)。
- 需求写「必填」即传值且不写 `Default`，非点名 `Required`；`Required` 仅控制台标记、不参与校验。点名取值限制（含单项）仍建参数并写 `AllowedValues`、属性 `Ref`；仅资源枚举不复制参数白名单，`NoEcho` 只按点名（[官方 Parameters 语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 内网域名须关联 VPC 才在该 VPC 内解析；转发规则另须经“生效范围设置”关联 VPC 才生效，出站终端节点须与关联 VPC 同地域，两者勿混用。

## 查阅顺序

- **主机名同步直达**：只读本页与[同步专题](knowledge://clouds/aliyun/products/pvtz/sync-ecs-hostname.md)；纳管/换绑/移出栈加读[迁移专题](knowledge://clouds/aliyun/products/pvtz/migrate-sync-task.md)。
- **字段与模板格式**：未覆盖嵌套结构、`Ref` 返回值或 PVTZ 资源才查官方定义或 `GetResourceType`；完整模板顶层写 `"ROSTemplateFormatVersion": "2015-09-01"`，JSON 可解析≠模板有效，`DependsOn` 见[ROS 模板](https://help.aliyun.com/zh/ros/user-guide/template/)；[索引](https://help.aliyun.com/zh/ros/developer-reference/list-of-resource-types-by-service)。
- **属性或参数报错核对顺序**：先确认类型没写反，再核对调用方点名的绑定（`RuleId`、`EndpointId`、`ZoneId` 须指向目标对象，不是业务开关）、参数命名与点名取值限制是否折叠成字面量，再按“关键约束”核对可写输入与输出，最后核对下游 `Ref`/`Fn::GetAtt` 是否误用另一资源属性；仍不确定才查官方定义或 `GetResourceType`。

## 官方资料

[ALIYUN::PVTZ::ZoneVpcBinder](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-zonevpcbinder) · [ALIYUN::PVTZ::Rule](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-rule#concept-3180cf4) · [DATASOURCE::PVTZ::Rule](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rule) · [DATASOURCE::PVTZ::Rules](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rules) · [ALIYUN::PVTZ::SyncEcsHost](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-syncecshost) · [内网域名解析转发管理](https://help.aliyun.com/zh/dns/pvtz-forwarding-management)
