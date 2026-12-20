# 云解析 PrivateZone（PVTZ）

云解析 PrivateZone 提供阿里云 VPC 内内网域名解析：域名关联的 VPC 决定解析生效范围；转发管理把命中指定域名的 DNS 请求经出站终端节点转发到外部 DNS 系统，配合入站终端节点实现云上云下互通；主机名同步把所选地域 ECS 主机名自动维护为内网解析记录。本页覆盖 `ALIYUN::PVTZ::ZoneVpcBinder`（绑定/解绑域名与 VPC 列表）、`ALIYUN::PVTZ::Rule`（创建并维护转发规则）、`DATASOURCE::PVTZ::Rule`（只读查询既有规则）与 `ALIYUN::PVTZ::SyncEcsHost`（新增主机名同步任务）。

## 核心选型

- **域名生效范围**：内网域名要在一组 VPC 内可解析、关联随栈维护，用 `ALIYUN::PVTZ::ZoneVpcBinder`。条件启用、输入层级与输出边界见[VPC 关联专题](knowledge://clouds/aliyun/products/pvtz/bind-zone-vpcs.md)。
- **新建还是复用规则**：规则不存在、要随栈维护转发配置用 `ALIYUN::PVTZ::Rule`（[创建专题](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)）；已存在、只读取属性供输出或下游引用用 `DATASOURCE::PVTZ::Rule`（[查询专题](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)）。数据源只读，不接管既有规则生命周期，可写输入仅 `RuleId`（必填、允许更新）与 `RefreshOptions`（可选，栈更新重查策略）。
- **端点复用与同栈创建**：转发规则依赖已有出站终端节点，优先复用；端点 ID 经参数传入时存在性由调用方保证；同栈引用与排序见创建专题。
- **条件化部署**：已声明条件直接复用。单分支按环境启用（只读复用规则、VPC 关联、主机名同步）时，资源与直接引用其结果的输出挂同一 `Condition`，不必引入 `Fn::If`；只有转发规则“随栈新建”与“只读复用”二选一才用互斥条件加 `Fn::If` 合并两分支同名 `Fn::GetAtt` 属性（由复用切新建是另建规则而非接管），见[条件化选型专题](knowledge://clouds/aliyun/products/pvtz/conditional-rule-selection.md)。
- **新建切复用或迁出栈**：栈内 `ALIYUN::PVTZ::Rule` 创建资源要改只读复用或移出栈管理时，先按[管理模式切换专题](knowledge://clouds/aliyun/products/pvtz/switch-rule-management.md)核实 `DeletionPolicy: Retain`、更改集动作与导入支持，确认现网规则不被删除后再切换。
- **主机名同步还是手工记录**：多地域 ECS 需按内网主机名互访、记录随主机名自动维护时用 `ALIYUN::PVTZ::SyncEcsHost` 新建任务；记录值固定、目标非主机名或需精确控制单条记录时手工维护。任务绑定既有域名；条件不命中是不建任务，不等于置 `OFF`。地域清单准入、更新决策、跨账号 `UserId` 与开关三态见[主机名同步专题](knowledge://clouds/aliyun/products/pvtz/sync-ecs-hostname.md)。
- **查询成功但转发仍异常**：先排除查错对象与栈更新未重查，再查生效范围与转发配置；刷新只重读，不修复未生效规则。分流与停止条件见[查询专题](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)“刷新语义与跨层排查”。

## 关键约束

- `ALIYUN::PVTZ::Rule` 的 `EndpointId`、`ForwardIp`、`RuleName`、`Type`、`ZoneName` 均必填，创建时全部显式写入；`Type` 唯一合法取值 `OUTBOUND`，经参数传入也须满足；除 `ForwardIp` 外均为 String，据此选参数类型；`ZoneName`、`Type`、`EndpointId` 创建后不可改，变更与删除见创建专题。
- `ForwardIp` 是必填的对象列表，不是字符串；`Vpcs` 在两类规则资源中只是输出，不得当作 VPC 绑定的可写输入。域名关联 VPC 用 `ZoneVpcBinder` 的 `Vpcs` 输入，层级与限制见[VPC 关联专题](knowledge://clouds/aliyun/products/pvtz/bind-zone-vpcs.md)。目标 IP 限制与列表结构见创建专题。
- 规则两类资源 `Fn::GetAtt` 输出相同（官方已核实）：`CreateTime`、`EndpointId`、`EndpointName`、`ForwardIp`、`RuleName`、`Type`、`Vpcs`、`ZoneName`。不含 `RuleId`（它只是数据源的必填 String 输入）。`Fn::GetAtt` 指向资源逻辑 ID 与上述属性名，不是参数名。
- **输出同名，输入不通用**：`RuleId`、`RefreshOptions` 仅数据源可写，创建资源的五个必填属性不能写进数据源；`CreateTime`、`EndpointName`、`Vpcs` 只是输出，两类资源都不接受作为输入。
- `RuleId` 必须绑定目标转发规则 ID，不得用业务开关、枚举参数或其他对象 ID 代替。
- `ALIYUN::PVTZ::SyncEcsHost` 必填 `ZoneId`、`Status`、`Regions`：`ZoneId` 绑定既有域名且不可更新，`Status` 仅 `ON`/`OFF`，`Regions` 为 1–500 项地域对象列表且每项必有 `RegionId`。增减地域或改 `UserId` 原地更新，换绑域名须另建或替换。无 `Fn::GetAtt` 输出，引用资源自身用 `Ref` 逻辑 ID。清单准入、更新判定与参数写法见[主机名同步专题](knowledge://clouds/aliyun/products/pvtz/sync-ecs-hostname.md)。
- 必填参数不写 `Default`；`Required` 仅控制台标记，不参与参数校验，调用方未明确要求时不写（[官方 Parameters 语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 内网域名须关联 VPC 才在该 VPC 内解析；转发规则另须经“生效范围设置”关联 VPC 才生效，出站终端节点须与关联 VPC 同地域。两者是不同操作，勿混用。

## 查阅顺序

- **已核实字段直接采用**：必填项、类型、取值、可更新性与输出已按官方定义核实，不必另读 ROS 通用页或联网。只读复用既有规则（含单分支条件启用、改挂条件、改绑 `RuleId` 与输出引用）依本页即可编写；改绑/刷新重查或转发异常分流读查询专题，其余按下条选读，只处理一种能力时不读其他专题。
- 专题按需读取：[VPC 关联](knowledge://clouds/aliyun/products/pvtz/bind-zone-vpcs.md)（条件启用、输入层级、空列表解绑、输出边界）、[主机名同步](knowledge://clouds/aliyun/products/pvtz/sync-ecs-hostname.md)（状态、清单准入、更新决策、`UserId`、记录去留核实入口）、[条件化选型](knowledge://clouds/aliyun/products/pvtz/conditional-rule-selection.md)（新建/复用二选一）、[管理模式切换](knowledge://clouds/aliyun/products/pvtz/switch-rule-management.md)（存量保护、更改集确认、改绑重查）、[查询](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)（刷新策略、跨层分流、栈外 API 核对）、[创建](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)（转发目标限制、变更删除）。未覆盖的嵌套结构、`Ref` 返回值或其他 PVTZ 资源查官方资源定义或 `GetResourceType`。
- **属性或参数报错时的核对顺序**：先确认类型没写反，再核对调用方明确指定的绑定（`RuleId`、`ZoneId` 等须指向目标对象，不是业务开关）与其余参数命名，再按“关键约束”核对该类型的可写输入与输出（`ZoneVpcBinder` 仅 `ZoneId`/`Vpcs` 两项输出），最后核对下游 `Ref`/`Fn::GetAtt` 是否误用另一资源的属性。仍不确定才查官方资源定义或 `GetResourceType`。
- [ROS 模板编写与资源依赖](https://help.aliyun.com/zh/ros/user-guide/template/)：常用函数、`DependsOn`；[ROS 资源类型索引](https://help.aliyun.com/zh/ros/developer-reference/list-of-resource-types-by-service)：其他 PVTZ 资源与数据源。

## 官方资料

[ALIYUN::PVTZ::ZoneVpcBinder](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-zonevpcbinder) · [ALIYUN::PVTZ::Rule](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-rule#concept-3180cf4) · [DATASOURCE::PVTZ::Rule](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rule) · [ALIYUN::PVTZ::SyncEcsHost](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-syncecshost) · [内网域名解析转发管理](https://help.aliyun.com/zh/dns/pvtz-forwarding-management)
