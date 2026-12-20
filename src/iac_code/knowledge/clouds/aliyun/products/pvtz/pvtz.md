# 云解析 PrivateZone（PVTZ）

云解析 PrivateZone 提供阿里云 VPC 内的内网域名解析；转发管理把命中指定域名的 DNS 请求经出站终端节点转发到外部 DNS 系统，配合入站终端节点实现云上云下互通；主机名同步把所选地域 ECS 主机名自动维护为解析记录。本页是产品入口：先按场景选资源，再读对应专题；只处理一种能力时不必读其他专题。

## 核心选型

- **主机名同步还是手工记录**：多地域 ECS 主机名需要自动维护为解析记录，用 `ALIYUN::PVTZ::SyncEcsHost`；固定记录、非 ECS 主机名目标或需精确控制单条记录，选手工记录。任务依赖既有 `ZoneId`，且域名须已关联目标 VPC；环境条件只决定是否创建任务，任务自身仍须写 `Status`。按决策先后直达[同步 ECS 主机名专题](knowledge://clouds/aliyun/products/pvtz/sync-ecs-hostname.md)。
- **存量同步任务迁移**：只改 `Status`/`Regions`→原地更新；改 `ZoneId`→替换；条件翻假/删声明→可能移除；暂停=`Status: OFF`，不等于替换/移除。现网任务走[迁移专题](knowledge://clouds/aliyun/products/pvtz/migrate-sync-task.md)：先核导入支持，`Retain`+更改集确认旧任务不被误删再切换（更改集须结合已生效 `Retain` 与执行后查询）；纳管按现值原样接管，要停同步先 `OFF` 再移出；未部署草稿改类型/引用/条件按同步专题。
- **域名生效范围**：内网域名要在一组 VPC 内可解析、关联随栈维护，用 `ALIYUN::PVTZ::ZoneVpcBinder`。条件启用、输入层级与输出边界见[VPC 关联专题](knowledge://clouds/aliyun/products/pvtz/bind-zone-vpcs.md)。
- **新建还是复用转发规则**：随栈维护转发配置用 `ALIYUN::PVTZ::Rule`（[创建专题](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)）；已存在且只读引用用 `DATASOURCE::PVTZ::Rule`（[查询专题](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)）。数据源只读，不接管生命周期；可写输入仅 `RuleId`（必填、允许更新）与 `RefreshOptions`（可选，栈更新重查策略）。
- **端点复用与同栈创建**：转发规则依赖已有出站终端节点，优先复用；端点 ID 经参数传入时存在性由调用方保证；同栈引用与排序见创建专题。
- **查询成功但转发仍异常**：先排除查错对象与栈更新未重查，再查生效范围与转发配置；刷新只重读，不修复未生效规则。分流见[查询专题](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)。
- **条件化部署**：已声明条件直接复用。单分支按环境启用（只读复用规则、VPC 关联、主机名同步）时，资源与直接引用它的输出挂同一 `Condition`，不必 `Fn::If`；仅转发规则“随栈新建”与“只读复用”二选一才读[条件化选型专题](knowledge://clouds/aliyun/products/pvtz/conditional-rule-selection.md)，用互斥条件与 `Fn::If` 合并同名 `Fn::GetAtt`（复用切新建是另建规则）。
- **新建切复用或迁出栈**：栈内 `ALIYUN::PVTZ::Rule` 改只读复用或移出栈管理时，先按[管理模式切换专题](knowledge://clouds/aliyun/products/pvtz/switch-rule-management.md)核实 `DeletionPolicy: Retain`、更改集与导入支持，确认现网规则不被删除。

## 关键约束

- `ALIYUN::PVTZ::Rule` 的 `EndpointId`、`ForwardIp`、`RuleName`、`Type`、`ZoneName` 均必填；`Type` 唯一合法取值 `OUTBOUND`；除 `ForwardIp` 外均为 String；`ZoneName`、`Type`、`EndpointId` 创建后不可改。变更与删除见创建专题。
- `ForwardIp` 是必填对象列表；`Vpcs` 在两类规则资源中只是输出，不得当作 VPC 绑定的可写输入。域名关联 VPC 用 `ZoneVpcBinder` 的 `Vpcs` 输入，层级与限制见 VPC 专题。
- 规则两类资源 `Fn::GetAtt` 输出相同：`CreateTime`、`EndpointId`、`EndpointName`、`ForwardIp`、`RuleName`、`Type`、`Vpcs`、`ZoneName`；不含 `RuleId`。`Fn::GetAtt` 指向资源逻辑 ID 与上述属性名，不是参数名。
- `RuleId`、`RefreshOptions` 仅数据源可写；创建资源的五个必填属性不能写进数据源；`CreateTime`、`EndpointName`、`Vpcs` 只是输出，两类资源都不接受作为输入。
- `RuleId` 必须绑定目标转发规则 ID，不得用业务开关、枚举参数或其他对象 ID 代替。
- `ALIYUN::PVTZ::SyncEcsHost` 无 `Fn::GetAtt` 返回值；引用资源自身用 `Ref` 逻辑 ID。字段准入、开关与条件、更新换绑、跨账号与输出边界见[同步专题](knowledge://clouds/aliyun/products/pvtz/sync-ecs-hostname.md)；存量任务保护见[迁移专题](knowledge://clouds/aliyun/products/pvtz/migrate-sync-task.md)。
- 必填参数不写 `Default`；`Required`、`AllowedValues`、`NoEcho` 只按调用方对该参数明确点名写入：`Required` 仅控制台标记、不参与校验，资源属性的取值枚举是属性约束、不构成参数取值限制，未点名不写（[官方 Parameters 语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 内网域名须关联 VPC 才在该 VPC 内解析；转发规则另须经“生效范围设置”关联 VPC 才生效，出站终端节点须与关联 VPC 同地域。两者是不同操作，勿混用。

## 查阅顺序

- **主机名同步直达**：只读本页与[同步专题](knowledge://clouds/aliyun/products/pvtz/sync-ecs-hostname.md)，按“快速查阅路径”1→8 核对；纳管/换绑/移出栈加读[迁移专题](knowledge://clouds/aliyun/products/pvtz/migrate-sync-task.md)，先判动作类型与迁移前清单，再“先保留、后切换”，不要先改 `ZoneId` 或删声明。
- **已核实字段直接采用**：必填项、类型、取值、可更新性与输出已按官方定义核实，不必为复核另读 ROS 通用页或联网；未覆盖的嵌套结构、`Ref` 返回值或其他 PVTZ 资源才查官方资源定义或 `GetResourceType`。改绑、刷新重查或转发异常分流读对应专题。
- **专题按需读取**：[VPC 关联](knowledge://clouds/aliyun/products/pvtz/bind-zone-vpcs.md)、[主机名同步](knowledge://clouds/aliyun/products/pvtz/sync-ecs-hostname.md)、[同步任务迁移](knowledge://clouds/aliyun/products/pvtz/migrate-sync-task.md)、[条件化选型](knowledge://clouds/aliyun/products/pvtz/conditional-rule-selection.md)、[管理模式切换](knowledge://clouds/aliyun/products/pvtz/switch-rule-management.md)、[查询](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)、[创建](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)。
- **属性或参数报错时的核对顺序**：先确认类型没写反，再核对调用方明确指定的绑定（`RuleId`、`ZoneId` 等须指向目标对象，不是业务开关）与其余参数命名，再按“关键约束”核对该类型的可写输入与输出，最后核对下游 `Ref`/`Fn::GetAtt` 是否误用另一资源的属性。仍不确定才查官方资源定义或 `GetResourceType`。
- [ROS 模板编写与资源依赖](https://help.aliyun.com/zh/ros/user-guide/template/)：常用函数、`DependsOn`；[ROS 资源类型索引](https://help.aliyun.com/zh/ros/developer-reference/list-of-resource-types-by-service)：其他 PVTZ 资源与数据源。

## 官方资料

[ALIYUN::PVTZ::ZoneVpcBinder](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-zonevpcbinder) · [ALIYUN::PVTZ::Rule](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-rule#concept-3180cf4) · [DATASOURCE::PVTZ::Rule](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rule) · [ALIYUN::PVTZ::SyncEcsHost](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-syncecshost) · [内网域名解析转发管理](https://help.aliyun.com/zh/dns/pvtz-forwarding-management)
